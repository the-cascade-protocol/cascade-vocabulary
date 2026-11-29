import base64
import hashlib
import subprocess
import sys

from contract import ROOT


def ni(octets):
    return base64.urlsafe_b64encode(hashlib.sha256(octets).digest()).decode("ascii").rstrip("=")


def run(*args, cwd):
    done = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def rule_list(query, query_bytes):
    return (f'<urn:row> cascade:queryPath "matcher/{query}" ;\n    cascade:queryHash <ni:///sha-256;{ni(query_bytes)}> .\n').encode()


class TestChecksOfTheReHashScript:
    """Checks of the re-hash script · tests/rehash_rule_lists.py

    The script writes the hash of an edited matcher query into every rule list row that named the query's old bytes, and
    leaves every other row as it is. The case runs it in a scratch clone with `--was HEAD`.
    """

    class TestGivenAQueryEdited:
        def test_rehashes_only_the_rows_that_named_its_old_bytes(self, tmp_path):
            """rehashes only the rows that named its old bytes

            Of two rule lists, each naming one query, only the list naming the edited query is written, and with the hash
            of the edited query's bytes.
            """
            before = b"SELECT ?record ?other WHERE { ?record ?p ?other }\n"
            after = b"SELECT ?record ?other WHERE { ?record ?p ?other FILTER (?record != ?other) }\n"
            untouched = b"SELECT ?record ?other WHERE { ?other ?p ?record }\n"
            lists = {"5d0e7c34-6b1a-4e2f-9a58-2c4f0d8e1b73": "one.rq", "1cbf0000-0000-4000-8000-000000000000": "other.rq"}
            files = {
                "queries/matcher/one.rq": before,
                "queries/matcher/other.rq": untouched,
                "runtime/rule-list/5d0e7c34-6b1a-4e2f-9a58-2c4f0d8e1b73.ttl": rule_list("one.rq", before),
                "runtime/rule-list/1cbf0000-0000-4000-8000-000000000000.ttl": rule_list("other.rq", untouched),
                "tests/rehash_rule_lists.py": (ROOT / "tests" / "rehash_rule_lists.py").read_bytes(),
            }
            for name, octets in files.items():
                (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
                (tmp_path / name).write_bytes(octets)
            for command in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "was"]):
                run("git", *command, cwd=tmp_path)
            (tmp_path / "queries/matcher/one.rq").write_bytes(after)
            run(sys.executable, "-I", "tests/rehash_rule_lists.py", "--was", "HEAD", cwd=tmp_path)
            now = {"one.rq": after, "other.rq": untouched}
            for name, query in lists.items():
                assert (tmp_path / "runtime" / "rule-list" / f"{name}.ttl").read_bytes() == rule_list(query, now[query])
