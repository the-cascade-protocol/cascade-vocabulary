"""A fixture: a few Turtle files laid out like a pod, beside the test manifest of what queries give over it. It is built
as runtime/rules.md says a pod is queried at a step: each file a graph named by the pod's address and its path, the
lens's derived state, and the layout. A .trig file holds table versions' rows, each in the graph its version names, as
the matcher reads them (M13)."""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, RDFS

from contract import LAYOUT, CASCADE, QUERIES, ROOT, derivations, named, query
from engines import ENGINES, parsed
from naming import query_fingerprint

ADDRESS = "https://pod.example/"
DERIVED = "urn:cascade:derived:"
LAYOUT_GRAPH = "urn:cascade:pod-layout"
MF_MANIFEST = URIRef("http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#Manifest")


@dataclass(frozen=True)
class Fixture:
    manifest: Path

    @property
    def folder(self):
        return self.manifest.parent

    @property
    def name(self):
        return self.folder.name

    @property
    def comment(self):
        """What the manifest says the fixture shows."""
        return manifest_comment(self.manifest)

    def files(self):
        return sorted(path.relative_to(self.folder).as_posix() for path in self.folder.rglob("*.ttl")
                      if path != self.manifest)

    def build(self, engine, lens, without=frozenset()):
        """The pod of the fixture's files, or, as a rebuild from fewer originals makes it, of all but those `without`
        names."""
        assert without <= set(self.files()), without - set(self.files())
        def loaded():
            store = ENGINES[engine]()
            for path in self.files():
                if path not in without:
                    store.load(self.folder / path, ADDRESS + path)
            for path in sorted(self.folder.glob("*.trig")):
                store.load_graphs(path, ADDRESS + path.name)
            return store

        store = loaded()
        derive(store, lens, loaded)
        store.add(layout(), LAYOUT_GRAPH)
        return store


@cache
def manifest_comment(manifest):
    graph = Graph().parse(manifest, format="turtle")
    return str(graph.value(graph.value(None, RDF.type, MF_MANIFEST), RDFS.comment) or "")


@cache
def layout():
    return parsed(LAYOUT, ADDRESS)


def derive(store, lens, loaded=None):
    """Runs each derivation and the lens in turn, the matcher judgments M7 keeps across table versions and those M28 ends
    just before the lens, adding its triples to the store and then all of them as the lens's graph. Without `loaded`, which
    gives the pod's files in a store of their own, every Same M28 may end counts."""
    held = store.triples()
    derived = set()
    for relative in derivations(lens):
        if relative == named("lenses")[lens]:
            added = (kept(store) | (ended(store, lens, loaded) if loaded else set())) - held
            store.add(added)
            held |= added
            derived |= added
        added = store.construct(query(relative)) - held
        store.add(added)
        held |= added
        derived |= added
    store.add(derived, DERIVED + lens)


STALE_MATCHER_JUDGMENTS = """
PREFIX cascade: <https://ns.cascadeprotocol.org/cascade#>
PREFIX pav: <http://purl.org/pav/>
PREFIX prov: <http://www.w3.org/ns/prov#>
SELECT DISTINCT ?judgment ?now ?hash ?member WHERE {
  ?judgment prov:wasAttributedTo cascade:CascadeMatcher ; cascade:verdict cascade:Same ; cascade:matcherRule ?rule ;
         prov:wasDerivedFrom ?input ; prov:hadMember ?member .
  ?assertion cascade:assertedJudgment ?judgment .
  FILTER NOT EXISTS { ?retraction prov:invalidated ?assertion }
  ?input prov:specializationOf ?series .
  ?series a cascade:ReferenceSeries ; pav:hasCurrentVersion ?now .
  FILTER (?now != ?input)
  ?ruleList pav:hasCurrentVersion ?current .
  ?row cascade:rowOfRuleListVersion ?current ; cascade:matcherRule ?rule ; cascade:queryHash ?hash .
}"""


@cache
def comparisons():
    return {query_fingerprint(path.read_bytes()): path.read_text(encoding="utf-8")
            for path in sorted((QUERIES / "matcher").glob("*.rq"))}


def kept(store):
    """M7: each matcher judgment with an assertion no retraction invalidates that used a version of a series whose current
    version is another, and whose rule's query in the current rule list, over that current version's rows, joins one of
    its members to each of the others."""
    judgments = {}
    for row in store.select(STALE_MATCHER_JUDGMENTS):
        judgments.setdefault((row["judgment"], row["now"], str(row["hash"])), set()).add(row["member"])
    joined = {}
    for _, _, hash in judgments:
        if hash not in joined:
            text = comparisons().get(hash)
            joined[hash] = set() if text is None else {
                (row["record"], row["other"], row.get("origin")) for row in store.select(text)}
    return {(judgment, CASCADE.membersJoinedByCurrentTableVersion, now)
            for (judgment, now, hash), members in judgments.items()
            if any(all((one, other, now) in joined[hash] for other in members - {one}) for one in members)}


JUDGED_AGAIN = """
PREFIX cascade: <https://ns.cascadeprotocol.org/cascade#>
PREFIX pav: <http://purl.org/pav/>
PREFIX prov: <http://www.w3.org/ns/prov#>
SELECT DISTINCT ?judgment ?rule ?member WHERE {
  ?judgment prov:wasAttributedTo cascade:CascadeMatcher ; cascade:verdict cascade:Same ; cascade:matcherRule ?rule ;
         prov:hadMember ?member .
  FILTER (?rule = cascade:SameConditionBusinessIdentifierWithinOneOrganizationRule || EXISTS {
    ?judgment prov:hadMember ?changed .
    ?changed cascade:recordKind [] ; pav:hasCurrentVersion ?version .
    FILTER NOT EXISTS { ?judgment prov:wasDerivedFrom ?version } })
}"""

NEGATIVE = """
PREFIX cascade: <https://ns.cascadeprotocol.org/cascade#>
PREFIX pav: <http://purl.org/pav/>
PREFIX prov: <http://www.w3.org/ns/prov#>
SELECT DISTINCT ?record ?judgment WHERE {
  ?record cascade:recordKind [] .
  { ?record pav:hasCurrentVersion ?version }
  UNION { ?judgment cascade:verdict cascade:Same ; prov:wasDerivedFrom ?version . ?version prov:specializationOf ?record }
  ?version %s ?value . %s }"""

# The kinds of which a record that says no is marked beside one of another entry (C6h), so no join need hold the two.
MARKED_APART = (CASCADE.AllergyOrIntolerance, CASCADE.Vaccination, CASCADE.MedicalProcedure)
SAYS_NO = {CASCADE.RefutedStatement, CASCADE.StatedAbsentStatement, CASCADE.NotDoneStatement, CASCADE.NoneKnownStatement}


@cache
def judged_again():
    """The query of each rule of the current rule list whose Sames M28 judges again, every rule but a medication's,
    whether it compares conditions, and whether it compares a kind two entries of which C6h's says-no holds between."""
    rows = Graph()
    for path in sorted((ROOT / "runtime" / "rule-list").glob("*.ttl")):
        rows.parse(path, format="turtle")
    return {rule: ((QUERIES / str(rows.value(row, CASCADE.queryPath))).read_text(encoding="utf-8"),
                   (row, CASCADE.appliesToClass, CASCADE.ProblemOrDiagnosis) in rows,
                   any((row, CASCADE.appliesToClass, kind) in rows for kind in MARKED_APART))
            for row, rule in rows.subject_objects(CASCADE.matcherRule)
            if (row, CASCADE.queryPath, None) in rows
            and (row, CASCADE.appliesToClass, CASCADE.PrescribedOrReportedMedication) not in rows}


@cache
def negative_statements():
    """A query for each statement of cascade:NegativeStatements: the records whose current version states it (M26), and, with
    their judgment, those a Same was made from a version of that states it."""
    terms = Graph().parse(ROOT / "ontologies" / "cascade.ttl", format="turtle")
    found = {}
    for statement in terms.subjects(CASCADE.negativeProperty):
        value = terms.value(statement, CASCADE.negativeValue)
        classes = [f"?record a {each.n3()} ." for each in terms.objects(statement, CASCADE.appliesToClass)]
        found[statement] = NEGATIVE % (
            terms.value(statement, CASCADE.negativeProperty).n3(),
            ("" if value is None else f"FILTER (STR(?value) = {Literal(str(value)).n3()}) ")
            + " UNION ".join("{ %s }" % each for each in classes))
    return found


def ended(store, lens, loaded):
    """M28: each matcher's Same a member of which has another current version than it was made from, or that rests on a
    condition's number, whose rule gives no one of its members with each of the others, over the pod as it is derived while
    every such Same counts; or whose members are some negative and some not, but for conditions, which
    derivations/different-pairs.rq keeps apart, and, of a kind that is not marked between entries, for a Same made from no
    negative version whose negative members all say no as says-no reads it (C6h)."""
    judgments = {}
    for row in store.select(JUDGED_AGAIN):
        if row["rule"] in judged_again():
            judgments.setdefault((row["judgment"], row["rule"]), set()).add(row["member"])
    if not judgments:
        return set()
    counted = loaded()
    derive(counted, lens)
    negative, says_no, made_of_no = set(), set(), set()
    for statement, asked in negative_statements().items():
        for row in counted.select(asked):
            if row.get("judgment") is not None:
                made_of_no.add(row["judgment"])
                continue
            negative.add(row["record"])
            if statement in SAYS_NO:
                says_no.add(row["record"])

    def hides_a_yes(judgment, rule, members):
        return bool(members & negative) and bool(members - negative) and (
            judged_again()[rule][2] or judgment in made_of_no or not members & negative <= says_no)
    joined = {rule: {(row["record"], row["other"]) for row in counted.select(judged_again()[rule][0])}
              for rule in {rule for _, rule in judgments}}
    return {(judgment, CASCADE.membersNoLongerJoined, Literal(True))
            for (judgment, rule), members in judgments.items()
            if not judged_again()[rule][1] and hides_a_yes(judgment, rule, members)
            or not any(all((one, other) in joined[rule] for other in members - {one}) for one in members)}


FIXTURES = [Fixture(manifest) for manifest in sorted((ROOT / "tests" / "fixtures").glob("*/manifest.ttl"))]


def on_its_worker(fixture, *values, id, marks=(), says=None, part=None):
    """A case about the fixture, run on the worker that builds it, so each fixture is built once a run. A case with a
    `part` is run with the cases of that part alone and builds the fixture again on the worker that draws it: for a case
    that takes seconds on rdflib, which the other cases of the fixture should not wait behind. The tests page shows what it says, else what the
    fixture's manifest says the fixture shows."""
    group = fixture.name if part is None else f"{fixture.name}/{part}"
    return pytest.param(fixture, *values, id=id,
                        marks=[pytest.mark.xdist_group(group), pytest.mark.says(says or fixture.comment), *marks])


@cache
def _built(fixture, engine, lens, without):
    return fixture.build(engine, lens, without)


def built_once(fixture, engine, lens, without=()):
    return _built(fixture, engine, lens, frozenset(without))
