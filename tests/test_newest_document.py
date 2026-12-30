"""Which state of a record is current when documents give several, in every order they can be imported in. A small writer
puts in a pod what runtime/arrivals.feature A1 to A7 and A11 say an import writes, and the derivations read it back."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import permutations

import pytest
from rdflib import RDF, BNode, Literal, URIRef
from rdflib.namespace import DCTERMS, XSD

from contract import CASCADE, PROV, derivations, query
from engines import ENGINES

PAV = "http://purl.org/pav/"
CHANGED, RETRIEVED, RETRIEVER = (URIRef(PAV + name) for name in ("lastUpdateOn", "retrievedOn", "retrievedBy"))
CURRENT_VERSION = URIRef(PAV + "hasCurrentVersion")
RECORD, PERSON = URIRef("urn:x:record"), URIRef("urn:x:person")
EVERYDAY = derivations("everyday")
TO_THE_PICK = EVERYDAY[:EVERYDAY.index("derivations/current-revisions.rq") + 1]


@dataclass(frozen=True)
class Document:
    """What one document says of the record: its state, and the times the document, its source and its host give. `server`
    makes it a live pull from there; `kept_as` names its bytes, so two documents that share one are one file."""
    says: str
    made: str | None = None
    changed: str | None = None
    pulled: str | None = None
    answered: str | None = None
    gathered: str | None = None
    received: str | None = None
    server: str | None = None
    kept_as: str | None = None


def file(says, made=None, **times):
    return Document(says, made=made, **times)


def pull(says, pulled, server="https://a.example/fhir", **times):
    return Document(says, pulled=pulled, server=server, **times)


def time(text):
    return Literal(text if "T" in text else f"{text}T09:00:00Z", datatype=XSD.dateTime, normalize=False)


def as_written(text):
    kind = {4: XSD.gYear, 7: XSD.gYearMonth, 10: XSD.date}.get(len(text), XSD.dateTime)
    return Literal(text, datatype=kind, normalize=False)


def ranked(text):
    """C1: a creation time as the instant it is ranked at."""
    if len(text) > 10 and (text.endswith("Z") or text[-6] in "+-"):
        return time(text)
    return time(text + {4: "-01-01T00:00:00", 7: "-01T00:00:00", 10: "T00:00:00"}.get(len(text), "") + "+14:00")


class Pod:
    def __init__(self):
        self.triples, self.acts, self.revisions, self.kept, self.last = set(), 0, {}, {}, None

    def add(self, *triples):
        self.triples |= set(triples)

    def reads(self, engine="oxigraph"):
        """The record's current state, as the derivations up to the ladder's pick give it."""
        store = ENGINES[engine]()
        store.add(self.triples)
        for relative in TO_THE_PICK:
            store.add(store.construct(query(relative)))
        states = {str(o).rsplit(":", 1)[1] for s, p, o in store.triples() if (s, p) == (RECORD, CURRENT_VERSION)}
        assert len(states) < 2
        return next(iter(states), None)

    def import_(self, *documents):
        self.acts += 1
        started = Literal(f"{datetime(2026, 6, 1, 9, tzinfo=timezone.utc) + timedelta(days=self.acts):%Y-%m-%dT%H:%M:%SZ}",
                          datatype=XSD.dateTime)
        act, before = URIRef(f"urn:x:import-{self.acts}"), self.reads()
        if any([self.brings(act, started, each, f"{self.acts}-{number}", before) for number, each in enumerate(documents)]):
            snapshot = URIRef(f"urn:x:snapshot-{self.acts}")
            self.add((act, RDF.type, CASCADE.DocumentImport), (act, PROV.startedAtTime, started),
                     (snapshot, RDF.type, CASCADE.Snapshot), (snapshot, PROV.wasGeneratedBy, act))
            if self.last:
                self.add((snapshot, CASCADE.firstParentSnapshot, self.last))
            self.last = snapshot
        return act

    def brings(self, act, started, each, name, before):
        """Whether the import wrote anything for the document (A1)."""
        document = self.kept.get(each.kept_as)
        if document:
            if not each.server or each.made or each.answered or each.gathered or each.changed:
                return False
            self.add((act, PROV.used, document), (act, CASCADE.retrievedAgainOn, time(each.pulled)))
            return True
        document = self.kept[each.kept_as or name] = URIRef(f"urn:x:document-{name}")
        self.add((act, PROV.used, document))
        for value, term in ((each.made and as_written(each.made), DCTERMS.created),
                            (each.answered and time(each.answered), CASCADE.answeredAsOf),
                            (each.gathered and time(each.gathered), CASCADE.gatheredOn),
                            (each.pulled and time(each.pulled), RETRIEVED),
                            (each.received and time(each.received), CASCADE.receivedOn),
                            (each.server and CASCADE.CascadeRuntime, RETRIEVER),
                            (each.server and Literal(each.server), CASCADE.serverBaseUrl)):
            if value:
                self.add((document, term, value))
        self.arrives(act, started, each, document, name, before)
        return True

    def arrives(self, act, started, each, document, name, before):
        version, changed = URIRef(f"urn:x:version:{each.says}"), each.changed and time(each.changed)
        self.add((RECORD, RDF.type, CASCADE.ProblemOrDiagnosis), (version, PROV.specializationOf, RECORD),
                 (version, CASCADE.conditionName, Literal(each.says)))
        held = {revision: stamp for revision, (says, stamp) in self.revisions.items() if says == each.says}
        same = [revision for revision, stamp in held.items() if stamp == changed]
        if same:
            if not changed or each.made:
                self.add(*((document, CASCADE.repeatsState, revision) for revision in same))
        elif held and (not changed or each.says == before):
            state = BNode()
            self.add((document, CASCADE.repeatsState, state), (state, RDF.type, CASCADE.RepeatedState),
                     (state, CASCADE.version, version), *([(state, CHANGED, changed)] if changed else []))
        else:
            observed, basis = next((value, basis) for value, basis in (
                (each.made and ranked(each.made), CASCADE.ObservedFromDocumentCreated),
                (changed, CASCADE.ObservedFromSourceChanged),
                (each.answered and time(each.answered), CASCADE.ObservedFromAnswered),
                (each.gathered and time(each.gathered), CASCADE.ObservedFromGathered),
                (each.pulled and time(each.pulled), CASCADE.ObservedFromRetrieved),
                (each.received and time(each.received), CASCADE.ObservedFromReceived),
                (started, CASCADE.ObservedFromImportStarted)) if value)
            revision = URIRef(f"urn:x:revision-{name}")
            self.add((revision, RDF.type, CASCADE.Revision), (revision, CASCADE.revisionOf, RECORD),
                     (revision, CASCADE.version, version), (revision, PROV.generatedAtTime, started),
                     (revision, PROV.wasGeneratedBy, act), (revision, PROV.wasDerivedFrom, document),
                     (revision, CASCADE.observedAsOf, observed), (revision, CASCADE.observedAsOfBasis, basis),
                     *([(revision, CHANGED, changed)] if changed else []))
            self.revisions[revision] = (each.says, changed)

    def judged(self, verdict, *members, earlier=None):
        judgment = URIRef(f"urn:x:judgment-{len(self.triples)}")
        self.add((PERSON, RDF.type, PROV.Person), (judgment, RDF.type, CASCADE.Judgment),
                 (judgment, CASCADE.verdict, verdict), (judgment, PROV.wasAttributedTo, PERSON),
                 *((judgment, PROV.hadMember, member) for member in members),
                 *([(judgment, CASCADE.earlierMember, earlier)] if earlier else []))


IN_ANY_ORDER = {
    "two pulls of dated documents, the older document pulled last": ("resolved", [
        pull("resolved", "2026-06-01", made="2026-05-30"), pull("active", "2026-06-10", made="2023-05-31")]),
    "stopped and started again": ("active", [
        file("active", "2026-01-10"), file("stopped", "2026-02-10"), file("active", "2026-03-10")]),
    "ended, with an older document and a newer one that also says ended": ("stopped", [
        file("stopped", "2026-05-01"), file("active", "2026-03-01"), file("stopped", "2026-07-01")]),
    "stopped and started again, by change times alone": ("active", [
        file("active", changed="2026-01-10"), file("stopped", changed="2026-02-10"), file("active", changed="2026-03-10")]),
    "stopped and started again, by change times in dated documents": ("active", [
        file("active", "2026-01-11", changed="2026-01-10"), file("stopped", "2026-02-11", changed="2026-02-10"),
        file("active", "2026-03-11", changed="2026-03-10")]),
    "two dated pulls with change times, the older pulled last": ("resolved", [
        pull("resolved", "2026-06-01", made="2026-05-30", changed="2026-05-29"),
        pull("active", "2026-06-10", made="2023-05-31", changed="2023-05-30")]),
    "a stale copy, in a newer document, of a state its source has since changed": ("stopped", [
        file("active", "2026-01-11", changed="2026-01-10"), file("stopped", "2026-02-11", changed="2026-02-10"),
        file("active", "2026-03-11", changed="2026-01-10")]),
    "a newest document with no change time after two with one": ("active", [
        file("active", "2026-01-11", changed="2026-01-10"), file("stopped", "2026-02-11", changed="2026-02-10"),
        file("active", "2026-03-10")]),
    "a pull with no date and a document made before it": ("active", [
        pull("active", "2026-06-05"), file("resolved", "2026-05-30")]),
    "a pull with no date and a dated pull made after it": ("resolved", [
        pull("active", "2026-06-05"), pull("resolved", "2026-06-10", made="2026-06-09")]),
    "a pull with no date and an older document pulled after it": ("active", [
        pull("active", "2026-06-05"), pull("resolved", "2026-06-10", made="2026-05-30")]),
    "a record last changed in 2020 and pulled today, and a 2023 document": ("active", [
        pull("inactive", "2026-06-10", changed="2020-05-01"), file("active", "2023-05-31")]),
    "a document of today repeating a record last changed in 2020, and a 2023 document": ("inactive", [
        file("inactive", "2026-05-31", changed="2020-05-01"), file("active", "2023-05-31"),
        pull("inactive", "2026-06-10", changed="2020-05-01")]),
    "documents dated to the year, the month and the day": ("active", [
        file("active", "2023"), file("stopped", "2025-12"), file("active", "2026-01-02")]),
    "a document's time with no zone and one with a zone": ("active", [
        file("stopped", "2026-01-02T10:00:00"), file("active", "2026-01-02T10:00:00Z"), file("active", "2025")]),
    "a source that answered as of a time": ("stopped", [
        pull("active", "2026-06-05", answered="2026-01-01"), file("stopped", "2026-02-01"),
        pull("active", "2026-06-06", answered="2026-01-02")]),
    "records gathered on a day, and a document": ("active", [
        file("active", gathered="2026-03-10"), file("stopped", "2026-02-10"), file("active", "2026-01-10")]),
    "an undated file and a dated document": ("stopped", [file("active"), file("stopped", "2023-02-10")]),
    "an undated file received on a day, and a dated document": ("stopped", [
        file("active", received="2026-06-01"), file("stopped", "2023-02-10")]),
    "an undated file, a state it repeats and a document between": ("stopped", [
        file("active", "2026-01-10"), file("stopped", "2026-02-10"), file("active")]),
    "undated files received on three days": ("active", [
        file("active", received="2024-01-10"), file("stopped", received="2024-02-10"), file("active", received="2024-03-10")]),
    "an undated pull that repeats a state": ("active", [
        file("active", "2026-01-10"), file("stopped", "2026-02-10"), pull("active", "2026-03-10")]),
    "pulls of two servers with no date": ("active", [
        pull("active", "2026-06-10"), pull("stopped", "2026-06-01", server="https://b.example/fhir")]),
}

ORDERS = [pytest.param(expected, order, id=f"{name}, order {number}")
          for name, (expected, documents) in IN_ANY_ORDER.items()
          for number, order in enumerate(permutations(documents), 1)]


def imported_one_by_one(*documents):
    pod = Pod()
    for each in documents:
        pod.import_(each)
    return pod


class TestWhichStateIsNewest:
    """Which state of a record is newest · runtime/currency.feature C1, C2"""

    class TestGivenDocumentsImportedInAnyOrder:
        """given documents that give a record's states, imported in any order"""

        @pytest.mark.parametrize("expected, order", ORDERS)
        def test_reads_what_the_newest_says_imported_one_by_one(self, expected, order):
            """reads what the newest document says, each imported on its own"""
            assert imported_one_by_one(*order).reads() == expected

        @pytest.mark.parametrize("expected, order", [
            each for each in ORDERS if all(document.server is None for document in each.values[1])])
        def test_reads_what_the_newest_says_imported_as_one(self, expected, order):
            """reads what the newest document says, all in one import"""
            pod = Pod()
            pod.import_(*order)
            assert pod.reads() == expected

        @pytest.mark.parametrize("expected, order", [each for each in ORDERS if each.id.endswith("order 1")])
        def test_reads_the_same_on_rdflib(self, expected, order):
            """reads what the newest document says on rdflib too"""
            assert imported_one_by_one(*order).reads("rdflib") == expected

    class TestGivenPullsWhoseDocumentsGiveNoDate:
        """given live pulls of one server whose documents give no date"""

        def test_reads_the_later_pull_whatever_its_clock_says(self):
            """reads what the later pull says, on a clock that ran behind"""
            assert imported_one_by_one(pull("active", "2026-06-10"), pull("resolved", "2026-06-01")).reads() == "resolved"

        def test_reads_a_state_pulled_again_after_another(self):
            """reads a state pulled again after another, on a clock that ran behind"""
            assert imported_one_by_one(pull("active", "2026-06-10"), pull("stopped", "2026-06-11"),
                                       pull("active", "2026-06-01")).reads() == "active"

        def test_reads_a_state_pulled_again_as_the_same_bytes(self):
            """reads a state pulled again after another, answered with the bytes of the first pull"""
            pod = imported_one_by_one(pull("active", "2026-01-10", kept_as="a"), pull("stopped", "2026-02-10", kept_as="b"),
                                      pull("active", "2026-03-10", kept_as="a"))
            assert pod.reads() == "active"
            pod.import_(file("stopped", "2026-02-20"))
            assert pod.reads() == "active"

        def test_reads_an_undated_files_state_pulled_as_the_same_bytes(self):
            """reads the state of a file with no date once a pull answers with the file's bytes"""
            pod = imported_one_by_one(file("active", kept_as="a"), file("stopped", "2026-02-10"))
            assert pod.reads() == "stopped"
            pod.import_(pull("active", "2026-03-10", kept_as="a"))
            assert pod.reads() == pod.reads("rdflib") == "active"

    class TestGivenFilesThatGiveNoDate:
        """given files that give no date"""

        def test_does_not_order_two_as_pulls(self):
            """ranks two by the days they were received, never by which was imported later"""
            assert imported_one_by_one(file("active", received="2026-05-10"),
                                       file("stopped", received="2024-05-10")).reads() == "active"

        def test_reads_one_beside_an_erroneous_dated_state(self):
            """reads one where the only dated state is one a person marked erroneous"""
            pod = imported_one_by_one(file("stopped", "2026-01-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("active"))
            assert pod.reads() == "active"

    class TestGivenStatesThatRepeat:
        """given a state a document repeats"""

        def test_adds_no_revision(self):
            """adds no revision for a repeated state"""
            pod = imported_one_by_one(*(file("active", f"2026-{month}-10", changed=changed)
                                        for month in ("01", "02", "03") for changed in (None, f"2026-{month}-09")))
            assert len(pod.revisions) == 1

        @pytest.mark.parametrize("again", [
            pytest.param(file("active", "2026-05-10"), id="a document"), pytest.param(pull("active", "2026-05-10"), id="a pull")])
        def test_keeps_a_state_marked_erroneous_out(self, again):
            """keeps a state a person marked erroneous out when a later document repeats it"""
            pod = imported_one_by_one(file("active", "2026-01-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("stopped", "2025-12-10"))
            pod.import_(again)
            assert pod.reads() == "stopped"

        def test_keeps_a_state_placed_before_another_out(self):
            """keeps a state a person placed before another out when a later document repeats it"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            active, stopped = pod.revisions
            pod.judged(CASCADE.Before, active, stopped, earlier=active)
            pod.import_(file("active", "2026-05-10"))
            assert pod.reads() == "stopped"

    class TestGivenAClockDiscounted:
        """given a person's ClockDiscounted over an import"""

        @pytest.mark.parametrize("first, second", [("active", "stopped"), ("stopped", "active")])
        @pytest.mark.parametrize("times", [
            pytest.param(lambda day: {"made": day}, id="document's date"),
            pytest.param(lambda day: {"changed": day}, id="change time")])
        def test_leaves_a_date_the_source_gave(self, first, second, times):
            """leaves a date the source gave as it is"""
            pod = Pod()
            act = pod.import_(file(first, **times("2026-01-10")))
            pod.import_(file(second, **times("2026-02-10")))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == second

        def test_discounts_a_pull_that_repeated_a_state(self):
            """takes the time of a pull that repeated a state for none, and ranks the state by its other times"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2026-02-10"))
            act = pod.import_(pull("active", "2026-03-10"))
            assert pod.reads() == "active"
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == "stopped"
