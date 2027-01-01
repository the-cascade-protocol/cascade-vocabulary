import hashlib
from collections import Counter

import pytest
from rdflib import RDF, Graph, URIRef
from rdflib.namespace import DCTERMS

from contract import CASCADE, PROV, named, query
from engines import ENGINES, bound_to_records, marked_groups
from manifests import entries, failure, lens_name, row
from pods import ADDRESS, FIXTURES, built_once, on_its_worker

LENSES = sorted(named("lenses"))


def entry_id(fixture, entry):
    """What a case's id says once of the fixture and its entry. Ignoring a leading `matcher-` and `the-`, an entry whose
    words run inside the fixture's is the fixture's name; a fixture whose words run inside the entry's is the entry's
    name, behind `matcher-` for a matcher fixture; any other pair is joined. No name is cut."""
    def words(name):
        return name.removeprefix("matcher-").removeprefix("the-").split("-")

    def runs_inside(inner, outer):
        return any(outer[start:start + len(inner)] == inner for start in range(len(outer) - len(inner) + 1))

    said, entered = words(fixture.name), words(entry.name)
    if runs_inside(entered, said):
        return fixture.name
    if runs_inside(said, entered):
        return f"matcher-{entry.name}" if fixture.name.startswith("matcher-") and not entry.name.startswith("matcher-") else entry.name
    return f"{fixture.name}-{entry.name}"


SLOW_ON_RDFLIB = ("matcher-same-variation-through-current-tables", "matcher-same-result-by-value-and-unit",
                  "matcher-same-product-code", "matcher-same-note-type-and-text")


def slow_on_rdflib(fixture):
    """Whether a case of the fixture takes seconds on rdflib, which evaluates a comparison once for each record it is
    bound to: the fixture's cases are each a part of its group, built again on the worker that draws one."""
    return fixture.name.startswith(SLOW_ON_RDFLIB)


ENTRIES = [on_its_worker(fixture, entry, id=entry_id(fixture, entry), says=f"{fixture.comment} {entry.comment}",
                         part=entry.name if slow_on_rdflib(fixture) else None)
           for fixture in FIXTURES for entry in entries(fixture.manifest)]


MARKED = {name: relative for name, relative in named("matcher").items() if marked_groups(query(relative))}
CURRENT_VERSIONS = "SELECT DISTINCT ?record WHERE { ?record <http://purl.org/pav/hasCurrentVersion> [] }"


IN_ENTRY = "SELECT ?entry WHERE { ?record <https://ns.cascadeprotocol.org/cascade#inEntry> ?entry }"
LEFT_OUT = "SELECT ?reason WHERE { ?record <https://ns.cascadeprotocol.org/cascade#leftOutFor> ?reason }"
LINK_MEMBERS = """
    PREFIX prov: <http://www.w3.org/ns/prov#>
    PREFIX cascade: <https://ns.cascadeprotocol.org/cascade#>
    SELECT ?member ?fromMember WHERE { ?judgment prov:hadMember ?member OPTIONAL { ?judgment cascade:fromMember ?fromMember } }"""


PERSONS_JUDGMENTS = """
    PREFIX prov: <http://www.w3.org/ns/prov#>
    PREFIX cascade: <https://ns.cascadeprotocol.org/cascade#>
    SELECT ?judgment WHERE { ?judgment a cascade:Judgment ; prov:wasAttributedTo/a prov:Person }"""


MATCHER_FIXTURES = [on_its_worker(fixture, id=fixture.name) for fixture in FIXTURES if fixture.name.startswith("matcher-")]


def rows_of(store, text):
    return Counter(row(found) for found in store.select(text))


def every_other_current_record(store):
    return sorted(str(found["record"]) for found in store.select(CURRENT_VERSIONS))[::2]


class TestWhatEachQueryGives:
    """What each query gives over a small pod · tests/fixtures/*/manifest.ttl

    A fixture is a few Turtle files laid out as a pod, with a manifest of the rows that queries give over it. Each fixture
    shows one behaviour, and a runtime whose engine gives other rows over the same files has that behaviour wrong.
    """

    class TestGivenAQueryAFixturesManifestLists:
        """given a query that a fixture's manifest lists"""

        @pytest.mark.parametrize("fixture, entry", ENTRIES)
        def test_gives_the_rows_the_manifest_expects_on_each_engine(self, fixture, entry):
            """gives the rows the manifest expects, on each engine

            For each query a fixture's manifest lists, the fixture is built on Oxigraph and on rdflib under the entry's
            lens, the query is run on each, and its rows are compared with the entry's expected result; an engine that
            gives other rows fails. Where the query ends in an ORDER BY the rows are compared in the order the result
            lists them, the rows its keys tie as a set.
            """
            stores = {engine: built_once(fixture, engine, lens_name(entry.lens)) for engine in sorted(ENGINES)}
            failed = {engine: why for engine, store in stores.items() if (why := failure(entry, store))}
            assert not failed, "\n\n".join(f"on {engine}:\n{why}" for engine, why in failed.items())

    class TestGivenAnImmunizationASecondSourceJoins:
        """given `a-second-source-joins-an-immunization`, its pod built with and without each original"""

        JOINS = next(fixture for fixture in FIXTURES if fixture.name == "a-second-source-joins-an-immunization")
        PORTAL, DOWNLOAD = URIRef("urn:x:mmrFromPortal"), URIRef("urn:x:mmrFromDownload")

        @staticmethod
        def entry_named_from(member):
            return URIRef(f"urn:cascade:entry:{hashlib.sha256(str(member).encode()).hexdigest()}")

        def asked(self, text, record, without):
            store = built_once(self.JOINS, "oxigraph", LENSES[0], frozenset(without))
            return store.select(text.replace("?record", f"<{record}>"))

        def shows(self, record, *without):
            return {(record, row["entry"]) for row in self.asked(IN_ENTRY, record, without)}

        @pytest.mark.xdist_group(JOINS.name)
        def test_shows_the_first_record_in_the_entry_renamed_for_both_records_once_the_second_joins(self):
            """shows the first record, once the second source joins, in the entry renamed from the record that sorts first, which holds both"""
            before = self.shows(self.PORTAL, "download.ttl", "judgments.ttl")
            after = self.shows(self.PORTAL) | self.shows(self.DOWNLOAD)
            renamed = self.entry_named_from(self.DOWNLOAD)
            assert before == {(self.PORTAL, self.entry_named_from(self.PORTAL))}
            assert after == {(self.PORTAL, renamed), (self.DOWNLOAD, renamed)}

        @pytest.mark.xdist_group(JOINS.name)
        def test_shows_a_record_whose_original_was_removed_in_no_entry_and_gives_no_reason(self):
            """shows a record whose original was removed in no entry once the pod is rebuilt, and gives no reason it is in none

            So the pod no longer holds it, which a record left out of every entry, with its reason, is not.
            """
            removed = ("portal.ttl",)
            assert self.shows(self.PORTAL, *removed) == set()
            assert self.asked(LEFT_OUT, self.PORTAL, removed) == []
            assert self.shows(self.DOWNLOAD, *removed) == {(self.DOWNLOAD, self.entry_named_from(self.DOWNLOAD))}

    class TestGivenAConcernLinkedToARecordASecondSourceJoins:
        """given `a-concern-links-to-three-records`, its pod built with and without the download that joins its anemia"""

        LINKS = next(fixture for fixture in FIXTURES if fixture.name == "a-concern-links-to-three-records")
        LINK, ANEMIA = URIRef("urn:x:tiredIsAbout"), URIRef("urn:x:anemia")

        def link_rows(self, without):
            store = built_once(self.LINKS, "oxigraph", LENSES[0], frozenset(without))
            return {(row["member"], row["fromMember"]) for row in store.select(LINK_MEMBERS.replace("?judgment", f"<{self.LINK}>"))}

        def entries_showing_the_anemia(self, without):
            store = built_once(self.LINKS, "oxigraph", LENSES[0], frozenset(without))
            return {row["entry"] for row in store.select(IN_ENTRY.replace("?record", f"<{self.ANEMIA}>"))}

        @pytest.mark.xdist_group(LINKS.name)
        def test_names_the_same_records_once_a_rebuild_has_renamed_the_entry_that_shows_one(self):
            """names the same records once a rebuild has renamed the entry that shows one of them"""
            before = ("download.ttl", "same.ttl")
            assert self.entries_showing_the_anemia(before) != self.entries_showing_the_anemia(())
            assert self.link_rows(before) == self.link_rows(()) != set()

    class TestGivenAPersonsJudgmentsStandingReplacedAndRetracted:
        """given a person's judgments that stand, are replaced, have their replacement taken back, or are retracted"""

        @pytest.mark.parametrize("name", ["which-judgments-count", "a-replacement-that-was-taken-back"])
        def test_reads_a_persons_judgment_exactly_when_the_everyday_lens_counts_it(self, name):
            """reads a person's judgment in `derivations/revision-judgments.rq` exactly when the everyday lens counts it

            Each person-attributed judgment gets probe triples for three verdicts (erroneous, before, clock-discounted);
            the judgments `revision-judgments.rq` writes a result for are compared with those the everyday lens marks as
            counted, and must be the same set for each verdict.
            """
            fixture = next(fixture for fixture in FIXTURES if fixture.name == name)
            store = ENGINES["oxigraph"]()
            for path in fixture.files():
                store.load(fixture.folder / path, ADDRESS + path)
            judgments = {row["judgment"] for row in store.select(PERSONS_JUDGMENTS)}
            assert judgments
            probe = lambda judgment, role: URIRef(f"urn:probe:{role}:{judgment}")
            store.add({triple for judgment in judgments for triple in (
                (judgment, CASCADE.verdict, CASCADE.Erroneous), (judgment, PROV.hadMember, probe(judgment, "wrong")),
                (probe(judgment, "wrong"), RDF.type, CASCADE.Revision),
                (judgment, CASCADE.verdict, CASCADE.Before), (judgment, CASCADE.earlierMember, probe(judgment, "earlier")),
                (judgment, PROV.hadMember, probe(judgment, "later")),
                *((probe(judgment, role), CASCADE.revisionOf, probe(judgment, "record")) for role in ("earlier", "later")),
                (judgment, CASCADE.verdict, CASCADE.ClockDiscounted), (judgment, PROV.hadMember, probe(judgment, "act")))})
            read = store.construct(query("derivations/revision-judgments.rq"))
            counted = {judgment for judgment, _, _ in store.construct(query(named("lenses")["everyday"]))} & judgments
            assert counted and counted != judgments
            assert {j for j in judgments if (probe(j, "wrong"), CASCADE.revisionJudgedErroneousBy, j) in read} == counted
            assert {j for j in judgments if (probe(j, "earlier"), CASCADE.judgedBefore, probe(j, "later")) in read} == counted
            assert {j for j in judgments if (probe(j, "act"), CASCADE.clockDiscountedBy, j) in read} == counted


class TestMatcherComparisons:
    """Matcher comparisons a runtime binds to records · queries/matcher/, runtime/rule-list/"""

    class TestGivenAMatcherFixture:
        """given a fixture named `matcher-…`"""

        @pytest.mark.parametrize("fixture", MATCHER_FIXTURES)
        def test_gives_bound_in_the_groups_it_marks_the_rows_it_gives_unbound(self, fixture):
            """gives, bound in the groups it marks, the rows it gives unbound for the same records"""
            store = built_once(fixture, "oxigraph", LENSES[0])
            records = every_other_current_record(store)
            assert MARKED and records
            for name, relative in MARKED.items():
                text = query(relative)
                unbound = Counter(row(found) for found in store.select(text) if str(found["record"]) in records)
                assert rows_of(store, bound_to_records(text, records)) == unbound, name


# The bases whose time is another triple of the revision or its document, in the order C1 takes them. The others name the
# start of the act that generated the revision, which is its prov:generatedAtTime (N4), but for an entry said earlier (D3).
BASIS_SOURCES = {
    CASCADE.ObservedFromDocumentCreated: DCTERMS.created,
    CASCADE.ObservedFromSourceChanged: URIRef("http://purl.org/pav/lastUpdateOn"),
    CASCADE.ObservedFromAnswered: CASCADE.answeredAsOf,
    CASCADE.ObservedFromGathered: CASCADE.gatheredOn,
    CASCADE.ObservedFromRetrieved: URIRef("http://purl.org/pav/retrievedOn"),
    CASCADE.ObservedFromReceived: CASCADE.receivedOn,
}


@pytest.mark.parametrize("fixture", [pytest.param(fixture, id=fixture.name) for fixture in FIXTURES])
def test_observed_as_of_is_the_time_its_basis_names(fixture):
    """No shape can see a fixture whose revision states one basis and another time, or a basis C1 takes after one it has."""
    graph = Graph()
    for path in fixture.files():
        graph.parse(fixture.folder / path, format="turtle", publicID=ADDRESS + path)
    wrong = []
    for revision, basis in graph.subject_objects(CASCADE.observedAsOfBasis):
        documents = {*graph.objects(revision, PROV.wasDerivedFrom), *graph.objects(revision, PROV.hadPrimarySource)}
        subjects = {revision, *documents}
        first = next((name for name, time in BASIS_SOURCES.items() for subject in subjects
                      if graph.value(subject, time)), basis)
        if first != basis and documents:
            wrong.append((str(revision), str(basis).split("#")[1], "has", str(first).split("#")[1]))
        if basis == CASCADE.ObservedFromDocumentCreated:
            continue  # ranked from a time that may be partial or zoneless (C1), so not equal to it
        if basis in BASIS_SOURCES:
            sources = [time for subject in subjects if subject for time in graph.objects(subject, BASIS_SOURCES[basis])]
        elif basis == CASCADE.ObservedFromEntrySessionStarted:  # when it was said, which may be before it was written (D3)
            starts = [time for session in graph.objects(revision, PROV.wasGeneratedBy) for time in graph.objects(session, PROV.startedAtTime)]
            sources = starts or list(graph.objects(revision, PROV.generatedAtTime))
        else:
            sources = list(graph.objects(revision, PROV.generatedAtTime))
        observed = graph.value(revision, CASCADE.observedAsOf)
        if observed.toPython() not in [time.toPython() for time in sources]:
            wrong.append((str(revision), str(basis).split("#")[1], str(observed), [str(time) for time in sources]))
    assert not wrong
