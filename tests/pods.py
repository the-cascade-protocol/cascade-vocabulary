"""A fixture: a few Turtle files laid out like a pod, beside the test manifest of what queries give over it. It is built
as runtime/rules.md says a pod is queried at a step: each file a graph named by the pod's address and its path, the
lens's derived state, and the layout. A .trig file holds table versions' rows, each in the graph its version names, as
the matcher reads them (M13)."""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest
from rdflib import Graph, URIRef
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
        store = ENGINES[engine]()
        for path in self.files():
            if path not in without:
                store.load(self.folder / path, ADDRESS + path)
        for path in sorted(self.folder.glob("*.trig")):
            store.load_graphs(path, ADDRESS + path.name)
        derive(store, lens)
        store.add(layout(), LAYOUT_GRAPH)
        return store


@cache
def manifest_comment(manifest):
    graph = Graph().parse(manifest, format="turtle")
    return str(graph.value(graph.value(None, RDF.type, MF_MANIFEST), RDFS.comment) or "")


@cache
def layout():
    return parsed(LAYOUT, ADDRESS)


def derive(store, lens):
    """Runs each derivation and the lens in turn, the matcher judgments M7 keeps across table versions just before the
    lens, adding its triples to the store and then all of them as the lens's graph."""
    held = store.triples()
    derived = set()
    for relative in derivations(lens):
        if relative == named("lenses")[lens]:
            added = kept(store) - held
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
