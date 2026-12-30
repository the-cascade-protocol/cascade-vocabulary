"""Which state of a record is current when documents give several, in every order they can be imported in. A small writer
puts in a pod what runtime/arrivals.feature A1 to A7 and A11 say an import writes, and the derivations read it back."""

import copy
import random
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
    makes it a live pull from there; `kept_as` names its bytes, so two documents that share one are one file; `of` names the
    record, where a pod holds several."""
    says: str
    made: str | None = None
    changed: str | None = None
    pulled: str | None = None
    answered: str | None = None
    gathered: str | None = None
    received: str | None = None
    server: str | None = None
    kept_as: str | None = None
    of: str = "record"


def file(says, made=None, **times):
    return Document(says, made=made, **times)


def pull(says, pulled, server="https://a.example/fhir", **times):
    return Document(says, pulled=pulled, server=server, **times)


def time(text):
    return Literal(text if "T" in text else f"{text}T09:00:00Z", datatype=XSD.dateTime, normalize=False)


def as_written(text):
    kind = XSD.dateTime if "T" in text else {4: XSD.gYear, 7: XSD.gYearMonth, 10: XSD.date}[len(text[:10])]
    return Literal(text, datatype=kind, normalize=False)


def ranked(text):
    """C1: a creation time as the instant it is ranked at."""
    if "T" in text:
        return time(text if text.endswith("Z") or text[-6] in "+-" else text + "Z")
    day, zone = text[:10], text[10:] or "-12:00"
    return time(day + {4: "-01-01", 7: "-01", 10: ""}[len(day)] + "T00:00:00" + zone)


def state_named(version):
    return str(version).rsplit(":", 1)[1].replace("-", " ")


class Pod:
    def __init__(self):
        self.triples, self.acts, self.held, self.kept, self.last = set(), 0, {}, {}, None
        self.now = datetime(2026, 6, 1, 9, tzinfo=timezone.utc)
        self.turn_to("record")

    def turn_to(self, name):
        """What comes next is of this record."""
        self.record = URIRef(f"urn:x:{name}")
        self.revisions, self.sighted_when_changed = self.held.setdefault(self.record, ({}, set()))

    def add(self, *triples):
        self.triples |= set(triples)

    def derived(self, engine, pipeline):
        store = ENGINES[engine]()
        store.add(self.triples)
        for relative in pipeline:
            store.add(store.construct(query(relative)))
        return store

    def states(self, engine="oxigraph"):
        """Each record's current state, as the derivations up to the ladder's pick give it."""
        current = [(s, state_named(o)) for s, p, o in self.derived(engine, TO_THE_PICK).triples() if p == CURRENT_VERSION]
        assert len(dict(current)) == len(current)
        return dict(current)

    def reads(self, engine="oxigraph"):
        """The record's current state."""
        return self.states(engine).get(self.record)

    def review(self, engine="oxigraph"):
        """The picks the review lists (C5): each one's kind, and the state of each revision it names."""
        said = {revision: says for revisions, _ in self.held.values() for revision, (says, _) in revisions.items()}
        rows = self.derived(engine, EVERYDAY).select(query("reads/review.rq"))
        return sorted((str(row["kind"]), said[row["named"]]) for row in rows if str(row["kind"]) in ("observed-later", "no-basis"))

    def import_(self, *documents):
        self.acts += 1
        self.now += timedelta(days=1)
        started = Literal(f"{self.now:%Y-%m-%dT%H:%M:%SZ}", datatype=XSD.dateTime)
        act, before = URIRef(f"urn:x:import-{self.acts}"), self.states()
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
        self.turn_to(each.of)
        self.arrives(act, started, each, document, name, before.get(self.record))
        return True

    def arrives(self, act, started, each, document, name, before):
        version, changed = URIRef(f"urn:x:version:{each.says.replace(' ', '-')}"), each.changed and time(each.changed)
        self.add((self.record, RDF.type, CASCADE.ProblemOrDiagnosis), (version, PROV.specializationOf, self.record),
                 (version, CASCADE.conditionName, Literal(each.says)))
        held = {revision: stamp for revision, (says, stamp) in self.revisions.items() if says == each.says}
        same = [revision for revision, stamp in held.items() if stamp == changed]
        ranks_as_one_held = changed and not each.made and (each.says, changed) in self.sighted_when_changed
        if changed and not each.made:
            self.sighted_when_changed.add((each.says, changed))
        if ranks_as_one_held:
            return
        if same:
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
            self.add((revision, RDF.type, CASCADE.Revision), (revision, CASCADE.revisionOf, self.record),
                     (revision, CASCADE.version, version), (revision, PROV.generatedAtTime, started),
                     (revision, PROV.wasGeneratedBy, act), (revision, PROV.wasDerivedFrom, document),
                     (revision, CASCADE.observedAsOf, observed), (revision, CASCADE.observedAsOfBasis, basis),
                     *([(revision, CHANGED, changed)] if changed else []))
            self.revisions[revision] = (each.says, changed)

    def enters(self, says, day):
        """A person's entry of a state (A12)."""
        session, revision, version = (URIRef(f"urn:x:session-{day}"), URIRef(f"urn:x:entered-{day}"), URIRef(f"urn:x:version:{says.replace(' ', '-')}"))
        self.add((session, RDF.type, CASCADE.HandEntrySession), (session, PROV.startedAtTime, time(day)),
                 (self.record, RDF.type, CASCADE.ProblemOrDiagnosis), (version, PROV.specializationOf, self.record),
                 (version, CASCADE.conditionName, Literal(says)),
                 (revision, RDF.type, CASCADE.Revision), (revision, CASCADE.revisionOf, self.record),
                 (revision, CASCADE.version, version), (revision, PROV.generatedAtTime, time(day)),
                 (revision, PROV.wasGeneratedBy, session), (revision, CASCADE.observedAsOf, time(day)),
                 (revision, CASCADE.observedAsOfBasis, CASCADE.ObservedFromEntrySessionStarted))
        self.revisions[revision] = (says, None)
        return session

    def judged(self, verdict, *members, earlier=None, at=None):
        """A person's judgment, made at a time given, else an hour after the last import started."""
        judgment = URIRef(f"urn:x:judgment-{len(self.triples)}")
        self.add((PERSON, RDF.type, PROV.Person), (judgment, RDF.type, CASCADE.Judgment),
                 (judgment, CASCADE.verdict, verdict), (judgment, PROV.wasAttributedTo, PERSON),
                 (judgment, PROV.generatedAtTime, time(at or f"{self.now + timedelta(hours=1):%Y-%m-%dT%H:%M:%SZ}")),
                 *((judgment, PROV.hadMember, member) for member in members),
                 *([(judgment, CASCADE.earlierMember, earlier)] if earlier else []))
        return judgment

    def placed_before(self, earlier, later, at=None):
        """A person's Before for each two revisions of the record, one of each state."""
        for first in self.saying(earlier):
            for second in self.saying(later):
                self.judged(CASCADE.Before, first, second, earlier=first, at=at)

    def saying(self, state):
        return [revision for revision, (says, _) in self.revisions.items() if says == state]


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
        file("stopped", "2026-01-02T10:00:00"), file("active", "2026-01-02T10:00:01Z"), file("active", "2025")]),
    "a document's time with no zone, an hour after one with a zone": ("active", [
        file("active", "2026-01-02T10:00:00"), file("stopped", "2026-01-02T09:00:00Z"), file("active", "2025")]),
    "a document of a day and one made at a time the day before": ("active", [
        file("active", "2026-03-10"), file("stopped", "2026-03-09T11:00:00-05:00")]),
    "a document made before the change time it carries, and one with that change time and no date": ("active", [
        file("active", "2026-01-10T03:00:00Z", changed="2026-01-10T12:00:00Z"), file("active", changed="2026-01-10T12:00:00Z"),
        file("stopped", "2026-01-10T06:00:00Z")]),
    "two states dated the same day": ("active", [file("active", "2026-01-10"), file("stopped", "2026-01-10")]),
    "two states dated the same day, each after an older document": ("active", [
        file("active", "2026-01-10"), file("stopped", "2026-01-10"), file("active", "2025-01-10"), file("stopped", "2025-02-10")]),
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

        def test_does_not_order_two_that_name_a_server_as_pulls(self):
            """ranks two that say when they were retrieved, and from where, by that time: no live pull brought them"""
            pod = imported_one_by_one(file("active", pulled="2026-05-10"), file("stopped", pulled="2024-05-10"))
            pod.add(*((document, CASCADE.serverBaseUrl, Literal("https://a.example/fhir")) for document in pod.kept.values()))
            assert pod.reads() == "active"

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

        def test_writes_nothing_for_a_pull_that_changes_nothing_after_a_stamp_moved(self):
            """writes nothing for each unchanged pull, also where the change time once moved and the state did not"""
            pod = imported_one_by_one(pull("active", "2026-01-11", changed="2026-01-10"), pull("active", "2026-05-02", changed="2026-05-01"))
            repeats = lambda: sum(p == CASCADE.repeatsState for _, p, _ in pod.triples)
            assert repeats() == 1
            for day in range(10, 20):
                pod.import_(pull("active", f"2026-05-{day}", changed="2026-05-01"))
            assert repeats() == 1 == len(pod.revisions)

        @pytest.mark.parametrize("again", [
            pytest.param(file("active", "2026-05-10"), id="a document"), pytest.param(pull("active", "2026-05-10"), id="a pull"),
            pytest.param(pull("active", "2026-05-10", changed="2026-05-09"), id="a pull with a new change time")])
        def test_keeps_a_state_marked_erroneous_out(self, again):
            """keeps a state a person marked erroneous out when a later document repeats it"""
            pod = imported_one_by_one(file("active", "2026-01-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("stopped", "2025-12-10"))
            pod.import_(again)
            assert pod.reads() == "stopped"

        def test_counts_every_document_of_a_state_marked_erroneous_once_the_person_enters_it(self):
            """reads a state a person marked erroneous once they enter it, and by a newer document that gives it again"""
            pod = imported_one_by_one(file("active", "2026-01-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("stopped", "2026-02-10"))
            pod.enters("active", "2026-07-10")
            assert pod.reads() == pod.reads("rdflib") == "active"
            pod.import_(file("stopped", "2026-08-10"))
            assert pod.reads() == "stopped"
            pod.import_(file("active", "2026-09-10"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_counts_the_judged_change_time_given_again_once_the_person_enters_the_state(self):
            """reads a state marked erroneous, then entered, by a newer document that repeats the judged change time"""
            pod = imported_one_by_one(file("active", "2026-01-10", changed="2026-01-09"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.enters("active", "2026-07-10")
            pod.import_(file("stopped", "2026-08-10"))
            pod.import_(file("active", "2026-09-10", changed="2026-01-09"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        @pytest.mark.parametrize("verdict", [CASCADE.Erroneous, CASCADE.Before])
        @pytest.mark.parametrize("order", [*permutations([
            file("resolved", "2026-02-10", changed="2026-02-09"), file("resolved", "2026-02-20")])], ids=["stamped first", "stamped last"])
        def test_reads_one_state_whichever_document_the_judgment_named(self, verdict, order):
            """reads the state the person entered after judging it, whichever of its documents came first"""
            pod = imported_one_by_one(file("active", "2026-01-10"), *order)
            if verdict == CASCADE.Before:
                pod.placed_before("resolved", "active")
            else:
                pod.judged(verdict, *pod.saying("resolved"))
            pod.enters("resolved", "2026-10-10")
            pod.import_(file("active", "2026-11-10", changed="2026-01-31"))
            assert pod.reads() == pod.reads("rdflib") == "resolved"

        def test_takes_a_state_out_again_that_is_marked_erroneous_after_the_person_entered_it(self):
            """keeps a document's state out once a person marks it erroneous after entering it"""
            pod = imported_one_by_one(file("active", "2026-01-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.enters("active", "2026-07-10")
            pod.judged(CASCADE.Erroneous, *pod.revisions, at="2026-08-10")
            pod.import_(file("stopped", "2025-02-10"))
            pod.import_(file("active", "2026-09-10"))
            assert pod.reads() == "stopped"

        def test_reads_a_state_placed_before_another_that_is_given_with_a_new_change_time(self):
            """reads a state a person placed before another once its source gives it with a new change time"""
            pod = imported_one_by_one(pull("active", "2026-01-11", changed="2026-01-10"), pull("stopped", "2026-02-11", changed="2026-02-10"))
            active, stopped = pod.revisions
            pod.judged(CASCADE.Before, active, stopped, earlier=active)
            pod.import_(pull("active", "2026-05-11", changed="2026-05-10"))
            assert pod.reads() == "active"

        def test_reads_a_state_placed_before_one_marked_erroneous_that_is_given_again(self):
            """reads a state a person placed before another, where the other is one they marked erroneous, given again"""
            pod = imported_one_by_one(file("stopped", "2026-01-10", changed="2026-01-09"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("active", "2026-02-10"))
            pod.import_(file("stopped", "2026-03-10", changed="2026-03-09"))
            _, active, again = pod.revisions
            pod.judged(CASCADE.Before, active, again, earlier=active)
            assert pod.reads() == "active"

        def test_keeps_a_state_placed_before_another_out(self):
            """keeps a state a person placed before another out when a later document repeats it"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            active, stopped = pod.revisions
            pod.judged(CASCADE.Before, active, stopped, earlier=active)
            pod.import_(file("active", "2026-05-10"))
            assert pod.reads() == "stopped"

    class TestGivenAStateAPersonPlacedBeforeAnother:
        """given a state a person placed before another, that a later document gives"""

        STAMPED = (file("active", "2026-01-11", changed="2026-01-10"), file("stopped", "2026-02-11", changed="2026-02-10"))
        UNSTAMPED = (file("active", "2026-01-11"), file("stopped", "2025-12-10"))

        @staticmethod
        def placed(documents, at=None):
            pod = imported_one_by_one(*documents)
            pod.placed_before("active", "stopped", at)
            assert pod.reads() == "stopped"
            return pod

        def test_keeps_a_repeat_out_when_an_old_document_gives_the_state(self):
            """keeps a document that repeats the state out, also once an old document writes another revision of it"""
            for order in permutations([file("active", "2026-06-01"), file("active", "2026-01-06", changed="2026-01-05")]):
                pod = self.placed(self.STAMPED)
                for each in order:
                    pod.import_(each)
                    assert pod.reads() == "stopped"
                assert pod.reads("rdflib") == "stopped"

        @pytest.mark.parametrize("documents, old", [
            pytest.param(UNSTAMPED, file("active", "2025-12-31", changed="2025-12-30"), id="none gives a change time"),
            pytest.param((STAMPED[0], file("stopped", "2026-01-05")), file("active", "2026-01-08", changed="2026-01-05"),
                         id="the state gives one and the other does not")])
        def test_keeps_an_old_document_with_an_old_change_time_out(self, documents, old):
            """keeps out an old document whose change time is no later than the state had when it was placed"""
            pod = self.placed(documents)
            pod.import_(old)
            assert pod.reads() == pod.reads("rdflib") == "stopped"

        @pytest.mark.parametrize("documents", [STAMPED, UNSTAMPED], ids=["stamped", "unstamped"])
        def test_counts_a_restart_and_what_repeats_it(self, documents):
            """counts the state given with a later change time, and a document with no change time that repeats it then"""
            pod = self.placed(documents)
            pod.import_(file("active", "2026-05-11", changed="2026-05-10"))
            assert pod.reads() == "active"
            pod.import_(file("stopped", "2026-06-15"))
            assert pod.reads() == "stopped"
            pod.import_(file("active", "2026-07-11"))
            assert pod.reads() == pod.reads("rdflib") == "active"
            pod.import_(file("active", "2026-08-02", changed="2026-08-01"))
            pod.import_(file("stopped", "2026-07-21", changed="2026-07-20"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_counts_a_later_change_time_that_wrote_no_revision(self):
            """counts a later change time given while an entry the person made before is current, so no revision holds it"""
            pod = imported_one_by_one(*self.STAMPED)
            active, stopped = pod.revisions
            pod.enters("active", "2026-03-01")
            pod.judged(CASCADE.Before, active, stopped, earlier=active)
            pod.import_(file("active", "2026-05-11", changed="2026-05-10"))
            assert len(pod.saying("active")) == 2
            pod.import_(file("stopped", "2026-05-05"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_leaves_a_state_the_person_places_both_ways_in_two_revisions(self):
            """leaves the revision a person placed last, where the state is placed both before and after another"""
            pod = self.placed(self.STAMPED)
            pod.import_(file("active", "2026-01-08", changed="2026-01-07"))
            again, stopped = pod.saying("active")[-1], pod.saying("stopped")[0]
            pod.judged(CASCADE.Before, stopped, again, earlier=stopped)
            assert pod.reads() == pod.reads("rdflib") == "active"

    class TestGivenTheReview:
        """given what the review lists of a record's pick · runtime/currency.feature C5"""

        BOTH = [("no-basis", "active"), ("no-basis", "stopped")]

        @pytest.mark.parametrize("one, other, listed", [
            pytest.param("2026-03-10", "2026-03-10T09:00:00-05:00", True, id="a day and a time that day"),
            pytest.param("2026-03-10", "2026-03-10T06:00:00-05:00", True, id="a day and an earlier time that day"),
            pytest.param("2026-03-10T09:00:00", "2026-03-10T09:00:00-05:00", True, id="a time with no zone and one with a zone"),
            pytest.param("2026-03-10-05:00", "2026-03-10T09:00:00-05:00", True, id="a day in a zone and a time that day"),
            pytest.param("2026-03-10T08:00:00-05:00", "2026-03-10T09:00:00-05:00", False, id="two times with a zone that day"),
            pytest.param("2026-03-10", "2026-03-11T09:00:00-05:00", False, id="a day and a time the next day"),
            pytest.param("2026-03-10T09:00:00", "2026-03-11T09:00:00", False, id="two times with no zone on two days")])
        def test_lists_a_pick_on_one_day_the_dates_do_not_settle(self, one, other, listed):
            """lists a pick between two dates of one day, where one has no time of day or no zone"""
            pod = imported_one_by_one(file("active", one), file("stopped", other))
            assert pod.review() == pod.review("rdflib") == (self.BOTH if listed else [])

        def test_lists_a_day_beside_a_change_time_that_day(self):
            """lists a pick between a document's day and a change time on it"""
            assert imported_one_by_one(file("active", "2026-03-10"),
                                       pull("stopped", "2026-05-01", changed="2026-03-10T15:00:00Z")).review() == self.BOTH

        def test_lists_a_discounted_pull_that_gave_way(self):
            """lists a pull a ClockDiscounted discounts that gave way to a date the source gave"""
            pod = imported_one_by_one(file("active", "2019-02-10"))
            pod.judged(CASCADE.ClockDiscounted, pod.import_(pull("stopped", "2026-06-01")))
            assert pod.reads() == "active"
            assert pod.review() == pod.review("rdflib") == self.BOTH

        def test_does_not_list_a_discounted_pull_that_settles_nothing(self):
            """does not list one that says what is current, one a later pull follows, or a file with no date"""
            same = imported_one_by_one(file("stopped", "2020-02-10"), file("active", "2019-02-10"))
            same.judged(CASCADE.ClockDiscounted, same.import_(pull("stopped", "2026-06-01")))
            followed = imported_one_by_one(file("active", "2019-02-10"))
            followed.judged(CASCADE.ClockDiscounted, followed.import_(pull("stopped", "2026-06-01")))
            followed.import_(pull("active", "2026-06-02"))
            undated = imported_one_by_one(file("active", "2019-02-10"))
            undated.judged(CASCADE.ClockDiscounted, undated.import_(file("stopped")))
            assert [each.review() for each in (same, followed, undated)] == [[], [], []]

        def test_lists_an_erroneous_state_given_with_a_change_time_after_the_judgment(self):
            """lists a state marked erroneous that a document gives as changed since, until the person says again"""
            pod = imported_one_by_one(file("active", "2026-01-10", changed="2026-01-09"), file("stopped", "2026-02-10", changed="2026-02-09"))
            pod.judged(CASCADE.Erroneous, *pod.saying("stopped"))
            pod.import_(file("stopped", "2026-05-10", changed="2026-05-09"), file("stopped", "2026-12-10"))
            assert pod.review() == []
            pod.import_(file("stopped", "2026-12-10", changed="2026-12-09"))
            assert pod.reads() == "active"
            assert pod.review() == pod.review("rdflib") == self.BOTH
            asked_again = copy.deepcopy(pod)
            asked_again.judged(CASCADE.Erroneous, *asked_again.saying("stopped")[:1], at="2026-12-20")
            assert asked_again.review() == []
            pod.enters("stopped", "2026-12-20")
            assert pod.reads() == "stopped" and pod.review() == []

        def test_lists_an_erroneous_state_alone_where_the_record_has_no_other(self):
            """lists the judged state alone where the record has no current one"""
            pod = imported_one_by_one(file("stopped", "2026-02-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("stopped", "2026-12-10", changed="2026-12-09"))
            assert pod.reads() is None
            assert pod.review() == pod.review("rdflib") == [("no-basis", "stopped")]

        def test_lists_a_state_placed_before_another_that_a_later_document_gives(self):
            """lists a state placed before another that a document made since gives again, until the person places it again"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            pod.placed_before("active", "stopped", at="2026-03-10")
            pod.import_(file("active", "2026-02-10"))
            assert pod.review() == []
            pod.import_(file("active", "2026-06-10"))
            assert pod.reads() == "stopped"
            assert pod.review() == pod.review("rdflib") == self.BOTH
            pod.placed_before("active", "stopped", at="2026-07-10")
            assert pod.reads() == "stopped" and pod.review() == []

        def test_does_not_list_a_state_placed_before_another_that_was_restarted(self):
            """does not list a state placed before another once a later change time brought it back"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            pod.placed_before("active", "stopped", at="2026-03-10")
            pod.import_(file("active", "2026-06-10", changed="2026-06-09"))
            pod.import_(file("stopped", "2026-08-10", changed="2026-08-09"))
            assert pod.reads() == "stopped" and pod.review() == []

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

        def test_reads_a_dated_document_over_a_discounted_pull(self):
            """reads a document's state over a discounted pull's, though the pull's state has the lesser name"""
            pod = Pod()
            act = pod.import_(pull("active", "2026-03-10"))
            pod.import_(file("stopped", "2020-02-10"))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == "stopped"

        def test_stands_a_persons_entry_beside_a_dated_document(self):
            """stands what a person entered on a discounted clock beside a dated document's state, by the least name"""
            pod = imported_one_by_one(file("stopped", "2019-02-10"))
            pod.judged(CASCADE.ClockDiscounted, pod.enters("active", "2026-03-10"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_stands_a_discounted_pull_beside_another_servers(self):
            """stands a discounted pull's state beside another server's pull and beside a file with no date, by the least name"""
            for other in (pull("stopped", "2026-03-20", server="https://b.example/fhir"), file("stopped")):
                pod = Pod()
                act = pod.import_(pull("active", "2026-03-10"))
                pod.import_(other)
                assert pod.reads() == ("stopped" if other.server else "active")
                pod.judged(CASCADE.ClockDiscounted, act)
                assert pod.reads() == "active"

        def test_stands_an_undated_file_beside_a_discounted_pull(self):
            """keeps a file with no date where the only other time is a discounted pull's: the least version IRI picks"""
            pod = Pod()
            act = pod.import_(pull("stopped", "2026-03-10"))
            pod.import_(file("active"))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == "active"

        def test_leaves_the_time_a_file_says_it_was_retrieved(self):
            """leaves the time a file says its record was retrieved, as an Apple Health export does"""
            pod = Pod()
            act = pod.import_(file("active", pulled="2026-01-10"))
            pod.import_(file("stopped", pulled="2026-02-10"))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == "stopped"

    class TestGivenTwoWritersThatPulledApart:
        """given two writers whose undated pulls of one server neither received from the other"""

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_reads_each_writers_later_pull_beside_the_others(self, engine):
            """ranks each writer's latest pull by its clock, and neither writer's earlier ones, whatever their clocks say"""
            pod = imported_one_by_one(pull("first", "2026-03-01"), pull("second", "2026-03-02"), pull("third", "2026-03-03"))
            furthest, pod.last = pod.last, None
            pod.import_(pull("aside", "2026-03-20"))
            pod.import_(pull("aside again", "2026-03-04"))
            assert pod.reads(engine) == "aside again"
            pod.last = furthest
            pod.import_(pull("fourth", "2026-03-05"))
            assert pod.reads(engine) == "fourth"

    class TestGivenManyPullsThatChangeNothing:
        """given many live pulls of one server that give no date and change nothing"""

        def test_orders_the_pulls_once_for_every_record(self):
            """orders the pulls once for every record, and marks each sighting once"""
            pulls, records = 20, 30
            pod = imported_one_by_one(*(pull("active", f"2026-03-{day + 1:02}") for day in range(pulls)))
            (first, (says, _)), = pod.revisions.items()
            triples = set(pod.triples)
            for number in range(1, records):
                names = {node: URIRef(f"{node}:{number}") for node in (RECORD, first, URIRef(f"urn:x:version:{says}"))}
                triples |= {tuple(names.get(term, term) for term in triple) for triple in pod.triples}
            store = ENGINES["oxigraph"]()
            store.add(triples)
            written = {}
            for relative in TO_THE_PICK:
                written[relative] = list(store.construct(query(relative)))
                store.add(written[relative])
            sightings = sum(p == CASCADE.sightingOf for _, p, _ in store.triples())
            ordered = [name for name in TO_THE_PICK if "pulls" in name]
            assert sightings == pulls * records
            assert ordered and sum(len(written[name]) for name in ordered) <= pulls * pulls + sightings


class TestWhichMemberAnEntryTakesItsStatusFrom:
    """Which member an entry takes its status from · runtime/currency.feature C6"""

    class TestGivenTwoMembersSightings:
        """given two members, the first of the least IRI, and the sightings their own ladders weighed"""

        @pytest.mark.parametrize("sightings, expected", [
            pytest.param([("a", "2026-03-10", "Retrieved", "discounted"), ("b", "2026-01-10", "DocumentCreated", None)], "b",
                         id="a discounted pull gives way to a dated document"),
            pytest.param([("a", "2026-01-10", "EntrySessionStarted", "discounted"), ("b", "2026-03-10", "DocumentCreated", None)],
                         "a", id="a person's discounted entry stands beside a dated document"),
            pytest.param([("a", "2026-06-10", "Retrieved", "superseded"), ("a", "2026-06-01", "Retrieved", None),
                          ("b", "2026-06-05", "Retrieved", None)], "b", id="a superseded pull does not count")])
        def test_takes_it_from_the_member_the_ladder_picks(self, sightings, expected):
            """ranks the members' sightings by the steps that rank one record's"""
            entry, store = URIRef("urn:x:entry"), ENGINES["oxigraph"]()
            for number, (name, observed, basis, mark) in enumerate(sightings):
                member, revision, sighting = (URIRef(f"urn:x:{each}") for each in (name, f"{name}-revision", f"sighting-{number}"))
                version = URIRef(f"urn:x:{name}-version")
                store.add({(entry, CASCADE.statusMemberCandidate, member), (member, CASCADE.currentRevision, revision),
                           (member, CURRENT_VERSION, version), (revision, CASCADE.version, version),
                           (revision, CASCADE.revisionOf, member), (member, CASCADE.candidateSighting, sighting),
                           (sighting, CASCADE.sightingOf, revision), (sighting, CASCADE.observedAsOf, time(observed)),
                           (sighting, CASCADE.observedAsOfBasis, CASCADE[f"ObservedFrom{basis}"]),
                           *([(sighting, CASCADE.observationTimeDiscountedBy, URIRef("urn:x:discount"))] if mark == "discounted" else []),
                           *([(sighting, CASCADE.supersededByLaterPull, Literal(True))] if mark == "superseded" else [])})
            for relative in ("derivations/entry-sightings.rq", "derivations/entry-picks.rq"):
                store.add(store.construct(query(relative)))
            assert [str(o) for s, p, o in store.triples() if p == CASCADE.statusFrom] == [f"urn:x:{expected}"]


SUBJECT, SAME = URIRef("urn:x:subject"), URIRef("urn:x:same")
ENTRY_PICKS = {CASCADE.leadMember: "lead", CASCADE.statusFrom: "status", CASCADE.onsetDateFrom: "onset"}


def entry(pod, engine="oxigraph"):
    """The state each of the entry's picks reads, where a person's Same joins the pod's records. A state is named by its
    record, its status and its wording: "b active", "b active again". The other wording states no onset date."""
    joined = copy.copy(pod)
    joined.triples = set(pod.triples)
    for record, (revisions, _) in pod.held.items():
        if revisions:
            joined.add((SAME, PROV.hadMember, record))
        for says, _ in revisions.values():
            version, (_, status, *again) = URIRef(f"urn:x:version:{says.replace(' ', '-')}"), says.split()
            joined.add((version, CASCADE.patient, SUBJECT), (version, CASCADE.clinicalStatus, Literal(status)))
            if not again:
                joined.add((version, CASCADE.onsetDate, Literal("2020-01-01", datatype=XSD.date)))
    making, association = BNode(), BNode()
    joined.add((SUBJECT, RDF.type, CASCADE.Subject), (PERSON, RDF.type, PROV.Person), (SAME, RDF.type, CASCADE.Judgment),
               (SAME, CASCADE.verdict, CASCADE.Same), (SAME, PROV.wasAttributedTo, PERSON), (SAME, PROV.generatedAtTime, time("2026-06-01")),
               (SAME, PROV.wasGeneratedBy, making), (making, PROV.qualifiedAssociation, association),
               (association, PROV.agent, PERSON), (association, PROV.hadRole, CASCADE.PatientRole))
    triples = list(joined.derived(engine, EVERYDAY).triples())
    current = {s: state_named(o) for s, p, o in triples if p == CURRENT_VERSION}
    return {ENTRY_PICKS[p]: current[o] for _, p, o in triples if p in ENTRY_PICKS}


def of(says, made=None, **times):
    """A document of the record its state names."""
    return Document(says, made=made, of=says.split()[0], **times)


class TestWhichMemberAnEntryShows:
    """Which member an entry takes its lead, its status and its onset date from · runtime/currency.feature C6"""

    class TestGivenADocumentThatOnlyConfirmsAState:
        """given two joined records, and a document that confirms the newer state and gives no change time"""

        STALE = [of("a resolved", "2026-02-11", changed="2026-02-10"), of("b active", "2026-04-01", changed="2026-01-10")]
        SETTLED = [of("a resolved", "2026-01-05"), of("a active", "2026-02-01"), of("a resolved", "2026-05-02", changed="2026-05-01"),
                   of("b active", "2026-07-01", changed="2026-03-01"), of("a resolved", "2026-06-01")]
        ORDERS = [pytest.param(order, id=f"{name}, order {number}") for name, documents, every in (
            ("in the same words", [*STALE, of("a resolved", "2026-03-10")], 1),
            ("in other words", [*STALE, of("a resolved again", "2026-03-10")], 1),
            ("after the state went and came back", SETTLED, 5))
            for number, order in enumerate(list(permutations(documents))[::every], 1)]

        STALE_AT_THE_END = [of("a resolved", "2026-07-01"), of("a active", "2026-07-15"), of("a resolved", "2026-08-01", changed="2026-05-01"),
                            of("b active", "2026-06-10", changed="2026-06-01")]

        def test_ranks_a_member_by_every_revision_of_its_current_state(self):
            """ranks a member by a sighting of an earlier revision where the current one's change time is an old one"""
            for order in permutations(self.STALE_AT_THE_END):
                assert entry(imported_one_by_one(*order))["lead"] == "a resolved"

        def test_ranks_a_member_by_the_time_that_stands(self):
            """ranks a member given by a discounted pull and by the person at the time the person gave"""
            pod = imported_one_by_one(of("b active", gathered="2026-04-01"))
            pull_of_a = pod.import_(pull("a resolved", "2026-05-01", of="a"))
            pod.enters("a resolved", "2026-03-01")
            pod.judged(CASCADE.ClockDiscounted, pull_of_a)
            assert entry(pod)["status"] == entry(pod, "rdflib")["status"] == "b active"

        @pytest.mark.parametrize("order", ORDERS)
        def test_stays_with_the_member_it_confirms(self, order):
            """shows the member the document confirms, in every order of import"""
            shown = entry(imported_one_by_one(*order))
            assert shown["lead"].startswith("a resolved") and shown["status"] == shown["lead"]

    class TestGivenAPersonsBeforeBetweenTwoMembers:
        """given two joined records, and a person's Before that places the newer one's current revision first"""

        def test_takes_all_three_from_the_member_placed_last(self):
            """takes the lead, the status and the onset date from the member placed last"""
            pod = imported_one_by_one(of("a resolved", "2026-05-11"), of("b active", "2026-02-01"))
            assert set(entry(pod).values()) == {"a resolved"}
            (newer,), (older,) = (pod.held[URIRef(f"urn:x:{name}")][0] for name in "ab")
            pod.judged(CASCADE.Before, newer, older, earlier=newer)
            assert entry(pod) == entry(pod, "rdflib") == dict.fromkeys(("lead", "status", "onset"), "b active")

        def test_leaves_a_date_only_the_member_placed_first_states(self):
            """takes the onset date from the member placed first where the other states none"""
            pod = imported_one_by_one(of("a resolved", "2026-05-11"), of("b active again", "2026-02-01"))
            (newer,), (older,) = (pod.held[URIRef(f"urn:x:{name}")][0] for name in "ab")
            pod.judged(CASCADE.Before, newer, older, earlier=newer)
            assert entry(pod) == {"lead": "b active again", "status": "b active again", "onset": "a resolved"}

    class TestGivenRandomPods:
        """given random pods of two and three joined records, some with what a person said"""

        @pytest.mark.parametrize("seed", range(24))
        def test_shows_what_the_rule_says_in_every_order(self, seed):
            """shows what the rule, written out below, gives, whatever order the documents are imported in"""
            story = Story(random.Random(seed), records="ab" if seed % 2 else "abc")
            for early in permutations(story.early):
                for late in permutations(story.late):
                    assert entry(story.told(early, late)) == story.expected([*early, *late]), (story, early, late)


@dataclass(frozen=True)
class Seen:
    """One time a state was given: when, how good the time is (1 its source's date, 2 a pull's or the person's, 3 the day a
    file was brought in), the change time given with it, the place in the order of pulls, and whether its clock is wrong."""
    says: str
    when: datetime
    level: int
    changed: datetime | None = None
    pull: int | None = None
    wrong_clock: bool = False
    entered: bool = False


class Story:
    """Documents imported before and after a person says something of them, or says nothing."""

    ACTIONS = ("nothing", "erroneous", "erroneous, then entered", "before", "wrong clock", "entered")

    def __init__(self, rng, records):
        self.rng, self.records, self.action = rng, records, rng.choice(self.ACTIONS)
        self.early = [self.document(rng.choice(records)) for _ in range(3)]
        self.about = rng.choice(self.early)
        name, status = self.about.says.split()[:2]
        self.other = f"{name} {'resolved' if status == 'active' else 'active'}"
        if self.action == "before":
            self.about = of(self.about.says, self.day(3), changed=self.day(2))
            self.early = [self.about, of(self.other, self.day(1)), *[each for each in self.early if each.of != name][:1]]
        elif self.action == "wrong clock":
            wrong = pull(self.about.says, self.day(5), of=name)
            self.early[self.early.index(self.about)] = self.about = wrong
        elif self.action == "entered":
            self.early = [each for each in self.early if each.of != name]
        self.late = [self.document(rng.choice(records if self.action != "entered" else records.replace(name, "")), late=True)]
        if self.action in ("erroneous", "erroneous, then entered", "before"):
            self.late.append(self.document(name, late=True, says=self.about.says))

    def __repr__(self):
        return f"{self.action} of {self.about.says!r}, early {self.early}, late {self.late}"

    def day(self, month):
        return f"2026-{month:02}-{self.rng.randint(1, 28):02}"

    def document(self, name, late=False, says=None):
        """Late documents are of September on. A change time is of the month before the document's own date, or of January."""
        rng, month = self.rng, self.rng.randint(9, 12) if late else self.rng.randint(2, 5)
        says = says or f"{name} {rng.choice(('active', 'resolved'))}{rng.choice(('', '', ' again'))}"
        changed = {"changed": self.day(rng.choice((month - 1, 1)))} if rng.random() < .5 else {}
        kind = rng.choice(("made", "made", "made", "gathered", "received", "pulled"))
        if kind == "pulled":
            return pull(says, self.day(month), of=name, **changed)
        return Document(says, of=name, **{kind: self.day(month)}, **changed)

    def told(self, early, late):
        """The pod, each document imported on its own."""
        pod, acts = Pod(), {}
        for each in early:
            acts[each] = pod.import_(each)
        pod.turn_to(self.about.of)
        if self.action.startswith("erroneous"):
            pod.judged(CASCADE.Erroneous, *pod.saying(self.about.says))
        elif self.action == "before":
            pod.placed_before(self.about.says, self.other)
        elif self.action == "wrong clock":
            pod.judged(CASCADE.ClockDiscounted, acts[self.about])
        if self.action.endswith("entered"):
            pod.enters(self.about.says, "2026-08-10")
        for each in late:
            pod.import_(each)
        return pod

    def expected(self, order):
        """The rule. A person's judgment first; then the latest change time; then the best kind of date; then the newest."""
        seen = [self.seen(each, place) for place, each in enumerate(order)]
        if self.action.endswith("entered"):
            seen.append(Seen(self.about.says, time("2026-08-10").toPython(), 2, entered=True))
        if self.action == "erroneous":
            seen = [each for each in seen if each.says != self.about.says]
        elif self.action == "before":
            restarts = [each for each in seen if each.says == self.about.says and each.changed
                        and each.changed > time(self.about.changed).toPython()]
            seen = [each for each in seen if each.says != self.about.says or each in restarts
                    or restarts and not each.changed]
        left = {name: self.standing([each for each in seen if each.says.split()[0] == name]) for name in self.records}
        left = {name: each for name, each in left.items() if each}
        now = {name: self.newest(each) for name, each in left.items()}
        entered = {name for name, says in now.items() if any(each.entered and each.says == says for each in left[name])}

        def shown(members):
            pool = [each for name in members for each in left[name]]
            latest, best = self.best(pool)
            pool = [each for each in pool if each.says == now[each.says.split()[0]] and self.stays(each, latest, best)]
            return now[min(says.split()[0] for says in self.newest_of(pool))]
        dated = [name for name in now if not now[name].endswith("again")]
        return {**({"lead": shown(entered or now), "status": shown(now)} if now else {}), **({"onset": shown(dated)} if dated else {})}

    def seen(self, each, place):
        changed = time(each.changed).toPython() if each.changed else None
        when, level = ((ranked(each.made).toPython(), 1) if each.made else (changed, 1) if changed
                       else (time(each.gathered or each.pulled).toPython(), 2) if each.gathered or each.pulled
                       else (time(each.received).toPython(), 3))
        return Seen(each.says, when, level, changed, place if each.server and not (each.made or changed) else None,
                    self.action == "wrong clock" and each == self.about)

    @staticmethod
    def best(seen):
        return (max((each.changed for each in seen if each.changed), default=None),
                min((each.level for each in seen if not each.wrong_clock), default=4))

    @staticmethod
    def stays(each, latest, best):
        if each.changed not in (None, latest):
            return False
        return best > 1 if each.wrong_clock else each.level < 3 or best > 2

    def standing(self, seen):
        """What is left of one record's: the latest change time, the best kind of date, and of two pulls the later."""
        latest, best = self.best(seen)
        seen = [each for each in seen if self.stays(each, latest, best)]
        last = max((each.pull for each in seen if each.pull is not None), default=None)
        return [each for each in seen if each.pull in (None, last)]

    @staticmethod
    def newest_of(seen):
        """The states given at the greatest time, and each given only by a clock known to be wrong."""
        times = {}
        for each in seen:
            times.setdefault(each.says, []).extend([] if each.wrong_clock else [each.when])
        greatest = max((max(each) for each in times.values() if each), default=None)
        return [says for says, each in times.items() if not each or max(each) == greatest]

    def newest(self, seen):
        return min(self.newest_of(seen))
