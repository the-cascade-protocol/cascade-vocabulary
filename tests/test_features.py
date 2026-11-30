from functools import cache

import pytest
from rdflib import Variable
from rdflib.namespace import RDF
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue

from contract import PROV, QUERIES, CASCADE, ROOT
from engines import parsed
from naming import query_fingerprint

PREFIXES = "".join(f"PREFIX {prefix}: <{base}>\n" for prefix, base in {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "xsd": "http://www.w3.org/2001/XMLSchema#", "prov": "http://www.w3.org/ns/prov#", "pav": "http://purl.org/pav/",
    "dct": "http://purl.org/dc/terms/", "bridge": "https://ns.cascadeprotocol.org/bridge/v1-draft#",
    "oa": "http://www.w3.org/ns/oa#", "cascade": "https://ns.cascadeprotocol.org/cascade#",
}.items())


@cache
def rule_lists():
    """Each rule list the features and kits carry, parsed, by its path under the vocabulary."""
    return {path.relative_to(ROOT).as_posix(): rows
            for path in sorted(path for top in ("runtime", "conformance")
                               for index in (ROOT / top).rglob("references.ttl") for path in index.parent.glob("*.ttl"))
            for rows in [parsed(path)] if (None, RDF.type, CASCADE.RuleListRow) in rows}


@cache
def guarded(kinds, query):
    """Whether a query reads GRAPH ?origin exactly when its row names one table kind, and joins, outside any graph, the
    one triple ?origin prov:specializationOf/cascade:tableKind on that kind."""
    origin, guard = Variable("origin"), PROV.specializationOf / CASCADE.tableKind
    found, reads = set(), False

    def walk(node, joined):
        nonlocal reads
        if isinstance(node, list):
            for item in node:
                walk(item, joined)
        elif isinstance(node, CompValue):
            if node.name == "Graph" and node.term == origin:
                reads = True
            if node.name == "BGP" and joined:
                found.update(o for s, p, o in node.triples if s == origin and p == guard)
            for key, value in node.items():
                walk(value, joined and node.name not in ("Graph", "Union", "Minus")
                     and (node.name, key) != ("LeftJoin", "p2"))

    walk(prepareQuery(query).algebra, True)
    return found == kinds and len(kinds) <= 1 and reads == bool(kinds)


class TestRuleLists:
    """Rule lists the features and kits carry · runtime/rule-list/, **/references/*.ttl

    A rule list names each comparison the matcher runs by its path and by its fingerprint (N5), and the table kind it
    reads. The lists under the features' and kits' scripted input are held to that, but for two that show a mismatch.

    @rule matcher M4
    @rule matcher M4b
    @rule matcher M7
    """

    class TestGivenEveryRuleList:
        """given every rule list a feature or a kit carries

        The files that hold rule list rows beside a `references.ttl` under `runtime/` or `conformance/`.
        """

        def test_names_only_comparisons_under_matcher(self):
            """names only comparisons under `matcher/`"""
            lists = rule_lists()
            assert lists
            elsewhere = sorted((path, str(rows.value(row, CASCADE.queryPath))) for path, rows in lists.items()
                               for row in rows.subjects(RDF.type, CASCADE.RuleListRow)
                               if not str(rows.value(row, CASCADE.queryPath)).startswith("matcher/"))
            assert elsewhere == []

        def test_names_the_fingerprint_of_its_comparison(self):
            """names the fingerprint of its comparison, but for the two lists that show a mismatch"""
            lists = rule_lists()
            assert lists
            mismatched = {("/".join(path.split("/")[-3:-1]), str(rows.value(row, CASCADE.queryPath)))
                          for path, rows in lists.items() for row in rows.subjects(RDF.type, CASCADE.RuleListRow)
                          if query_fingerprint((QUERIES / str(rows.value(row, CASCADE.queryPath))).read_bytes())
                          != str(rows.value(row, CASCADE.queryHash))}
            assert mismatched == {("finn/references", "matcher/same-code-key-joined-first.rq"),
                                  ("tables/app-new-rules", "matcher/same-code-and-day-or-exact-time-key-joined-first.rq")}

        def test_reads_a_tables_rows_exactly_when_its_row_names_one_table_kind(self):
            """reads a table's rows exactly when its row names one table kind, joined on that kind

            For each rule list row, its query reads `GRAPH ?origin` exactly when the row names a table kind, and then
            joins `?origin prov:specializationOf/cascade:tableKind` on that one kind outside any graph, OPTIONAL or
            UNION.
            """
            lists = rule_lists()
            assert lists
            unguarded = {(path, str(rows.value(row, CASCADE.queryPath))) for path, rows in lists.items()
                         for row in rows.subjects(RDF.type, CASCADE.RuleListRow)
                         if not guarded(frozenset(rows.objects(row, CASCADE.tableKind)),
                                        (QUERIES / str(rows.value(row, CASCADE.queryPath))).read_text(encoding="utf-8"))}
            assert unguarded == set()


class TestChecksOfTheRuleListCheck:
    """Checks of the checks on a rule list · tests/test_features.py

    The rule above is checked by a function of this module. These cases show it a query that joins the guard and queries
    that only seem to, so a rule that every list keeps is known to be checked.
    """

    class TestGuarded:
        """`guarded()`"""

        def test_accepts_a_query_that_joins_the_guard_on_the_one_kind_its_row_names(self):
            """accepts a query that joins the guard on the one kind its row names

            Given a query that joins `?origin prov:specializationOf/cascade:tableKind` on the vaccine groups kind and
            reads `GRAPH ?origin`, and a row naming that kind, `guarded()` is true.
            """
            query = ("SELECT * { ?origin prov:specializationOf/cascade:tableKind cascade:VaccineGroups . "
                     "GRAPH ?origin { ?s ?p ?o } }")
            assert guarded(frozenset({CASCADE.VaccineGroups}), PREFIXES + query)

        @pytest.mark.parametrize("kinds, query", [
            ({CASCADE.VaccineGroups}, "# ?origin prov:specializationOf/cascade:tableKind cascade:VaccineGroups .\n"
                                      "SELECT * { GRAPH ?origin { ?s ?p ?o } }"),
        ], ids=["a guard only in a comment"])
        def test_refuses(self, kinds, query):
            """refuses a query that only seems to join the guard

            Given a guard only in a comment, `guarded()` is false.
            """
            assert not guarded(frozenset(kinds), PREFIXES + query)
