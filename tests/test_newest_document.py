"""Which state of a record is current when documents give several, in every order they can be imported in. A small writer
puts in a pod what runtime/arrivals.feature A1 to A7 and A11 say an import writes, and the derivations read it back."""

import copy
import random
import re
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from itertools import permutations

import pytest
from rdflib import RDF, BNode, Literal, URIRef
from rdflib.namespace import DCTERMS, SKOS, XSD

from contract import CASCADE, PROV, derivations, query
from engines import ENGINES
from ontologies import terms

PAV = "http://purl.org/pav/"
CHANGED, RETRIEVED, RETRIEVER = (URIRef(PAV + name) for name in ("lastUpdateOn", "retrievedOn", "retrievedBy"))
CURRENT_VERSION = URIRef(PAV + "hasCurrentVersion")
RECORD, PERSON = URIRef("urn:x:record"), URIRef("urn:x:person")
EVERYDAY = derivations("everyday")
TO_THE_PICK = EVERYDAY[:EVERYDAY.index("derivations/current-revisions.rq") + 1]


@dataclass(frozen=True)
class Document:
    """What one document says of the record: its state, and the times the document, its source and its host give. `server`
    makes it a live pull from there, and `base` names the server of a file's records; `kept_as` names its bytes, so two documents that share one are one file; `of` names the
    record, where a pod holds several."""
    says: str
    made: str | None = None
    changed: str | None = None
    pulled: str | None = None
    answered: str | None = None
    gathered: str | None = None
    received: str | None = None
    server: str | None = None
    base: str | None = None
    kept_as: str | None = None
    of: str = "record"


def file(says, made=None, **times):
    return Document(says, made=made, **times)


def pull(says, pulled, server="https://a.example/fhir", **times):
    return Document(says, pulled=pulled, server=server, **times)


def time(text):
    return Literal(text if "T" in text else f"{text}T09:00:00Z", datatype=XSD.dateTime, normalize=False)


def split_zone(text):
    """A date and the zone it states, or none."""
    return re.fullmatch(r"(.*?)(Z|[+-]\d\d:\d\d)?", text).groups()


def as_written(text):
    kind = XSD.dateTime if "T" in text else {4: XSD.gYear, 7: XSD.gYearMonth, 10: XSD.date}[len(split_zone(text)[0])]
    return Literal(text, datatype=kind, normalize=False)


def ranked(text):
    """C1: a creation time as the instant it is ranked at."""
    if "T" in text:
        return time(text if text.endswith("Z") or text[-6] in "+-" else text + "Z")
    day, zone = split_zone(text)
    return time(day + {4: "-01-01", 7: "-01", 10: ""}[len(day)] + "T00:00:00" + (zone or "-12:00"))


def state_named(version):
    return str(version).rsplit(":", 1)[1].replace("-", " ")


class Pod:
    KIND, NAME = CASCADE.ProblemOrDiagnosis, CASCADE.conditionName

    def __init__(self):
        self.triples, self.acts, self.held, self.kept, self.last, self.answered = set(), 0, {}, {}, None, {}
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

    def says_more(self, each):
        """A1, A3: whether a live pull is the first to give a state since the withdrawal in files with no date that is current."""
        graph = self.derived("oxigraph", TO_THE_PICK).triples()
        now = {s: o for s, p, o in graph if p == CURRENT_VERSION}.get(URIRef(f"urn:x:{each.of}"))
        first_day = {s: o for s, p, o in graph if p == CASCADE.withdrawnNoLaterThan}.get(now)
        return (first_day is not None and state_named(now) != each.says
                and not any(answered > first_day.toPython() for answered in self.answered.get((each.of, each.says), ())))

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
            if not each.server or each.made or each.answered or each.gathered:
                return False
            if each.changed and not self.says_more(each):
                return False
            self.answers(each)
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
                            ((each.server or each.base) and Literal(each.server or each.base), CASCADE.serverBaseUrl)):
            if value:
                self.add((document, term, value))
        self.turn_to(each.of)
        self.arrives(act, started, each, document, name, before.get(self.record))
        return True

    def arrives(self, act, started, each, document, name, before):
        version, changed = URIRef(f"urn:x:version:{each.says.replace(' ', '-')}"), each.changed and time(each.changed)
        self.add((self.record, RDF.type, self.KIND), (version, PROV.specializationOf, self.record),
                 (version, self.NAME, Literal(each.says)), *self.withdrawal(version, each.says))
        held = {revision: stamp for revision, (says, stamp) in self.revisions.items() if says == each.says}
        same = [revision for revision, stamp in held.items() if stamp == changed]
        ranks_as_one_held = changed and not each.made and (each.server or not each.answered) and (each.says, changed) in self.sighted_when_changed
        if changed and not each.made:
            self.sighted_when_changed.add((each.says, changed))
        if ranks_as_one_held and not (each.server and self.says_more(each)):
            return
        self.answers(each)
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

    def answers(self, each):
        """Keeps when a live pull gave the state, as the pod does where it writes that it did."""
        if each.server:
            self.answered.setdefault((each.of, each.says), []).append(time(each.made or each.answered or each.gathered or each.pulled).toPython())

    def withdrawal(self, version, says):
        """What a version states when its source took the record back: a state named withdrawn."""
        return [(version, CASCADE.verificationStatus, Literal("entered-in-error"))] if says.startswith("withdrawn") else []

    def enters(self, says, day):
        """A person's entry of a state (A12)."""
        session, revision, version = (URIRef(f"urn:x:session-{day}"), URIRef(f"urn:x:entered-{day}"), URIRef(f"urn:x:version:{says.replace(' ', '-')}"))
        self.add((session, RDF.type, CASCADE.HandEntrySession), (session, PROV.startedAtTime, time(day)),
                 (self.record, RDF.type, self.KIND), (version, PROV.specializationOf, self.record),
                 (version, self.NAME, Literal(says)), *self.withdrawal(version, says),
                 (revision, RDF.type, CASCADE.Revision), (revision, CASCADE.revisionOf, self.record),
                 (revision, CASCADE.version, version), (revision, PROV.generatedAtTime, time(day)),
                 (revision, PROV.wasGeneratedBy, session), (revision, CASCADE.observedAsOf, time(day)),
                 (revision, CASCADE.observedAsOfBasis, CASCADE.ObservedFromEntrySessionStarted))
        self.revisions[revision] = (says, None)
        return session

    def judged(self, verdict, *members, earlier=None, at=None, put_in=False):
        """A person's judgment, made at a time given, else an hour after the last import started; one put in says when it was."""
        judgment = URIRef(f"urn:x:judgment-{len(self.triples)}")
        self.add((PERSON, RDF.type, PROV.Person), (judgment, RDF.type, CASCADE.Judgment),
                 (judgment, CASCADE.verdict, verdict), (judgment, PROV.wasAttributedTo, PERSON),
                 (judgment, PROV.generatedAtTime, time(at or f"{self.now + timedelta(hours=1):%Y-%m-%dT%H:%M:%SZ}")),
                 *((judgment, PROV.hadMember, member) for member in members),
                 *([(judgment, CASCADE.earlierMember, earlier)] if earlier else []),
                 *([(judgment, URIRef("http://purl.org/pav/createdOn"), time(f"{self.now + timedelta(hours=1):%Y-%m-%dT%H:%M:%SZ}"))]
                   if put_in else []))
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
    "files that say when their source answered": ("active", [
        file("active", answered="2026-01-10"), file("stopped", answered="2026-02-10"), file("active", answered="2026-03-10")]),
    "a file whose source answered later with a record last changed before, and a document between": ("active", [
        file("active", "2026-02-10"), file("stopped", answered="2026-03-10", changed="2026-01-10")]),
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

        @pytest.mark.parametrize("verdict", [CASCADE.Erroneous, CASCADE.Before])
        @pytest.mark.parametrize("sent", ["by a transmitter", "by a server", "discounted"])
        def test_counts_the_persons_own_entry_beside_a_judged_document(self, verdict, sent):
            """reads the state the person entered when they judge a document's revision of it, wherever another document came from"""
            pod = imported_one_by_one(file("active", "2026-01-10"))
            act = pod.import_(pull("stopped", "2026-02-10") if sent == "by a server" else file("stopped", "2026-02-10"))
            if sent == "by a transmitter":
                making, association = BNode(), BNode()
                pod.add((pod.kept["2-0"], PROV.wasGeneratedBy, making), (making, PROV.qualifiedAssociation, association),
                        (association, PROV.hadRole, CASCADE.TransmitterRole), (association, PROV.agent, URIRef("urn:x:relay")))
            elif sent == "discounted":
                pod.judged(CASCADE.ClockDiscounted, act)
            document, stopped = pod.revisions
            pod.enters("active", "2026-07-10")
            pod.judged(verdict, document, *([stopped] if verdict == CASCADE.Before else []),
                       earlier=document if verdict == CASCADE.Before else None, at="2026-08-10")
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_does_not_discount_a_revision_with_no_act(self):
            """does not discount a revision that names no act for another act's clock"""
            pod = imported_one_by_one(file("active"), file("stopped", received="2026-06-01"))
            active, _ = pod.revisions
            pod.triples = {each for each in pod.triples if each[:2] != (active, PROV.wasGeneratedBy)}
            pod.judged(CASCADE.ClockDiscounted, URIRef("urn:x:import-2"))
            assert not [each for each in pod.derived("oxigraph", TO_THE_PICK).triples() if each[1] == CASCADE.observationTimeDiscountedBy]

        def test_keeps_an_entry_marked_erroneous_out_whatever_the_clocks_say(self):
            """keeps out an entry an Erroneous names, also one dated before the entry, until the person enters the state again"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            pod.enters("active", "2026-07-10")
            document, _, entered = pod.revisions
            pod.judged(CASCADE.Erroneous, document, at="2026-06-20")
            assert pod.reads() == pod.reads("rdflib") == "active"
            pod.judged(CASCADE.Erroneous, entered, at="2026-07-01")
            assert pod.reads() == pod.reads("rdflib") == "stopped"
            pod.import_(file("active", "2026-08-10"))
            assert pod.reads() == pod.reads("rdflib") == "stopped"
            pod.enters("active", "2026-07-05")
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_keeps_two_entries_marked_erroneous_out(self):
            """keeps out two entries of a state that an Erroneous each names, neither ending the other's"""
            pod = imported_one_by_one(file("stopped", "2025-12-10"))
            for day in ("2026-07-10", "2026-07-11"):
                pod.enters("active", day)
            for entry in pod.saying("active"):
                pod.judged(CASCADE.Erroneous, entry, at="2026-07-01")
            assert pod.reads() == pod.reads("rdflib") == "stopped"

        @pytest.mark.parametrize("ended", ["invalidated", "replaced", "never one"])
        def test_reads_an_entry_no_standing_erroneous_names(self, ended):
            """reads an entry whose Erroneous was taken back or replaced, or that another judgment names, and it ends one over a document"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2025-12-10"))
            document, stopped = pod.revisions
            pod.judged(CASCADE.Erroneous, document, at="2026-06-20")
            pod.enters("active", "2026-07-10")
            entry = pod.saying("active")[1]
            if ended == "never one":
                pod.judged(CASCADE.Same, stopped, entry, at="2026-07-20")
            else:
                wrong = pod.judged(CASCADE.Erroneous, entry, at="2026-07-20")
                if ended == "invalidated":
                    pod.add((URIRef("urn:x:retraction"), PROV.invalidated, wrong))
                else:
                    pod.add((pod.judged(CASCADE.Same, stopped, entry, at="2026-07-21"), DCTERMS.replaces, wrong))
            pod.import_(file("active", "2026-09-10"), file("stopped", "2026-08-10"))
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

        MOVED = (file("active", "2026-01-11", changed="2026-01-10"), file("active", "2026-03-11", changed="2026-03-10"),
                 file("stopped", "2026-03-20", changed="2026-02-10"))

        @pytest.mark.parametrize("order", [*permutations(MOVED)], ids=["1 2 3", "1 3 2", "2 1 3", "2 3 1", "3 1 2", "3 2 1"])
        def test_keeps_a_change_time_the_pod_held_when_the_state_was_placed_out(self, order):
            """keeps a document out whose change time the pod held when the state was placed, though no revision carries it"""
            pod = self.placed(order)
            for each in (pull("active", "2026-06-20", made="2026-06-20", changed="2026-03-10"), file("active", "2026-06-21")):
                pod.import_(each)
                assert pod.reads() == pod.reads("rdflib") == "stopped"

        @pytest.mark.parametrize("order", [*permutations(MOVED)], ids=["1 2 3", "1 3 2", "2 1 3", "2 3 1", "3 1 2", "3 2 1"])
        def test_counts_a_change_time_after_every_one_held_when_the_state_was_placed(self, order):
            """counts a document whose change time is after each the pod held when the state was placed"""
            pod = self.placed(order)
            pod.import_(file("active", "2026-06-20", changed="2026-03-12"))
            assert pod.reads() == pod.reads("rdflib") == "active"

        @pytest.mark.parametrize("order", [*permutations((*STAMPED, file("active", "2026-03-11", changed="2026-03-10")))],
                                 ids=["1 2 3", "1 3 2", "2 1 3", "2 3 1", "3 1 2", "3 2 1"])
        def test_places_the_state_whichever_of_its_revisions_the_person_named(self, order):
            """keeps the state out, whichever of its revisions the person named, until it is given as changed since"""
            for number in range(len(imported_one_by_one(*order).saying("active"))):
                pod = imported_one_by_one(*order)
                named, (stopped,) = pod.saying("active")[number], pod.saying("stopped")
                pod.judged(CASCADE.Before, named, stopped, earlier=named)
                assert pod.reads() == pod.reads("rdflib") == "stopped"
                pod.import_(file("active", "2026-06-11", changed="2026-03-10"))
                assert pod.reads() == "stopped" and pod.review() == []
                pod.import_(file("active", "2026-06-12", changed="2026-05-10"))
                assert pod.reads() == "active"

        def test_counts_a_restart_once_given_with_no_change_time_first(self):
            """reads one state whichever of two later documents, one with a change time and one with none, came first"""
            later = [file("active", "2026-06-11"), file("active", "2026-05-11", changed="2026-05-10"), file("stopped", "2026-06-05")]
            for order in permutations(later):
                pod = self.placed(self.STAMPED)
                for each in order:
                    pod.import_(each)
                assert pod.reads() == "active"

        def test_counts_every_document_once_the_state_was_restarted(self):
            """reads one state whichever of the documents the pod held, one with no change time, wrote the revision placed"""
            held = [file("active", "2026-05-20"), file("active", "2026-02-11", changed="2026-02-10"), file("stopped", "2026-01-05")]
            later = [file("active", "2026-03-11", changed="2026-03-10"), file("stopped", "2026-04-10")]
            for order in permutations(held):
                pod = self.placed(order)
                for each in later:
                    pod.import_(each)
                assert pod.reads() == pod.reads("rdflib") == "active"

        def test_counts_a_document_that_repeats_a_revision_the_person_did_not_name(self):
            """counts, once the state was restarted, a document that repeats a revision of it the person did not name"""
            pod = imported_one_by_one(file("active", "2026-01-05"), file("stopped", "2026-02-11", changed="2026-02-10"),
                                      file("active", "2026-01-11", changed="2026-01-10"))
            _, stopped, named = pod.revisions
            pod.judged(CASCADE.Before, named, stopped, earlier=named)
            for each in (file("active", "2026-03-11", changed="2026-03-10"), file("stopped", "2026-04-10"), file("active", "2026-05-10")):
                pod.import_(each)
            assert pod.reads() == pod.reads("rdflib") == "active"

        def test_keeps_a_state_out_that_a_clock_behind_the_import_placed(self):
            """keeps the state out where the judgment's clock was behind the import that brought it"""
            pod = self.placed(self.UNSTAMPED, at="2026-05-01")
            pod.import_(file("active", "2025-12-31", changed="2025-12-30"))
            assert pod.reads() == pod.reads("rdflib") == "stopped"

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

        OLD = file("active", "2026-01-21", changed="2026-01-20")

        @pytest.mark.parametrize("stopped", [
            pytest.param([file("stopped", "2026-02-11", changed="2026-02-10")], id="stopped with a change time"),
            pytest.param([file("stopped", "2026-02-11")], id="stopped with none"),
            pytest.param([file("stopped", "2025-12-10"), file("stopped", "2026-02-11")], id="stopped in two documents"),
            pytest.param([file("stopped", "2026-01-14", changed="2026-01-13"), file("stopped", "2026-02-11", changed="2026-02-10")],
                         id="stopped at two change times")])
        @pytest.mark.parametrize("newer", [file("active", "2026-06-10"), pull("active", "2026-06-10")], ids=["a document", "a pull"])
        def test_keeps_the_state_out_that_changed_before_the_other_did(self, stopped, newer):
            """keeps the state out, whenever a document of before the other state changed comes in beside a newer one"""
            for before in (stopped, [*stopped, newer], [*stopped, self.OLD], [*stopped, newer, self.OLD], [self.OLD, newer, *stopped]):
                pod = imported_one_by_one(self.STAMPED[0], *before)
                pod.placed_before("active", "stopped")
                for each in (newer, self.OLD):
                    pod.import_(each)
                    assert pod.reads() == pod.reads("rdflib") == "stopped"

        def test_counts_a_change_after_the_other_state_did(self):
            """counts the state given with a change time after the other's, and what repeats it, where the other's newest document gives none"""
            for order in permutations([self.STAMPED[1], file("stopped", "2026-04-20")]):
                pod = self.placed((self.STAMPED[0], *order))
                pod.import_(file("active", "2026-04-02", changed="2026-04-01"))
                assert pod.reads() == "stopped"
                pod.import_(file("active", "2026-05-10"))
                assert pod.reads() == pod.reads("rdflib") == "active"

        @pytest.mark.parametrize("day, expected", [("2026-06-14", "stopped"), ("2026-06-16", "active")])
        def test_compares_a_change_with_when_the_person_entered_the_other_state(self, day, expected):
            """keeps the state out that changed before the person entered the other one, and counts it where it changed after"""
            pod = imported_one_by_one(*self.STAMPED)
            pod.enters("stopped", "2026-06-15")
            pod.now = datetime(2026, 6, 20, 9, tzinfo=timezone.utc)
            pod.placed_before("active", "stopped")
            for each in (file("active", "2026-06-17", changed=day), file("active", "2026-06-25")):
                pod.import_(each)
            assert pod.reads() == pod.reads("rdflib") == expected

        @pytest.mark.parametrize("day, expected", [("2026-03-01", "stopped"), ("2026-06-16", "active")])
        def test_compares_a_change_with_when_the_person_entered_the_state(self, day, expected):
            """keeps the state out that changed before the person entered it, and counts it where it changed after, in every order"""
            for order in permutations(self.STAMPED):
                for later in permutations([file("active", "2026-07-01", changed=day), file("active", "2026-07-02")]):
                    pod = imported_one_by_one(*order)
                    pod.enters("active", "2026-06-15")
                    pod.now = datetime(2026, 6, 20, 9, tzinfo=timezone.utc)
                    pod.placed_before("active", "stopped")
                    assert pod.reads() == "stopped"
                    for each in later:
                        pod.import_(each)
                    assert pod.reads() == expected, (order, later)
            assert pod.reads("rdflib") == expected

        def test_keeps_a_revision_not_named_out_that_changed_before_the_other_state(self):
            """keeps out a revision the person did not name that changed before the other state did"""
            pod = imported_one_by_one(*self.STAMPED, self.OLD)
            named, stopped, _ = pod.revisions
            pod.judged(CASCADE.Before, named, stopped, earlier=named)
            pod.import_(file("active", "2026-06-10"))
            assert pod.reads() == pod.reads("rdflib") == "stopped"

    class TestGivenTheReview:
        """given what the review lists of a record's pick · runtime/currency.feature C5"""

        BOTH = [("no-basis", "active"), ("no-basis", "stopped")]

        @pytest.mark.parametrize("one, other, listed", [
            pytest.param("2026-03-10", "2026-03-10T09:00:00-05:00", True, id="a day and a time that day"),
            pytest.param("2026-03-10", "2026-03-10T06:00:00-05:00", True, id="a day and an earlier time that day"),
            pytest.param("2026-03-10T09:00:00", "2026-03-10T09:00:00-05:00", True, id="a time with no zone and one with a zone"),
            pytest.param("2026-03-10-05:00", "2026-03-10T09:00:00-05:00", True, id="a day in a zone and a time that day"),
            pytest.param("2026-03-10", "2026-03-11T01:00:00+14:00", True, id="a day and a time the next day far east"),
            pytest.param("2026-03-10T20:00:00", "2026-03-11T00:30:00Z", True, id="a time with no zone and one after midnight"),
            pytest.param("2026-03-10T09:00:00", "2026-03-10T09:00:00-12:00", True, id="a time with no zone and the last it can be"),
            pytest.param("2026-03-10T09:00:00", "2026-03-09T18:59:59Z", False, id="a time with no zone and one before the first it can be"),
            pytest.param("2026-03-10", "2026-03-10T20:00:00", True, id="a day and a time that day, neither with a zone"),
            pytest.param("2026-03-10", "2026-03-11T00:00:00", False, id="a day and a time the next day, neither with a zone"),
            pytest.param("2026-03-10", "2026-03-11", False, id="two days with no zone"),
            pytest.param("2026-03-10-05:00", "2026-03-11", True, id="a day in a zone and the next day with none"),
            pytest.param("2026", "2026-05-10", True, id="a year and a day in it"),
            pytest.param("2026-05", "2026-05-10", True, id="a month and a day in it"),
            pytest.param("2024-02", "2024-03-01T11:59:59Z", True, id="a leap February and its last second"),
            pytest.param("2026-02", "2026-02-28T23:00:00-12:00", True, id="a February and its last hour"),
            pytest.param("2026-02", "2026-03-01T12:00:00Z", False, id="a February and the first instant after it"),
            pytest.param("2026-04-05:00", "2026-05-01T04:59:59Z", True, id="a month in a zone and its last second"),
            pytest.param("2025", "2026-05-10", False, id="a year and a day after it"),
            pytest.param("2026-03-10-05:00", "2026-03-11T05:00:00Z", False, id="a day in a zone and the first instant after it"),
            pytest.param("2026-03-10T08:00:00-05:00", "2026-03-10T09:00:00-05:00", False, id="two times with a zone that day"),
            pytest.param("2026-03-10T09:00:00", "2026-03-10T10:00:00", False, id="two times with no zone that day"),
            pytest.param("2026-03-10", "2026-03-11T09:00:00-05:00", False, id="a day and a time after its end everywhere")])
        def test_lists_a_pick_the_dates_do_not_settle(self, one, other, listed):
            """lists a pick between two dates that can mean one time: any of a day, month or year, in any zone where one has none"""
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

        @staticmethod
        def answered(pod, answer):
            """The pod once the person answers of "stopped", in one of the ways there are."""
            pod = copy.deepcopy(pod)
            if answer == "erroneous":
                pod.judged(CASCADE.Erroneous, *pod.saying("stopped")[:1])
            elif answer == "before":
                pod.placed_before("stopped", "active")
            else:
                pod.enters(answer, f"{pod.now + timedelta(hours=1):%Y-%m-%dT%H:%M:%SZ}")
            return pod

        WRONG = (file("active", "2026-01-10", changed="2026-01-09"), file("stopped", "2026-02-10", changed="2026-02-09"))

        def wrong(self):
            pod = imported_one_by_one(*self.WRONG)
            pod.judged(CASCADE.Erroneous, *pod.saying("stopped"))
            return pod

        @pytest.mark.parametrize("answer", ["erroneous", "before", "active", "stopped"])
        def test_lists_an_erroneous_state_given_as_changed_since(self, answer):
            """lists a state marked erroneous that a document imported since gives as changed since, until the person says again"""
            pod = self.wrong()
            pod.import_(file("stopped", "2026-05-10", changed="2026-05-09"))
            assert pod.reads() == "active"
            assert pod.review() == pod.review("rdflib") == self.BOTH
            pod = self.answered(pod, answer)
            assert pod.review() == pod.review("rdflib") == []
            pod.import_(file("stopped", "2026-05-20", changed="2026-05-09"))
            assert pod.review() == []

        @pytest.mark.parametrize("since", [
            pytest.param(file("stopped", "2026-05-10"), id="no change time"),
            pytest.param(file("stopped", "2026-05-10", changed="2026-02-09"), id="the judged change time"),
            pytest.param(file("stopped", "2026-01-09", changed="2026-01-08"), id="an earlier change time")])
        def test_does_not_list_an_erroneous_state_that_did_not_change(self, since):
            """does not list a state marked erroneous that a document gives again with no later change time"""
            pod = self.wrong()
            pod.import_(since)
            assert pod.review() == pod.review("rdflib") == []

        def test_does_not_list_an_erroneous_state_changed_before_it_was_last_seen(self):
            """does not list a state judged with no change time that a document says changed before it was last seen then"""
            pod = imported_one_by_one(file("active", "2026-01-10"), file("stopped", "2026-02-10"))
            pod.judged(CASCADE.Erroneous, *pod.saying("stopped"))
            pod.import_(file("stopped", "2026-05-10", changed="2026-02-05"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

        def test_does_not_list_an_erroneous_state_older_than_the_one_shown(self):
            """does not list a state marked erroneous that changed since, but before the state shown did"""
            pod = self.wrong()
            pod.import_(file("active", "2026-06-10", changed="2026-06-09"), file("stopped", "2026-05-10", changed="2026-05-09"))
            assert pod.review() == pod.review("rdflib") == []

        def test_compares_an_erroneous_state_with_every_change_time_known_when_it_was_judged(self):
            """does not list a change time the pod held for the state when it was judged, whichever document came first"""
            for order in permutations([file("stopped", "2026-02-10", changed="2026-02-09"), file("stopped", "2026-04-10", changed="2026-04-09")]):
                pod = imported_one_by_one(self.WRONG[0], *order)
                pod.judged(CASCADE.Erroneous, pod.saying("stopped")[0])
                pod.import_(file("stopped", "2026-05-10", changed="2026-04-09"))
                assert pod.reads() == "active" and pod.review() == []

        def test_lists_an_erroneous_state_alone_where_the_record_has_no_other(self):
            """lists the judged state alone where the record has no current one"""
            pod = imported_one_by_one(file("stopped", "2026-02-10"))
            pod.judged(CASCADE.Erroneous, *pod.revisions)
            pod.import_(file("stopped", "2026-12-10", changed="2026-12-09"))
            assert pod.reads() is None
            assert pod.review() == pod.review("rdflib") == [("no-basis", "stopped")]

        @pytest.mark.parametrize("documents", [
            pytest.param([file("active", gathered="2026-06-10"), file("stopped", "2026-10-12"), file("active", "2026-09-20", changed="2026-07-03")],
                         id="gathered"),
            pytest.param([pull("active", "2026-06-10"), file("stopped", "2026-10-12"), pull("active", "2026-09-21", changed="2026-09-20")],
                         id="pulled")])
        def test_compares_a_state_by_the_last_time_it_was_seen(self, documents):
            """does not list a state for an earlier time it was seen at, whichever document wrote a revision of its own"""
            for order in permutations(documents):
                pod = imported_one_by_one(*order)
                assert pod.reads() == "stopped" and pod.review() == pod.review("rdflib") == []

        def test_lists_a_state_whose_one_time_is_discounted_beside_one_that_stands(self):
            """lists a state once, with no basis, for an entry on a discounted clock, which stood beside the pick, not for its document's time"""
            pod = imported_one_by_one(file("active", "2026-02-10"), file("stopped", "2026-01-10"))
            pod.judged(CASCADE.ClockDiscounted, pod.enters("stopped", "2026-03-10"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == self.BOTH

        def test_names_a_state_once(self):
            """names a state once where a Before took out two revisions of it"""
            pod = imported_one_by_one(file("active", "2026-01-11", changed="2026-01-10"), file("stopped", "2026-01-21", changed="2026-01-20"),
                                      file("active", "2026-02-11", changed="2026-02-10"))
            pod.placed_before("active", "stopped")
            pod.import_(file("active", "2026-06-10"))
            assert len(pod.saying("active")) == 2 and pod.review() == pod.review("rdflib") == self.BOTH

        UNDATED = (file("stopped", "2026-01-10"), file("active", "2025-12-10"))

        @pytest.mark.parametrize("answer", ["erroneous", "before", "active", "stopped"])
        @pytest.mark.parametrize("since", [
            pytest.param(file("stopped", "2026-06-10"), id="a document made since"),
            pytest.param(file("stopped", "2026-02-10"), id="a document made before the judgment")])
        def test_lists_a_state_placed_before_another_that_a_document_imported_since_gives(self, since, answer):
            """lists a state placed before another that a newest document imported since gives again, until the person says again"""
            pod = imported_one_by_one(*self.UNDATED)
            pod.placed_before("stopped", "active")
            assert pod.review() == []
            pod.import_(since)
            assert pod.reads() == "active"
            assert pod.review() == pod.review("rdflib") == self.BOTH
            pod = self.answered(pod, answer)
            assert pod.reads() == ("stopped" if answer == "stopped" else "active")
            assert ("no-basis", "stopped") not in pod.review() and pod.review() == pod.review("rdflib")

        def test_asks_again_after_a_newer_document_with_no_change_time(self):
            """lists the state again for each newer document with no change time: a medicine may really have been started again"""
            pod = imported_one_by_one(*self.UNDATED)
            for day in ("2026-06-10", "2026-06-11"):
                pod.placed_before("stopped", "active")
                assert pod.review() == []
                pod.import_(file("stopped", day))
                assert pod.review() == self.BOTH

        def test_does_not_list_a_state_a_dated_answer_says_did_not_change(self):
            """does not list a state placed before another that each day's answer gives with the change time it had"""
            pod = imported_one_by_one(file("active", "2026-01-11", changed="2026-01-05"), file("stopped", "2026-02-11", changed="2026-01-10"))
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-20", made="2026-06-20", changed="2026-01-10"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

        @pytest.mark.parametrize("documents, since", [
            pytest.param(UNDATED, file("stopped", "2026-01-05"), id="older than the state had been given"),
            pytest.param(UNDATED, file("stopped", received="2026-06-10"), id="a file with no date"),
            pytest.param((file("active", "2026-02-10", changed="2026-02-09"), file("stopped", "2026-03-10")), file("stopped", "2026-01-20"),
                         id="older than the state shown")])
        def test_does_not_list_a_document_that_would_not_win(self, documents, since):
            """does not list a state placed before another that a document gives which its date alone would not make the newest"""
            pod = imported_one_by_one(*documents)
            pod.placed_before("stopped", "active")
            pod.import_(since)
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

        def test_lists_a_pull_with_no_date_whose_source_changed_its_answer(self):
            """lists a pull with no date where the pull before it of that source gave another state, and never one that repeats"""
            pod = imported_one_by_one(*self.UNDATED, pull("active", "2026-06-01"))
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-10", server="https://b.example/fhir"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []
            pod.import_(pull("stopped", "2026-06-11"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == self.BOTH
            pod.import_(pull("stopped", "2026-06-12"))
            assert pod.review() == pod.review("rdflib") == self.BOTH
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-13"))
            assert pod.review() == pod.review("rdflib") == []

        def test_does_not_list_a_pull_whose_source_changed_its_answer_after_it(self):
            """does not list a newest pull that says nothing new for one of another source that gave another state only later"""
            pod = imported_one_by_one(*self.UNDATED)
            pod.placed_before("stopped", "active")
            for state, day, server in (("stopped", "2026-06-10", "b"), ("active", "2026-06-11", "b"), ("stopped", "2026-06-12", "c")):
                pod.import_(pull(state, day, server=f"https://{server}.example/fhir"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

        def test_lists_a_state_that_only_a_discounted_pull_is_newer_than(self):
            """lists a state placed before another that a document gives again, though a pull with a discounted clock says later"""
            pod = imported_one_by_one(file("stopped", gathered="2026-01-10"), file("active", gathered="2025-12-10"))
            pod.placed_before("stopped", "active")
            pod.judged(CASCADE.ClockDiscounted, pod.import_(pull("active", "2026-09-10")))
            pod.import_(file("stopped", gathered="2026-06-10"))
            assert ("no-basis", "stopped") in pod.review() and pod.review() == pod.review("rdflib")

        def test_does_not_list_a_state_whose_source_went_on_to_say_another(self):
            """does not list a state for a pull that a later one of its source follows, also where that one's clock is discounted"""
            pod = imported_one_by_one(file("stopped", gathered="2026-01-10"), file("active", gathered="2025-12-10"), pull("active", "2026-06-01"))
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-10"))
            last = pod.import_(pull("active", "2026-06-11"))
            assert pod.reads() == "active" and pod.review() == []
            pod.judged(CASCADE.ClockDiscounted, last)
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

        def test_lists_a_change_before_the_other_state_that_the_dates_make_the_newest(self):
            """lists a state placed before another whose newest document says it changed since it was known, but before the other did"""
            pod = imported_one_by_one(file("stopped", "2026-01-11", changed="2026-01-10"), file("active", "2026-02-10"))
            pod.placed_before("stopped", "active")
            pod.import_(file("stopped", "2026-06-10", changed="2026-01-20"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == self.BOTH
            pod.placed_before("stopped", "active")
            pod.import_(file("stopped", "2026-06-11", changed="2026-01-20"))
            assert pod.review() == []

        A, B = "https://a.example/fhir", "https://b.example/fhir"

        @pytest.mark.parametrize("documents, kind", [
            pytest.param([file("active", answered="2026-01-10", base=A), file("stopped", answered="2026-02-10", base=A)], None,
                         id="files of one server"),
            pytest.param([pull("active", "2026-01-11", answered="2026-01-10"), file("stopped", answered="2026-02-10", base=A)], None,
                         id="a pull and a file of one server"),
            pytest.param([file("active", answered="2026-01-10", base=A), file("stopped", answered="2026-02-10", base=B)], "observed-later",
                         id="files of two servers"),
            pytest.param([file("active", answered="2026-01-10"), file("stopped", answered="2026-02-10")], "observed-later",
                         id="files that name no server"),
            pytest.param([file("active", answered="2026-02-10", base=A), file("active", answered="2026-01-10", base=A),
                          file("stopped", answered="2026-02-10", base=A)], "no-basis", id="files of one server and one instant"),
            pytest.param([file("active", "2026-01-10"), file("stopped", answered="2026-02-10", base=A)], "observed-later",
                         id="a document and an answer")])
        def test_lists_no_two_answers_of_one_source(self, documents, kind):
            """lists a pick between the days of two answers, but where one source gave both"""
            for order in permutations(documents):
                pod = imported_one_by_one(*order)
                listed = [(kind, "active"), (kind, "stopped")] if kind else []
                assert pod.reads() == ("active" if kind == "no-basis" else "stopped")
                assert pod.review() == pod.review("rdflib") == listed

        def test_lists_no_answer_a_withdrawal_set_aside_beside_a_later_one_of_its_source(self):
            """lists no answer that a withdrawal set aside where a later answer of its source is shown"""
            documents = [file("withdrawn", received="2026-02-01"), file("active", answered="2026-01-10", base=self.A),
                         file("stopped", answered="2026-03-10", base=self.A)]
            for order in permutations(documents):
                pod = imported_one_by_one(*order)
                assert pod.reads() == "stopped"
                assert "active" not in [says for _, says in pod.review()] and pod.review() == pod.review("rdflib")

        def test_does_not_list_a_pull_answered_as_of_a_time(self):
            """does not list each pull whose source says when it answered and nothing of a change"""
            pod = imported_one_by_one(*self.UNDATED)
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-10", answered="2026-06-10"))
            assert pod.reads() == "active" and pod.review() == []

        def test_does_not_list_a_pull_that_a_later_pull_follows(self):
            """does not list a pull that another of its source followed, though its clock says it is the newest"""
            pod = imported_one_by_one(*self.UNDATED, pull("active", "2026-06-01"))
            pod.placed_before("stopped", "active")
            pod.import_(pull("stopped", "2026-06-20"))
            pod.import_(pull("active", "2026-06-10"))
            assert pod.reads() == "active" and pod.review() == pod.review("rdflib") == []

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
            for relative in ("derivations/entry-sightings.rq", "derivations/entry-picks.rq", "derivations/entry-values.rq"):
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


def states_placed_before(pod, earlier, later, named=0, at=None, put_in=False):
    """A person's Before between two records' states, naming the first or the last revision the pod holds of each."""
    first, second = ([revision for revisions, _ in pod.held.values() for revision, (says, _) in revisions.items() if says == state][named]
                     for state in (earlier, later))
    pod.judged(CASCADE.Before, first, second, earlier=first, at=at, put_in=put_in)


def rests_on_its_import(pod, says):
    """Has the state's one revision rest on the day its file was brought in beside its source's change time, which no import writes and another program could."""
    pod.turn_to(says.split()[0])
    (revision,) = pod.saying(says)
    pod.triples.remove((revision, CASCADE.observedAsOfBasis, CASCADE.ObservedFromSourceChanged))
    pod.add((revision, CASCADE.observedAsOfBasis, CASCADE.ObservedFromImportStarted))


NO_TIME = ("garbage", "2026-13-45T09:00:00Z")


def with_no_time(pod, says, *terms, written="garbage"):
    """Gives the revisions of the state a time that is no time in place of each there is, as another program could write."""
    for revision in [each for revisions, _ in pod.held.values() for each, (state, _) in revisions.items() if state == says]:
        for triple in [(s, p, o) for s, p, o in pod.triples if s == revision and p in terms]:
            pod.triples.remove(triple)
            pod.add((*triple[:2], Literal(written, datatype=XSD.dateTime, normalize=False)))


@pytest.mark.parametrize("engine", sorted(ENGINES))
@pytest.mark.parametrize("written", NO_TIME)
class TestATimeThatIsNoTime:
    """A time of observation or of change that is no time · runtime/currency.feature C1"""

    @pytest.mark.parametrize("unreadable, other", [("a active", "a stopped"), ("a stopped", "a active")])
    def test_ranks_a_state_observed_at_none_before_any_other(self, engine, written, unreadable, other):
        """reads the state whose time of observation can be read, whichever it is"""
        pod = imported_one_by_one(of(unreadable, "2026-03-10"), of(other, "2026-01-10"))
        with_no_time(pod, unreadable, CASCADE.observedAsOf, written=written)
        pod.turn_to("a")
        assert pod.reads(engine) == other

    @pytest.mark.parametrize("unreadable, other", [("a active", "b active"), ("b active", "a active")])
    def test_leads_an_entry_by_the_time_that_can_be_read(self, engine, written, unreadable, other):
        """leads an entry by the record whose time of observation can be read"""
        pod = imported_one_by_one(of(unreadable, "2026-03-10"), of(other, "2026-01-10"))
        with_no_time(pod, unreadable, CASCADE.observedAsOf, written=written)
        assert entry(pod, engine)["lead"] == other

    def test_leads_by_the_least_name_where_neither_can_be_read(self, engine, written):
        """leads an entry by the least name where neither time of observation can be read"""
        pod = imported_one_by_one(of("a active", "2026-01-10"), of("b active", "2026-03-10"))
        for says, text in (("a active", written), ("b active", written + "z")):
            with_no_time(pod, says, CASCADE.observedAsOf, written=text)
        assert entry(pod, engine)["lead"] == "a active"

    @pytest.mark.parametrize("unreadable, other", [("a active", "a stopped"), ("a stopped", "a active"), ("a active", "b active"), ("b active", "a active")])
    @pytest.mark.parametrize("made, newest", [("2026-05-10", True), ("2026-02-10", False)])
    def test_reads_a_change_at_none_as_no_change_time(self, engine, written, unreadable, other, made, newest):
        """ranks what gives a change time that is no time by its document, beside what gives one that can be read"""
        pod = imported_one_by_one(of(unreadable, made, changed="2026-02-01"), of(other, "2026-04-10", changed="2026-01-10"))
        with_no_time(pod, unreadable, CHANGED, written=written)
        pod.turn_to("a")
        assert (entry(pod, engine)["lead"] if other[0] != unreadable[0] else pod.reads(engine)) == (unreadable if newest else other)


class Prescribed(Pod):
    """Records of one medicine, each prescribed on the day its state names last and completed, so that none puts another aside."""
    KIND, NAME = CASCADE.PrescribedOrReportedMedication, CASCADE.drugName

    def withdrawal(self, version, says):
        return [(version, CASCADE.prescribedOrReported, Literal("prescribed")), (version, CASCADE.workflowStatus, Literal("completed")),
                (version, CASCADE.prescriptionWrittenDate, Literal("-".join(says.split()[2:]), datatype=XSD.date, normalize=False))]


class TestAPrescriptionWrittenInAFarYear:
    """Which prescription leads where one is dated in a far year · runtime/currency.feature C6e"""

    @pytest.mark.parametrize("engine, far", [*((engine, "9999 12 31") for engine in sorted(ENGINES)), ("oxigraph", "12026 01 01")])
    def test_names_the_record_itself(self, engine, far):
        """leads with the one written last, under its own name, in either order"""
        documents = [of(f"a active {far}", "2026-01-10"), of("b active 2026 01 01", "2026-01-10")]
        for order in permutations(documents):
            pod = Prescribed()
            for each in order:
                pod.import_(each)
            assert entry(pod, engine)["lead"] == f"a active {far}"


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

        RESOLVED = of("a resolved", "2026-06-11", changed="2026-06-10")
        ACTIVE = of("b active", "2026-05-02", changed="2026-05-01")

        @pytest.mark.parametrize("early, late, expected", [
            pytest.param([RESOLVED, ACTIVE], [of("a active", "2026-06-20", changed="2026-06-19"),
                                              of("a resolved", "2026-07-02", changed="2026-07-01")], "a resolved",
                         id="it went and came back, later than the other's state"),
            pytest.param([RESOLVED, of("b active", "2026-07-10")], [of("a active", "2026-06-20", changed="2026-06-19"),
                                                                     of("a resolved", "2026-08-02", changed="2026-07-01")], "b active",
                         id="it went and came back before the other's state"),
            pytest.param([RESOLVED, ACTIVE], [of("a active", "2026-06-20", changed="2026-06-19")], "a active",
                         id="it changed to another state"),
            pytest.param([RESOLVED, ACTIVE], [of("a active", "2026-06-05", changed="2026-06-04"), of("a resolved", "2026-08-01"),
                                              of("a resolved", "2026-08-02", changed="2026-06-10")], "b active",
                         id="documents that say nothing new of it"),
            pytest.param([of("a resolved", "2026-06-02", changed="2026-06-01"), of("a active", "2026-06-06", changed="2026-06-05"),
                          RESOLVED, ACTIVE], [of("a resolved", "2026-08-02", changed="2026-06-10")], "b active",
                         id="it had gone and come back when they judged"),
            pytest.param([RESOLVED, ACTIVE], [of("b resolved", "2026-05-11", changed="2026-05-10"),
                                              of("b active", "2026-05-21", changed="2026-05-20")], "b active",
                         id="the other's went and came back"),
            pytest.param([RESOLVED, ACTIVE], [of("b active", "2026-07-02", changed="2026-07-01"), of("a resolved", "2026-08-01")],
                         "b active", id="only the other's changed since"),
            pytest.param([RESOLVED, ACTIVE], [of("b resolved", "2026-08-01", changed="2026-05-20"), of("a resolved", "2026-08-02")],
                         "b resolved", id="the other's changed to another state, before the state placed first did"),
            pytest.param([RESOLVED, ACTIVE], [of("b resolved", "2026-08-01", changed="2026-07-20"),
                                              of("a resolved", "2026-08-02", changed="2026-06-10")],
                         "b resolved", id="the other's changed to another state since"),
            pytest.param([RESOLVED, ACTIVE], [of("b resolved", "2026-08-01", changed="2026-05-20"),
                                              of("a resolved", "2026-07-02", changed="2026-07-01")],
                         "a resolved", id="the other's changed to another state, and the state was given as changed since")])
        @pytest.mark.parametrize("named", [0, -1], ids=["the first revision named", "the last revision named"])
        def test_holds_until_the_state_is_given_as_changed_since(self, named, early, late, expected):
            """takes all three from the member placed last until the other's state is given as changed since, in every order"""
            for before in permutations(early):
                for after in permutations(late):
                    pod = imported_one_by_one(*before)
                    states_placed_before(pod, "a resolved", "b active", named)
                    assert set(entry(pod).values()) == {"b active"}, before
                    for each in after:
                        pod.import_(each)
                    assert set(entry(pod).values()) == {expected}, (before, after)
            assert set(entry(pod, "rdflib").values()) == {expected}

        @pytest.mark.parametrize("verdict, expected", [(CASCADE.Erroneous, "a resolved"), (CASCADE.Before, "b resolved")],
                                 ids=["they call it wrong", "they place it before another of its record's"])
        def test_reads_what_they_say_since_of_the_other_state(self, verdict, expected):
            """ends once they call the other state wrong, and holds where they place it before another of its record, in every order"""
            for order in permutations([self.RESOLVED, self.ACTIVE, of("b resolved", "2026-02-02", changed="2026-02-01")]):
                for named in (0, -1):
                    pod = imported_one_by_one(*order)
                    states_placed_before(pod, "a resolved", "b active", named)
                    assert set(entry(pod).values()) == {"b active"}, order
                    pod.turn_to("b")
                    (active,), (resolved,) = pod.saying("b active"), pod.saying("b resolved")
                    pod.judged(verdict, active, *([resolved] if verdict == CASCADE.Before else []),
                               earlier=active if verdict == CASCADE.Before else None)
                    assert set(entry(pod).values()) == {expected}, order
            assert set(entry(pod, "rdflib").values()) == {expected}

        def test_gives_way_to_what_they_say_of_the_others_new_state(self):
            """takes all three from the member placed first once the person places the other's new state before it, until they retract that"""
            pod = imported_one_by_one(self.RESOLVED, self.ACTIVE)
            states_placed_before(pod, "a resolved", "b active")
            pod.import_(of("b resolved", "2026-08-01", changed="2026-07-20"))
            assert set(entry(pod).values()) == {"b resolved"}
            states_placed_before(pod, "b resolved", "a resolved")
            assert set(entry(pod).values()) == set(entry(pod, "rdflib").values()) == {"a resolved"}
            last = max((s for s, _, o in pod.triples if o == CASCADE.Before), key=lambda each: int(each.rsplit("-", 1)[1]))
            pod.add((URIRef("urn:x:retraction"), PROV.invalidated, last))
            assert set(entry(pod).values()) == {"b resolved"}

        def test_follows_a_chain_through_a_member_that_changed(self):
            """takes all three from the last of a chain, where the one in the middle changed to another state between the two judgments"""
            for order in permutations([self.RESOLVED, self.ACTIVE, of("c active", "2026-03-02", changed="2026-03-01")]):
                pod = imported_one_by_one(*order)
                states_placed_before(pod, "a resolved", "b active")
                pod.import_(of("b resolved", "2026-08-01", changed="2026-05-20"))
                states_placed_before(pod, "b resolved", "c active")
                assert set(entry(pod).values()) == {"c active"}, order
            assert set(entry(pod, "rdflib").values()) == {"c active"}

        def test_ends_once_they_enter_the_state_after_it(self):
            """takes all three from the member placed first once the person enters its state after they judged it"""
            pod = imported_one_by_one(self.RESOLVED, self.ACTIVE)
            pod.turn_to("a")
            pod.enters("a resolved", "2026-06-01")
            states_placed_before(pod, "a resolved", "b active")
            assert set(entry(pod).values()) == {"b active"}
            pod.enters("a resolved", "2026-07-01")
            assert set(entry(pod).values()) == set(entry(pod, "rdflib").values()) == {"a resolved"}

        @pytest.mark.parametrize("dated, undated", [("b", "a"), ("a", "b")], ids=["a second", "a first"])
        def test_takes_the_least_name_where_no_sighting_is_left(self, dated, undated):
            """takes all three from the record whose name sorts first where none of their sightings is left to order them by, as in a pod whose writer put a change time beside the day a file was brought in"""
            documents = [of(f"{dated} active", "2026-02-01"), of(f"{dated} resolved", changed="2026-03-10"), of(f"{undated} active", changed="2026-03-11")]
            for order in permutations(documents):
                pod = imported_one_by_one(*order)
                rests_on_its_import(pod, f"{undated} active")
                expected = "a active" if undated == "a" else "a resolved"
                assert entry(pod) == {"lead": expected, "status": expected, "onset": expected}, order
            assert entry(pod, "rdflib") == {"lead": expected, "status": expected, "onset": expected}

        @pytest.mark.parametrize("earlier, later", [("a", "b"), ("b", "a")])
        def test_lets_no_earlier_change_put_a_later_one_out(self, earlier, later):
            """takes all three from the record changed last though its time rests on the day its file was brought in, since the other's earlier change is out before the kinds of date are compared"""
            for order in permutations([of(f"{earlier} active", changed="2026-03-10"), of(f"{later} resolved", changed="2026-03-11")]):
                pod = imported_one_by_one(*order)
                rests_on_its_import(pod, f"{later} resolved")
                assert set(entry(pod).values()) == set(entry(pod, "rdflib").values()) == {f"{later} resolved"}, order

        def test_lets_no_earlier_change_leave_a_record_without_a_state(self):
            """keeps a record's state changed last, though its time rests on the day its file was brought in, over one its source changed earlier"""
            for order in permutations([of("a active", changed="2026-03-10"), of("a resolved", changed="2026-03-11")]):
                pod = imported_one_by_one(*order)
                pod.turn_to("a")
                rests_on_its_import(pod, "a resolved")
                assert pod.reads() == pod.reads("rdflib") == "a resolved", order

        @pytest.mark.parametrize("day, expected", [("2026-06-14", "b active"), ("2026-06-16", "a resolved")])
        def test_compares_a_change_with_when_the_person_entered_the_other_state(self, day, expected):
            """takes the status from the member the person entered until the other's state changed after they did"""
            pod = imported_one_by_one(self.RESOLVED, self.ACTIVE)
            pod.turn_to("b")
            pod.enters("b active", "2026-06-15")
            pod.now = datetime(2026, 6, 20, 9, tzinfo=timezone.utc)
            states_placed_before(pod, "a resolved", "b active")
            pod.import_(of("a resolved", "2026-06-30", changed=day))
            assert entry(pod)["status"] == entry(pod, "rdflib")["status"] == expected

        def test_holds_where_the_judgments_clock_was_behind_the_imports(self):
            """takes all three from the member placed last where the judgment's clock was behind the imports of both"""
            pod = imported_one_by_one(self.RESOLVED, self.ACTIVE)
            states_placed_before(pod, "a resolved", "b active", at="2026-05-01")
            assert set(entry(pod).values()) == set(entry(pod, "rdflib").values()) == {"b active"}

        @pytest.mark.parametrize("said, expected", [("2026-05-20", "b active"), ("2026-05-05", "a resolved")])
        def test_goes_by_the_documents_dates_where_it_was_put_in_after_it_was_said(self, said, expected):
            """takes all three from the member placed last, put in as said before the imports of both, unless the other's source gave its state again after that"""
            pod = imported_one_by_one(of("a resolved", "2026-02-11", changed="2026-02-10"), of("a resolved", "2026-05-11", changed="2026-05-10"), self.ACTIVE)
            states_placed_before(pod, "a resolved", "b active", at=said, put_in=True)
            assert set(entry(pod).values()) == set(entry(pod, "rdflib").values()) == {expected}

    class TestGivenRandomDocumentsBeforeAndAfterABefore:
        """given random documents of two joined records, imported before and after a person places one's state before the other's"""

        @pytest.mark.parametrize("seed", range(40))
        def test_shows_what_the_rule_says_in_every_order(self, seed):
            """shows what the rule, written out below, gives, whatever order the documents are imported in"""
            story = PlacedStory(random.Random(seed))
            for early in permutations(story.early):
                for late in permutations(story.late):
                    assert entry(story.told(early, late)) == story.expected(), (story, early, late)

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
        return self.picks(seen)

    def picks(self, seen, out=None):
        """What the entry's lead, status and onset date are read from. `out` gives way wherever another record can be read."""
        left = {name: self.standing([each for each in seen if each.says.split()[0] == name]) for name in self.records}
        left = {name: each for name, each in left.items() if each}
        now = {name: self.newest(each) for name, each in left.items()}
        entered = {name for name, says in now.items() if any(each.entered and each.says == says for each in left[name])}

        def shown(members):
            members = [name for name in members if name != out] or members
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


class PlacedStory(Story):
    """Documents of two joined records, "a" and "b", imported before and after a person places the state one of them is in
    before the other's, whichever the dates put first."""

    def __init__(self, rng):
        self.rng, self.records, self.action = rng, "ab", "before"
        self.early = [self.document("a"), self.document("b"), self.document(rng.choice("ab"))]
        self.now = {name: self.newest(self.standing(self.given(self.early, name))) for name in "ab"}
        self.first, self.other = rng.sample("ab", 2)
        self.late = [self.document(self.first, says=self.now[self.first]), self.document(rng.choice((self.first, self.first, self.other)))]
        self.named = rng.choice((0, -1))

    def __repr__(self):
        return f"{self.now[self.first]!r} before {self.now[self.other]!r}, early {self.early}, late {self.late}, named {self.named}"

    def document(self, name, late=False, says=None):
        day = self.day(self.rng.randint(1, 12))
        changed = {"changed": min(day, self.day(self.rng.randint(1, 12)))} if self.rng.random() < .7 else {}
        return Document(says or f"{name} {self.rng.choice(('active', 'resolved', 'resolved again'))}", of=name,
                        **{self.rng.choice(("made", "made", "gathered", "received")): day}, **changed)

    def given(self, documents, name):
        return [self.seen(each, None) for each in documents if each.of == name]

    def told(self, early, late):
        pod = imported_one_by_one(*early)
        states_placed_before(pod, self.now[self.first], self.now[self.other], self.named)
        for each in late:
            pod.import_(each)
        return pod

    def expected(self):
        """The rule. The state placed first gives way while its record is in it, whatever becomes of the other's, but where a
        document since says it changed later than all that was known of either."""
        known = [max((each.changed for each in of if each.changed), default=max(each.when for each in of))
                 for of in ([each for each in self.given(self.early, name) if each.says == self.now[name]] for name in "ab")]
        every = [*self.early, *self.late]
        changed = any(each.changed and each.changed > max(known) for each in self.given(self.late, self.first)
                      if each.says == self.now[self.first])
        as_it_was = self.newest(self.standing(self.given(every, self.first))) == self.now[self.first]
        return self.picks([*self.given(every, "a"), *self.given(every, "b")], out=self.first if as_it_was and not changed else None)


class JudgedStory(Story):
    """Documents of one record imported before and after a person judges a state of it: every date is of any month, so that a
    document brought in after the judgment may be older than it."""

    def __init__(self, rng):
        self.rng, self.records, self.action = rng, "a", rng.choice(("erroneous", "before"))
        judged, self.other = rng.sample(("a active", "a resolved"), 2)
        self.about = Document(judged, of="a")
        self.early = [self.document("a", says=says) for says in (judged, self.other, rng.choice((judged, judged, self.other)))]
        self.late = [self.document("a", says=says) for says in (judged, rng.choice((judged, self.other)))]

    def document(self, name, late=False, says=None):
        day = self.day(self.rng.randint(1, 12))
        changed = {"changed": min(day, self.day(self.rng.randint(1, 12)))} if self.rng.random() < .5 else {}
        kind = self.rng.choice(("made", "made", "made", "gathered", "received", "pulled"))
        return pull(says, day, of=name, **changed) if kind == "pulled" else Document(says, of=name, **{kind: day}, **changed)

    def rule(self, early, late):
        """The state shown, and whether the review asks about the judged one: None where the state counts again."""
        seen = [self.seen(each, place) for place, each in enumerate([*early, *late])]
        judged, others = ([each for each in seen if (each.says == self.about.says) == about] for about in (True, False))
        held, given = ([each for each in judged if (each in seen[:len(early)]) == early_one] for early_one in (True, False))
        said = [max((each.changed for each in of if each.changed), default=max(each.when for each in of))
                for of in (held, [each for each in others if each in seen[:len(early)]])]
        changed = [each for each in given if each.changed and each.changed > said[0]]
        restarted = [each for each in changed if each.changed > said[1]]
        if self.action == "before" and restarted:
            return self.newest(self.standing(others + restarted + [each for each in judged if not each.changed])), None
        left = self.standing(others + judged)
        wins = any(each in left and each.when == max(one.when for one in left) for each in given)
        pulls = [each for each in seen if each.pull is not None]
        repeats = [each for before, each in zip([None, *pulls], pulls) if before is None or before.says == each.says]
        news = changed if self.action == "erroneous" else [each for each in given if each in changed or not each.changed and each not in repeats]
        return self.newest(self.standing(others)), wins and bool(news)


class WithdrawnStory(Story):
    """Documents of one record, some of which say its source withdrew it, and nothing a person says. Some are live pulls, of
    records with a change time and of dated documents too, and some answer with the bytes of another."""

    def __init__(self, rng):
        self.rng, self.records, self.action = rng, "a", "nothing"
        self.early = [self.document("a", says=says) for says in
                      ("withdrawn", *(rng.choice(("active", "resolved", "withdrawn", "withdrawn again")) for _ in range(3)))]
        again = [at for at, each in enumerate(self.early) if each.server]
        if again and rng.random() < .6:
            first = self.early[again[0]] = replace(self.early[again[0]], kept_as="one")
            self.early[3 if again[0] < 3 else 2] = replace(first, pulled=self.day(rng.randint(1, 12)))

    def document(self, name, late=False, says=None):
        rng, day = self.rng, self.day(self.rng.randint(1, 12))
        kind = rng.choice(("received", "received", "made") if says.startswith("withdrawn") else ("made", "gathered", "received", "pulled", "pulled", "pulled"))
        changed = {"changed": min(day, self.day(rng.randint(1, 3 if kind == "pulled" else 12)))} if kind != "received" and rng.random() < (.8 if kind == "pulled" else .3) else {}
        made = {"made": min(day, self.day(rng.randint(1, 12)))} if kind == "pulled" and rng.random() < .2 else {}
        return pull(says, day, **changed, **made) if kind == "pulled" else Document(says, **{kind: day}, **changed)

    def rule(self, order):
        """A withdrawal known from undated files alone stands but against a state shown to be newer than its first file: by a
        date, or by a live pull done since, which the pod keeps where it says more than the pod held."""
        return self.told(order)[0]

    def told(self, order):
        """That state, and the first day a withdrawal known from undated files alone came in, where it is that one."""
        seen, live, kept, changes = [], {}, set(), set()
        for place, each in enumerate(order):
            now, since = self.told(order[:place]) if place else (None, None)
            says_more = since is not None and now != each.says and not any(answered > since for answered in live.get(each.says, ()))
            answers = each.server and not each.made
            if each.kept_as in kept:
                if answers and (not each.changed or says_more):
                    live.setdefault(each.says, []).append(time(each.pulled).toPython())
                    if not each.changed:
                        seen.append((each, self.seen(each, place)))
                continue
            kept |= {each.kept_as} - {None}
            if answers and (not each.changed or (each.says, each.changed) not in changes or says_more):
                live.setdefault(each.says, []).append(time(each.pulled).toPython())
            if each.changed and not each.made:
                changes.add((each.says, each.changed))
            seen.append((each, self.seen(each, place)))
        undated = {}
        for each, sighting in seen:
            if each.says.startswith("withdrawn"):
                undated.setdefault(each.says, []).append(sighting)
        undated = {says: min(each.when for each in of) for says, of in undated.items() if all(each.level == 3 for each in of)}
        if undated:
            came = max(undated.values())
            newer = {each.says for each, sighting in seen if sighting.changed and sighting.changed > came
                     or sighting.level < 3 and sighting.when - timedelta(hours=26 if each.made else 0) > came
                     or any(answered > came for answered in live.get(each.says, ()))}
            seen = [(each, sighting) for each, sighting in seen if each.says in newer or each.says in undated]
        state = self.newest(self.standing([sighting for _, sighting in seen]))
        return state, undated.get(state)


class TestWhatAJudgmentLeavesInEveryOrder:
    """What a person's judgment of a state leaves, and what the review asks · runtime/currency.feature C2, C5"""

    class TestGivenRandomDocumentsBeforeAndAfterIt:
        """given random documents of one record, imported in every order before and after the judgment"""

        @pytest.mark.parametrize("seed", range(40))
        def test_shows_and_asks_what_the_rule_says_in_every_order(self, seed):
            """shows the state, and lists the judged one, as the rule written out above does"""
            story = JudgedStory(random.Random(seed))
            for early in permutations(story.early):
                for late in permutations(story.late):
                    pod, (shown, asks) = story.told(early, late), story.rule(early, late)
                    assert pod.reads() == shown, (story, early, late)
                    if asks is not None:
                        assert (("no-basis", story.about.says) in pod.review()) == asks, (story, early, late)


class AnyStory:
    """Documents of one or two records, of every kind, before and after what a person says of them at one point."""

    SAID = ("nothing", "before", "before", "before", "erroneous", "enters", "before, then enters", "enters, then before")

    def __init__(self, rng, said=None):
        self.rng, self.said = rng, said or rng.choice(self.SAID)
        self.early = [self.document("a active"), self.document("a stopped"), *(self.document() for _ in range(rng.choice((0, 1, 1))))]
        self.late = [self.document() for _ in range(rng.choice((1, 2, 2)))]
        self.wrong_clocks = [each for each in (*self.early, *self.late) if rng.random() < .3]

    def __repr__(self):
        return f"{self.said}, early {self.early}, late {self.late}, wrong clocks {self.wrong_clocks}"

    def day(self):
        return f"2026-{self.rng.randint(1, 12):02}-{self.rng.randint(1, 28):02}"

    def document(self, says=None):
        """No file without any date: one is dated by its import, so by the order."""
        rng, day = self.rng, self.day()
        says = says or rng.choice(("a active", "a active", "a stopped", "a stopped", "b active"))
        changed = {"changed": min(day, self.day())} if rng.random() < .45 else {}
        kind = rng.choice(("made", "made", "made", "gathered", "received", "pulled", "pulled", "pulled", "answered"))
        if kind in ("pulled", "answered"):
            return pull(says, day, server=f"https://{rng.choice('aab')}.example/fhir", of=says[0], **changed,
                        **({"answered": day} if kind == "answered" else {}))
        return Document(says, of=says[0], **{kind: day}, **changed)

    @staticmethod
    def orders(documents):
        """Every order that leaves the pulls of each server as they were: a source is taken at its last word."""
        for order in permutations(documents):
            pulls = [each for each in order if each.server]
            if sorted(pulls, key=lambda each: each.server) == sorted((each for each in documents if each.server), key=lambda each: each.server):
                yield order

    def told(self, early, late):
        pod, acts = Pod(), []
        acts += [(each, pod.import_(each)) for each in early]
        pod.turn_to("a")
        for said in self.said.split(", then "):
            if said == "before":
                pod.placed_before("a active", "a stopped")
            elif said == "erroneous":
                pod.judged(CASCADE.Erroneous, *pod.saying("a active"))
            elif said == "enters":
                pod.enters("a stopped", f"{pod.now + timedelta(minutes=30):%Y-%m-%dT%H:%M:%SZ}")
            pod.now += timedelta(hours=2)
        acts += [(each, pod.import_(each)) for each in late]
        for each, act in acts:
            if each in self.wrong_clocks:
                pod.judged(CASCADE.ClockDiscounted, act)
        pod.turn_to("a")
        return pod

    def an_old_document(self):
        """One of the state placed first, each of whose dates is before the other state is known to have changed, or else to be so."""
        stops = [each for each in self.early if each.says == "a stopped"]
        stop = max((each.changed for each in stops if each.changed), default=None) or max(
            each.made or each.answered or each.gathered or each.pulled or each.received for each in stops)
        day, before = sorted((self.day_before(stop), self.day_before(stop)), reverse=True)
        kind = self.rng.choice(("made", "made", "gathered", "received", "nothing else"))
        return Document("a active", of="a", **({} if kind == "nothing else" else {kind: day}),
                        **({"changed": before} if kind == "nothing else" or self.rng.random() < .7 else {}))

    def day_before(self, day):
        return f"{datetime.fromisoformat(day) - timedelta(days=self.rng.randint(1, 60)):%Y-%m-%d}"


class TestWhatNoOrderAndNoOldDocumentChanges:
    """What holds of any documents, whatever the rule's steps · PRINCIPLES.md, Dates; runtime/currency.feature C2, C5, C6"""

    class TestGivenRandomDocumentsOfEveryKind:
        """given random documents of every kind, some on a clock a person discounted"""

        @pytest.mark.parametrize("seed", range(60))
        def test_reads_shows_and_asks_the_same_in_every_order(self, seed):
            """reads, shows and asks the same in every order of the documents before what the person says, and of those after"""
            story = AnyStory(random.Random(seed))
            if story.said == "nothing":
                story.early, story.late = [*story.early, *story.late], []
            told = {}
            for early in list(story.orders(story.early))[:12]:
                for late in story.orders(story.late):
                    pod = story.told(early, late)
                    told.setdefault((pod.reads(), tuple(sorted(entry(pod).items())), str(pod.review())), (early, late))
            assert len(told) == 1, (story, told)

        @pytest.mark.parametrize("seed", range(60))
        def test_reads_the_same_with_a_document_older_than_the_stop(self, seed):
            """reads the same whether or not a document older than the stop gives the state the person placed first. Left out is one the
            pod held at the judgment with the state's only change time: what changed since is then read from that, no longer from when
            the state was last observed"""
            story = AnyStory(random.Random(seed), said="before")
            old, reads = story.an_old_document(), story.told(story.early, story.late).reads()
            held = not old.changed or any(each.changed for each in story.early if each.says == old.says)
            for early, late in [*(([*story.early[:at], old, *story.early[at:]], story.late) for at in range(len(story.early) + 1) if held),
                                *((story.early, [*story.late[:at], old, *story.late[at:]]) for at in range(len(story.late) + 1))]:
                assert story.told(early, late).reads() == reads, (story, old, early, late)


WITHDRAWN = {
    "neither with a date": ("withdrawn", [file("withdrawn"), file("active")]),
    "the withdrawal with no date, the older file with one": ("withdrawn", [file("withdrawn"), file("active", "2026-05-01")]),
    "the withdrawal with no date, the older file with a change time": ("withdrawn", [
        file("withdrawn"), file("active", changed="2026-05-01")]),
    "the withdrawal with no date, two older states with one": ("withdrawn", [
        file("withdrawn"), file("active", "2026-04-01"), file("resolved", "2026-05-01")]),
    "the withdrawal with no date, an older pull with none": ("withdrawn", [file("withdrawn"), pull("active", "2026-05-01")]),
    "the withdrawal with no date, the older file in an older withdrawal's words too": ("withdrawn", [
        file("withdrawn"), file("withdrawn by mistake", "2026-05-02"), file("active", "2026-05-01")]),
    "the withdrawal with a date, the older file with none": ("withdrawn", [file("withdrawn", "2026-05-01"), file("active")]),
    "both with a date": ("withdrawn", [file("withdrawn", "2026-05-01"), file("active", "2026-04-01")]),
    "reinstated by a dated document": ("active", [file("withdrawn", "2026-04-01"), file("active", "2026-05-01")]),
    "reinstated by a dated document, the withdrawal given again with no date": ("active", [
        file("withdrawn", "2026-04-01"), file("active", "2026-05-01"), file("withdrawn")]),
    "a document made after the withdrawal's file came in": ("active", [file("withdrawn"), file("active", "2026-07-01")]),
    "a change after the withdrawal's file came in": ("active", [file("withdrawn"), file("active", changed="2026-07-01")]),
    "a pull done after the withdrawal's file came in": ("active", [file("withdrawn"), pull("active", "2026-07-01")]),
    "a pull done after the withdrawal's file came in, of a record last changed before": ("active", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", changed="2026-01-10")]),
    "a pull done before the withdrawal's file came in, of a record with a change time": ("withdrawn", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-04-05", changed="2026-01-10")]),
    "a pull done after the withdrawal's file came in, of a document made before": ("withdrawn", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", made="2026-04-01")]),
    "a pull done after the withdrawal's file came in, of a document made before and a record with a change time": ("withdrawn", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", made="2026-04-01", changed="2026-01-10")]),
    "a pull done after the withdrawal's file came in, of a document made after": ("active", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", made="2026-06-04")]),
    "a pull done after the withdrawal's file came in, that says when its source answered": ("active", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", answered="2026-06-04", changed="2026-01-10")]),
    "a pull done after the withdrawal's file came in, whose source answered as of a time before": ("withdrawn", [
        file("withdrawn", received="2026-05-01"), pull("active", "2026-06-05", answered="2026-04-04", changed="2026-01-10")]),
    "a file whose source answered after the withdrawal's file came in, of a record last changed before": ("active", [
        file("withdrawn", received="2026-05-01"), file("active", answered="2026-06-04", changed="2026-01-10")]),
    "files whose source answered before the withdrawal's file came in and after, of a record last changed before": ("active", [
        file("active", answered="2026-04-04", changed="2026-01-10"), file("withdrawn", received="2026-05-01"),
        file("active", answered="2026-06-04", changed="2026-01-10")]),
    "a file whose source answered before the withdrawal's file came in, of a record last changed before": ("withdrawn", [
        file("withdrawn", received="2026-05-01"), file("active", answered="2026-04-04", changed="2026-01-10")]),
    "a pull done between two files of the withdrawal, of a record last changed before": ("active", [
        file("withdrawn", received="2026-01-10"), pull("active", "2026-02-10", changed="2025-12-01"), file("withdrawn", received="2026-03-10")]),
    "a pull done after the withdrawal's file came in, and an older document": ("active", [
        file("withdrawn"), pull("active", "2026-07-01"), file("active", "2026-04-01")]),
    "a pull done between two files of the withdrawal": ("active", [
        file("withdrawn", received="2026-01-10"), pull("active", "2026-02-10"), file("withdrawn", received="2026-03-10")]),
    "a pull done between files of two withdrawals in other words": ("withdrawn again", [
        file("withdrawn", received="2026-01-10"), pull("active", "2026-02-10"), file("withdrawn again", received="2026-03-10")]),
    "the withdrawal received on a day, a document made the day before": ("withdrawn", [
        file("withdrawn", received="2026-03-10"), file("active", "2026-03-09")]),
    "a document of the day, which may be made before the withdrawal was received": ("withdrawn", [
        file("withdrawn", received="2026-03-10T06:00:00Z"), file("active", "2026-03-10")]),
    "a time with no zone, which may be before the withdrawal was received": ("withdrawn", [
        file("withdrawn", received="2026-03-10T06:00:00Z"), file("active", "2026-03-10T12:00:00")]),
    "a time with a zone, after the withdrawal was received": ("active", [
        file("withdrawn", received="2026-03-10T06:00:00Z"), file("active", "2026-03-10T12:00:00Z")]),
    "a document of the month, which may be made before the withdrawal was received": ("withdrawn", [
        file("withdrawn", received="2026-02-28T12:00:00Z"), file("active", "2026-03")]),
    "a document of the next day, in any zone made after the withdrawal was received": ("active", [
        file("withdrawn", received="2026-03-10T06:00:00Z"), file("active", "2026-03-11")]),
}
WITHDRAWN_ORDERS = [pytest.param(expected, order, id=f"{name}, order {number}")
                    for name, (expected, documents) in WITHDRAWN.items()
                    for number, order in enumerate(permutations(documents), 1)]


class TestAStateItsSourceWithdrew:
    """Whether a record its source entered in error reads so · runtime/currency.feature C2, C5"""

    class TestGivenTheWithdrawalAndOtherStatesImportedInAnyOrder:
        """given the withdrawal and other states of the record, imported in any order"""

        @pytest.mark.parametrize("expected, order", WITHDRAWN_ORDERS)
        def test_reads_withdrawn_unless_another_state_is_provably_newer(self, expected, order):
            """reads withdrawn unless another state is provably newer, each imported on its own"""
            assert imported_one_by_one(*order).reads() == expected

        @pytest.mark.parametrize("expected, order", [each for each in WITHDRAWN_ORDERS if each.id.endswith("order 1")])
        def test_reads_the_same_on_rdflib(self, expected, order):
            """reads the same on rdflib"""
            assert imported_one_by_one(*order).reads("rdflib") == expected

        @pytest.mark.parametrize("older, listed", [
            (file("active"), True), (file("active", "2026-05-01"), True), (pull("active", "2026-05-01"), True),
            (file("active", "2026-07-01"), False), (pull("active", "2026-07-01", changed="2026-01-10"), False),
            (pull("active", "2026-05-01", changed="2026-01-10"), True), (pull("active", "2026-07-01", made="2026-05-01"), True)])
        def test_lists_what_no_date_settled(self, older, listed):
            """lists the withdrawn state beside the one it set aside, in both orders, and not one a later date settled"""
            for order in permutations((file("withdrawn"), older)):
                assert imported_one_by_one(*order).review() == (
                    [("no-basis", "active"), ("no-basis", "withdrawn")] if listed else []), order

        def test_lists_the_later_of_two_pulls_it_set_aside(self):
            """lists, of two pulls of one source it set aside, the later alone"""
            pod = imported_one_by_one(pull("active", "2026-05-01"), pull("resolved", "2026-05-02"), file("withdrawn"))
            assert pod.review() == [("no-basis", "resolved"), ("no-basis", "withdrawn")]

        def test_lists_a_pull_it_set_aside_beside_a_later_source(self):
            """lists a pull it set aside beside the state a later pull of another source gives, as it would with no withdrawal"""
            pod = imported_one_by_one(pull("resolved", "2026-05-01", server="https://b.example/fhir"), file("withdrawn"),
                                      pull("active", "2026-07-01"))
            assert pod.reads() == "active"
            assert ("no-basis", "resolved") in pod.review()

        @pytest.mark.parametrize("stamp", [{}, {"changed": "2026-01-10"}], ids=["no change time", "a change time"])
        def test_lists_a_withdrawal_given_again_after_the_date_it_gave_way_to(self, stamp):
            """lists the withdrawal a second undated file gives after the pull it gave way to, in every order, and not the first alone"""
            first, between = file("withdrawn", received="2026-01-10"), pull("active", "2026-02-10", **{k: "2025-12-01" for k in stamp})
            for order in permutations((first, between, file("withdrawn", received="2026-03-10"))):
                pod = imported_one_by_one(*order)
                assert (pod.reads(), pod.review()) == ("active", [("no-basis", "active"), ("no-basis", "withdrawn")]), order
            for order in permutations((first, between)):
                assert imported_one_by_one(*order).review() == [], order

        def test_lists_it_no_more_once_a_later_pull_gives_the_other_state(self):
            """lists it no more once a pull after the second file gives the other state again"""
            pod = imported_one_by_one(file("withdrawn", received="2026-01-10"), pull("active", "2026-02-10"),
                                      file("withdrawn", received="2026-03-10"), pull("active", "2026-04-10"))
            assert (pod.reads(), pod.review()) == ("active", [])

    class TestGivenALivePullThatRepeatsAStateFromBeforeTheWithdrawal:
        """given a live pull, after the withdrawal, of a state with a change time that was pulled before it too"""

        @pytest.mark.parametrize("bytes_", [None, "one"], ids=["in other bytes", "in the same bytes"])
        def test_reads_what_the_source_gives_now(self, bytes_):
            """reads what the source gives now, once it was pulled again, and withdrawn until then"""
            pulled = [pull("active", day, changed="2026-01-10", kept_as=bytes_) for day in ("2026-04-01", "2026-06-05", "2026-06-06")]
            withdrawal = file("withdrawn", received="2026-05-01")
            assert imported_one_by_one(pulled[0], withdrawal).reads() == "withdrawn"
            for engine in ENGINES:
                assert imported_one_by_one(pulled[0], withdrawal, *pulled[1:]).reads(engine) == "active"

        def test_writes_nothing_more_while_the_state_is_current(self):
            """writes nothing for the repeat where the state is already the record's current one"""
            pod = imported_one_by_one(pull("active", "2026-04-01", changed="2026-01-10"), pull("active", "2026-06-05", changed="2026-01-10"))
            assert not [p for _, p, _ in pod.triples if p == CASCADE.repeatsState]

        @pytest.mark.parametrize("others, placed, written", [
            pytest.param([file("resolved", "2026-06-01")], None, 0, id="a dated state is current"),
            pytest.param([file("withdrawn", "2026-06-01")], None, 0, id="a dated withdrawal is current"),
            pytest.param([file("withdrawn")], None, 1, id="an undated withdrawal is current"),
            pytest.param([file("withdrawn")], ("active", "withdrawn"), 1, id="an undated withdrawal the person placed last is current")])
        @pytest.mark.parametrize("bytes_", [None, "one"], ids=["in other bytes", "in the same bytes"])
        def test_writes_the_repeat_once_and_only_over_an_undated_withdrawal(self, bytes_, others, placed, written):
            """writes the repeat once, and only where a withdrawal known from files with no date is the record's current state"""
            pod = imported_one_by_one(pull("active", "2026-05-01", changed="2026-01-10", kept_as=bytes_), *others)
            if placed:
                pod.placed_before(*placed)
            for day in ("2026-07-01", "2026-07-02", "2026-07-03"):
                pod.import_(pull("active", day, changed="2026-01-10", kept_as=bytes_))
            assert sum(p in (CASCADE.repeatsState, CASCADE.retrievedAgainOn) for _, p, _ in pod.triples) == written

    class TestGivenAWithdrawalOnAClockThePersonDiscounted:
        """given the withdrawal's import on a clock the person discounted"""

        def test_reads_withdrawn_whatever_the_others_date(self):
            """reads withdrawn: nothing shows another state to be newer"""
            pod = Pod()
            act = pod.import_(file("withdrawn"))
            pod.import_(file("active", "2026-07-01"))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == pod.reads("rdflib") == "withdrawn"

        @pytest.mark.parametrize("wrong", ["withdrawn", "active"])
        @pytest.mark.parametrize("changed", [None, "2026-01-10"])
        def test_reads_what_a_live_pull_imported_after_it_gives(self, changed, wrong):
            """reads what a live pull imported after the withdrawal gives, whichever of the two clocks is discounted, and
            withdrawn where the pull was imported before"""
            withdrawal, pulled = file("withdrawn"), pull("active", "2026-07-01", changed=changed)
            for order, expected in (((withdrawal, pulled), "active"), ((pulled, withdrawal), "withdrawn")):
                pod = Pod()
                acts = {each.says: pod.import_(each) for each in order}
                pod.judged(CASCADE.ClockDiscounted, acts[wrong])
                assert pod.reads() == pod.reads("rdflib") == expected, order

        def test_reads_withdrawn_over_a_later_pull_of_an_older_document(self):
            """reads withdrawn beside a later pull whose document says it was made at a date: no date beats the withdrawal"""
            pod = Pod()
            act = pod.import_(file("withdrawn"))
            pod.import_(pull("active", "2026-07-01", made="2026-05-01"))
            pod.judged(CASCADE.ClockDiscounted, act)
            assert pod.reads() == pod.reads("rdflib") == "withdrawn"

    class TestGivenWhatThePersonSays:
        """given what the person says of the record"""

        def test_reads_what_they_entered(self):
            """reads the state the person entered, before the withdrawal's file came in or after"""
            for day in ("2026-05-01", "2026-07-01"):
                pod = imported_one_by_one(file("withdrawn"), file("active"))
                pod.enters("active", day)
                assert pod.reads() == "active", day

        @pytest.mark.parametrize("say", [
            lambda pod: pod.judged(CASCADE.Erroneous, *pod.saying("withdrawn")),
            lambda pod: pod.placed_before("withdrawn", "active")], ids=["Erroneous", "Before"])
        def test_reads_the_other_state_once_they_judge_the_withdrawal(self, say):
            """reads the other state once the person calls the withdrawal wrong, or places it earlier"""
            pod = imported_one_by_one(file("withdrawn"), file("active", "2026-05-01"))
            say(pod)
            assert pod.reads() == pod.reads("rdflib") == "active"

        @pytest.mark.parametrize("other", [file("active", "2026-05-01"), pull("active", "2026-06-20", changed="2026-01-10"), pull("active", "2026-06-20")],
                                 ids=["dated", "pulled with a change time", "pulled with none"])
        def test_asks_where_a_file_with_no_date_gives_the_withdrawal_again(self, other):
            """reads the state they placed after the withdrawal, and asks once a new undated file gives it again, until they answer"""
            pod = imported_one_by_one(file("withdrawn"), other)
            pod.placed_before("withdrawn", "active")
            assert (pod.reads(), pod.review()) == ("active", [])
            pod.now = datetime(2026, 7, 1, 9, tzinfo=timezone.utc)
            pod.import_(file("withdrawn"))
            assert (pod.reads(), pod.review()) == ("active", [("no-basis", "active"), ("no-basis", "withdrawn")])
            pod.placed_before("withdrawn", "active")
            assert (pod.reads(), pod.review()) == ("active", [])

        @pytest.mark.parametrize("first, again", [
            pytest.param(file("active", "2026-05-01", changed="2026-01-10"), {"changed": "2026-01-10"}, id="a change time"),
            pytest.param(pull("active", "2026-05-01", changed="2026-01-10"), {"changed": "2026-01-10"}, id="a change time, pulled before"),
            pytest.param(pull("active", "2026-05-01", changed="2026-01-10", kept_as="one"), {"changed": "2026-01-10", "kept_as": "one"}, id="a change time, in the same bytes"),
            pytest.param(file("active", "2026-05-01"), {"changed": "2026-01-10"}, id="a change time the first did not give"),
            pytest.param(pull("active", "2026-05-01"), {}, id="no change time"),
            pytest.param(file("active"), {}, id="no change time, after a file with no date"),
            pytest.param(pull("active", "2026-05-01", kept_as="one"), {"kept_as": "one"}, id="no change time, in the same bytes"),
            pytest.param(pull("active", "2026-05-01"), {"answered": "2026-06-20"}, id="an answer as of a time")])
        def test_asks_once_where_a_live_pull_gives_the_state_they_placed_before_the_withdrawal(self, first, again):
            """reads withdrawn as they said, asks once a live pull after it gives the other state, and no more once they answer again"""
            pod = imported_one_by_one(first, file("withdrawn"))
            pod.placed_before("active", "withdrawn")
            assert (pod.reads(), pod.review()) == ("withdrawn", [])
            asked = ("withdrawn", [("no-basis", "active"), ("no-basis", "withdrawn")])
            pod.import_(pull("active", "2026-06-20", **again))
            assert (pod.reads(), pod.review()) == (pod.reads("rdflib"), pod.review("rdflib")) == asked
            pod.import_(pull("active", "2026-06-21", **again))
            assert (pod.reads(), pod.review()) == asked
            pod.placed_before("active", "withdrawn")
            assert (pod.reads(), pod.review()) == ("withdrawn", [])
            pod.import_(pull("active", "2026-07-20", **again))
            assert (pod.reads(), pod.review()) == ("withdrawn", [])

        def test_asks_where_a_live_pulls_document_was_made_after_the_withdrawal(self):
            """asks where the live pull's document says it was made after the withdrawal came in, and not where before"""
            for made, listed in (("2026-06-20", True), ("2026-05-20", False)):
                pod = imported_one_by_one(file("active", "2026-05-01", changed="2026-01-10"), file("withdrawn"))
                pod.placed_before("active", "withdrawn")
                pod.import_(pull("active", "2026-06-20", made=made, changed="2026-01-10"))
                assert (pod.reads(), bool(pod.review())) == ("withdrawn", listed), made

        @pytest.mark.parametrize("stamp", [{}, {"changed": "2026-01-10"}], ids=["no change time", "a change time"])
        def test_does_not_ask_where_the_live_pull_was_done_before_the_withdrawal(self, stamp):
            """asks nothing where the live pull was done before the withdrawal came in, though imported after they answered"""
            pod = imported_one_by_one(file("active", "2026-04-01"), file("withdrawn", received="2026-05-01"))
            pod.placed_before("active", "withdrawn")
            pod.import_(pull("active", "2026-04-20", **stamp))
            assert (pod.reads(), pod.review()) == ("withdrawn", [])

        @pytest.mark.parametrize("stamp", [{}, {"changed": "2026-01-10"}], ids=["no change time", "a change time"])
        def test_asks_where_the_withdrawals_clock_is_discounted(self, stamp):
            """asks where the withdrawal's clock is discounted and the live pull was imported after it, until they answer"""
            pod = imported_one_by_one(file("active", "2026-04-01"))
            pod.judged(CASCADE.ClockDiscounted, pod.import_(file("withdrawn")))
            pod.placed_before("active", "withdrawn")
            assert (pod.reads(), pod.review()) == ("withdrawn", [])
            pod.import_(pull("active", "2026-04-20", **stamp))
            assert (pod.reads(), pod.review()) == (pod.reads("rdflib"), pod.review("rdflib")) == (
                "withdrawn", [("no-basis", "active"), ("no-basis", "withdrawn")])
            pod.placed_before("active", "withdrawn")
            assert (pod.reads(), pod.review()) == ("withdrawn", [])

        def test_does_not_ask_where_a_pull_since_gives_the_other_state(self):
            """asks nothing where a live pull after that file gives the state they chose"""
            pod = imported_one_by_one(file("withdrawn"), file("active", "2026-05-01"))
            pod.placed_before("withdrawn", "active")
            pod.import_(file("withdrawn"))
            pod.import_(pull("active", "2026-07-01", changed="2026-06-30"))
            assert (pod.reads(), pod.review()) == ("active", [])

    class TestGivenEveryWayASourceSaysSo:
        """given every way a source says that a record was entered in error"""

        STATEMENTS = [(each, kind) for each in terms().subjects(SKOS.inScheme, CASCADE.NegativeStatements)
                      if str(terms().value(each, CASCADE.negativeValue)) == "entered-in-error"
                      for kind in [*terms().objects(each, CASCADE.appliesToClass)] or [
                          CASCADE.AllergyOrIntolerance, CASCADE.LaboratoryTestResult, CASCADE.Specimen]]

        @pytest.mark.parametrize("statement, kind", STATEMENTS)
        def test_reads_each_statement_of_the_scheme(self, statement, kind):
            """reads each entered-in-error statement of cascade:NegativeStatements as a withdrawal"""
            stated = (terms().value(statement, CASCADE.negativeProperty), Literal("entered-in-error"))
            assert self.reads(kind, stated) == "taken back"

        @pytest.mark.parametrize("kind, words, withdraws", [
            (kind, words, withdraws)
            for kind in (CASCADE.PrescribedOrReportedMedication, CASCADE.MedicationDispense)
            for words, withdraws in (("Entered in Error", True), ("enteredInError", True), ("completed", False), ("stopped", False),
                                     ("nullified", kind == CASCADE.PrescribedOrReportedMedication),
                                     ("error: entered in error", kind == CASCADE.PrescribedOrReportedMedication))])
        def test_reads_a_medicines_or_a_dispenses_by_its_class(self, kind, words, withdraws):
            """reads a medicine's or a dispense's status as a withdrawal by its class, L1 and L2, whichever words say so"""
            assert self.reads(kind, (CASCADE.workflowStatus, Literal(words))) == ("taken back" if withdraws else "active")
            pod = Pod()
            pod.KIND = kind
            pod.import_(file("taken back"))
            pod.add((URIRef("urn:x:version:taken-back"), CASCADE.workflowStatus, Literal(words)),
                    (URIRef("urn:x:version:taken-back"), CASCADE.patient, SUBJECT), (SUBJECT, RDF.type, CASCADE.Subject))
            classes = {o for _, p, o in pod.derived("oxigraph", EVERYDAY).triples() if p == CASCADE.currentVersionStatusLifecycle}
            in_error = {CASCADE.MedicationEnteredInError, CASCADE.MedicationDispenseEnteredInError}
            assert classes and bool(classes & in_error) == withdraws

        @pytest.mark.parametrize("stated", [
            (CASCADE.verificationStatus, Literal("refuted")), (CASCADE.workflowStatus, Literal("cancelled")),
            (CASCADE.workflowStatus, Literal("nullified"))])
        def test_reads_no_other_statement_as_one(self, stated):
            """reads no other negative statement as a withdrawal, nor another kind's status in other words"""
            assert self.reads(CASCADE.AllergyOrIntolerance, stated) == "active"

        def reads(self, kind, stated):
            pod = Pod()
            pod.KIND = kind
            pod.import_(file("taken back"))
            pod.import_(file("active", "2026-05-01"))
            pod.add((URIRef("urn:x:version:taken-back"), *stated))
            return pod.reads()

    class TestGivenRandomDocuments:
        """given random documents of a record some of which withdraw it, in every order"""

        @pytest.mark.parametrize("seed", range(40))
        def test_reads_what_the_rule_says(self, seed):
            """reads the state the rule written out below gives, in every order"""
            story = WithdrawnStory(random.Random(seed))
            for order in permutations(story.early):
                assert imported_one_by_one(*order).reads() == story.rule(order), (story, order)

        def test_a_record_never_withdrawn_gains_nothing(self):
            """derives no statement more for a record no source withdrew, nor for one withdrawn by a dated document"""
            pod = imported_one_by_one(file("active"), file("resolved", "2026-05-01"), file("withdrawn", "2026-05-02"))
            assert not [p for _, p, _ in pod.derived("oxigraph", TO_THE_PICK).triples()
                        if p in (CASCADE.withdrawnNoLaterThan, CASCADE.sightingSetAsideByWithdrawal)]
