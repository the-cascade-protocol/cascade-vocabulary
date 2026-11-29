import re

from contract import feature_documents
from naming import CASCADE, named


def inputs_of(cell):
    """A cell's rule and its inputs: items separated by commas, a list as its items in parentheses, cascade: standing for
    the namespace."""
    items = []
    for listed, single in re.findall(r"\(([^()]*)\)|([^,()]+)", cell):
        if single.strip():
            items.append(single.strip())
        elif not single:
            items.append([part.strip() for part in listed.split(",") if part.strip()])
    full = lambda item: CASCADE + item.removeprefix("cascade:") if item.startswith("cascade:") else item
    rule, *rest = [[full(i) for i in item] if isinstance(item, list) else full(item) for item in items]
    return rule.removeprefix(CASCADE), rest


def names_beside_inputs():
    for _, _, pickles in feature_documents():
        for pickle in pickles:
            for step in pickle["steps"]:
                header, *rows = [[cell["value"] for cell in row["cells"]]
                                 for row in step.get("argument", {}).get("dataTable", {}).get("rows", [])] or [[]]
                if {"inputs", "name"} <= set(header):
                    yield from ((row[header.index("inputs")], row[header.index("name")]) for row in rows)


class TestNamesAFeatureWrites:
    """Names a feature writes beside their inputs · runtime/*.feature, conformance/*/*.feature, runtime/steps.md

    A table in a feature may give a thing's name in a `name` column beside an `inputs` column: the naming rule, then
    what the rule is given. A runtime that runs the feature compares names, so one wrong cell fails every runtime.

    @rule naming N6
    """

    class TestGivenAnyTableWithInputsAndAName:
        """given any table with an `inputs` and a `name` column"""

        def test_holds_no_name_that_its_rule_does_not_give(self):
            """holds no name that the rule its inputs begin with does not give

            Each `inputs` cell, the rule then what the rule is given, is read and the name that rule gives from those
            inputs is compared with the name written beside it; at least thirteen pairs are read, and a pair whose
            names differ fails.
            """
            pairs = sorted(set(names_beside_inputs()))
            assert len(pairs) >= 13
            assert [(inputs, name) for inputs, name in pairs if named(*inputs_of(inputs)) != name] == []



class TestChecksOfTheNameCheck:
    """Checks of the check on a feature's names · tests/test_naming.py

    The rule above is checked by functions of this module. This case shows the reader of a cell a cell with a list in it,
    so a table whose names are all right is not passed only because its cells were misread.
    """

    class TestInputsOf:
        """`inputs_of()`"""

        def test_reads_a_cell_as_the_rule_then_its_inputs_with_a_list_in_parentheses(self):
            """reads a cell as the rule, then its inputs, with a list in parentheses

            Given a cell of the matcher judgment rule with two lists and one of the snapshot rule with an empty list,
            `inputs_of()` returns the rule's name and its inputs in order, each list as a list and `cascade:` written
            out as the namespace.
            """
            assert inputs_of("cascade:MatcherJudgmentNamingRule, cascade:m, r, j, (b, a), (u)") == (
                "MatcherJudgmentNamingRule", [CASCADE + "m", "r", "j", ["b", "a"], ["u"]])
            assert inputs_of("cascade:SnapshotNamingRule, a, (), (p), h") == ("SnapshotNamingRule", ["a", [], ["p"], "h"])
