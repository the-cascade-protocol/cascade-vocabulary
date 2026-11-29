"""The answers `decide()` is held to are recorded GitHub API answers under tests/vectors/red-main/, one file for each."""

import importlib.util
import json
from datetime import datetime, timezone

import pytest

from contract import ROOT

VECTORS = ROOT / "tests" / "vectors" / "red-main"

_script = importlib.util.spec_from_file_location("red_main", ROOT / ".github" / "scripts" / "red_main.py")
red_main = importlib.util.module_from_spec(_script)
_script.loader.exec_module(red_main)


def vectors():
    return [pytest.param(json.loads(path.read_text(encoding="utf-8")), id=path.stem) for path in sorted(VECTORS.glob("*.json"))]


NOW = "2026-11-09T12:00:00Z"
JUST_NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CHECKS = {"body_has", "body_lacks", "body_count"}


def decided(vector):
    now = vector.get("now", NOW)
    runs = {id: [{"created_at": now, **run} for run in listed] for id, listed in vector["runs"].items()}
    return red_main.decide(vector["repo"], vector["workflows"], runs, vector["jobs"], vector.get("annotations", {}),
                           vector["issues"], vector["comments"], red_main.parse_time(now))



class Fake:
    """GitHub as recorded: answers by path, remembers what was sent."""

    def __init__(self, answers, refuse=()):
        self.answers = answers
        self.refuse = refuse
        self.sent = []
        self.asked = []

    def get(self, path, **params):
        self.asked.append(path)
        return self.answers[path]

    def pages(self, path, key=None, **params):
        answer = self.answers[path]
        return answer[key] if key else answer

    def send(self, method, path, body=None):
        if any(path.startswith(prefix) for prefix in self.refuse):
            raise red_main.GitHubError(f"GitHub answered 403 to {method} {path}: Resource not accessible by personal access token")
        self.sent.append((method, path, body))
        return {"number": 9}


def an_owners_repositories():
    runs = {"workflow_runs": [{"id": 5, "event": "schedule", "status": "completed", "conclusion": "failure", "created_at": JUST_NOW,
                                "html_url": "https://github.com/the-cascade-protocol/cascade-a/actions/runs/5"}]}
    workflows = {"workflows": [{"id": 1, "name": "nightly", "path": ".github/workflows/nightly.yml", "state": "active"}]}
    answers = {
        "/orgs/the-cascade-protocol/repos": [
            {"full_name": "the-cascade-protocol/cascade-a", "name": "cascade-a", "archived": False},
            {"full_name": "the-cascade-protocol/cascade-b", "name": "cascade-b", "archived": False},
            {"full_name": "the-cascade-protocol/cascade-old", "name": "cascade-old", "archived": True},
            {"full_name": "the-cascade-protocol/notes", "name": "notes", "archived": False},
            {"full_name": "someone/cascade-c", "name": "cascade-c", "archived": False},
        ],
    }
    for name in ("a", "b"):
        base = f"/repos/the-cascade-protocol/cascade-{name}"
        answers[f"{base}/actions/workflows"] = workflows
        answers[f"{base}/actions/workflows/1/runs"] = runs
        answers[f"{base}/actions/runs/5/jobs"] = {"jobs": []}
        answers[f"{base}/issues"] = []
    return answers



class TestChecksOfTheRedMainAlert:
    """Checks of the red-main alert · .github/scripts/red_main.py

    The red-main workflow reads the latest run of each workflow on main in every cascade repository, and keeps one issue
    open for each workflow whose latest run is red.
    """

    class TestDecide:
        """`decide()`"""

        @pytest.mark.parametrize("vector", vectors())
        def test_returns_the_actions_its_recorded_answers_expect(self, vector):
            """returns the actions its recorded answers expect

            Each vector under `tests/vectors/red-main/` holds GitHub's answers about one repository and the actions
            expected of them. The actions `decide()` returns are compared with those expected: how many, each one's fields
            that the vector names, and the pieces of text its body must hold, lack or hold a number of times.
            """
            actions = decided(vector)
            assert len(actions) == len(vector["expected"])
            for action, expected in zip(actions, vector["expected"]):
                assert {k: v for k, v in action.items() if k in expected} == {k: v for k, v in expected.items() if k not in CHECKS}
                for text in expected.get("body_has", []):
                    assert text in action["body"]
                for text in expected.get("body_lacks", []):
                    assert text not in action["body"]
                for text, count in expected.get("body_count", {}).items():
                    assert action["body"].count(text) == count

    class TestRun:
        """`run()`"""

        def test_visits_only_the_owners_unarchived_cascade_repositories(self):
            """visits only the owner's unarchived `cascade-*` repositories

            Given five repositories of which two are the owner's unarchived `cascade-*` ones, the others being archived,
            not named `cascade-*` or someone else's, `run()` returns no error and sends to those two only: a label and an
            issue for each.
            """
            api = Fake(an_owners_repositories())
            assert red_main.run(api) == []
            assert [(method, path) for method, path, _ in api.sent] == [
                ("POST", "/repos/the-cascade-protocol/cascade-a/labels"),
                ("POST", "/repos/the-cascade-protocol/cascade-a/issues"),
                ("POST", "/repos/the-cascade-protocol/cascade-b/labels"),
                ("POST", "/repos/the-cascade-protocol/cascade-b/issues"),
            ]

        def test_returns_one_plain_line_for_a_repository_that_github_refuses(self):
            """returns one plain line for a repository that GitHub refuses

            Given a token that GitHub refuses everything about `cascade-a`, `run()` returns one error, a single line
            that begins with the repository and GitHub's answer.
            """
            errors = red_main.run(Fake(an_owners_repositories(), refuse=("/repos/the-cascade-protocol/cascade-a/",)))
            assert len(errors) == 1 and "\n" not in errors[0]
            assert errors[0].startswith("the-cascade-protocol/cascade-a: GitHub answered 403")

    class TestMain:
        """`main()`"""

        def test_returns_1_with_nothing_on_standard_output_when_its_token_is_not_set(self, capsys):
            """returns 1 with nothing on standard output when its token is not set

            Given an environment whose `RED_MAIN_TOKEN` is empty, `main()` returns 1 and prints nothing to standard output.
            """
            assert red_main.main({"GITHUB_REPOSITORY_OWNER": "the-cascade-protocol", "RED_MAIN_TOKEN": ""}) == 1
            out, _ = capsys.readouterr()
            assert out == ""

        def test_prints_one_line_without_the_token_when_github_refuses_it(self, capsys, monkeypatch):
            """prints one line without the token when GitHub refuses it

            Given a token that GitHub answers with 401, `main()` returns 1 and prints one line, with no error trace, in
            which the token's value appears nowhere on standard output or standard error.
            """
            def refuse(self, path, **params):
                raise red_main.GitHubError(f"GitHub answered 401 to GET {path}: Bad credentials")

            monkeypatch.setattr(red_main.Api, "pages", refuse)
            assert red_main.main({"RED_MAIN_TOKEN": "secret-value"}) == 1
            out, err = capsys.readouterr()
            assert "secret-value" not in out + err
            assert err.count("\n") == 1 and "Traceback" not in err
