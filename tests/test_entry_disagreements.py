"""When an entry says that its records disagree in a way that matters for care, in every order their documents can be
imported in: the words of cascade:EntryDisagreements, what the review lists for each and what answers it."""

import re
from dataclasses import dataclass, field
from itertools import permutations

import pytest
from rdflib import RDF, BNode, Literal, URIRef
from rdflib.namespace import SKOS

from api import documents
from contract import CASCADE, PROV, query
from engines import ENGINES
from ontologies import terms
from test_newest_document import EVERYDAY, PERSON, SAME, SUBJECT, Document, Pod

IBUPROFEN, NAPROXEN = (URIRef(f"http://www.nlm.nih.gov/research/umls/rxnorm/{code}") for code in ("310965", "198013"))
DO_NOT_TAKE, SAYS_NO = CASCADE.DoNotTakeDisagreement, CASCADE.SaysNoDisagreement


@dataclass(frozen=True)
class Said:
    """What a clinic's document says of one of its records: the day the document was made, the record's status, its code
    and whatever else its version states, by the local name of the property."""
    of: str
    made: str
    status: str | None = "active"
    code: URIRef | None = IBUPROFEN
    more: tuple = ()

    @property
    def words(self):
        return f"{self.of} {self.made}"


def no(of, made, status="active", code=IBUPROFEN, more=()):
    """A request that the medicine not be taken."""
    return Said(of, made, status, code, (("doNotPerform", True), *more))


def proposal(of, made):
    return Said(of, made, more=(("medicationRequestIntent", "proposal"),))


@dataclass(frozen=True)
class Case:
    """The documents, in any order; the sets of records a Same joins; and, of each entry by its records' names, its status,
    the words it has and, for each word, the records the review names."""
    documents: tuple
    joined: tuple = ()
    shows: dict = field(default_factory=dict)
    kind: URIRef = CASCADE.PrescribedOrReportedMedication
    wrong: tuple = ()


DNT = "do-not-take"
OF_A_RESULT = {"different-result-values", "different-result-units", "critical-value-not-shown", "flag-not-shown", "flag-words-not-shown"}
MEDICINES = {
    "one clinic's order becomes a no after the two were joined": Case(
        (Said("north", "2026-10-01"), Said("south", "2026-10-01"), no("south", "2026-11-01")), (("north", "south"),),
        {("north", "south"): ("active", {DNT: ("north", "south")})}),
    "the no first, and the other clinic's order later, joined by a person": Case(
        (no("south", "2026-10-01"), Said("north", "2026-11-01")), (("north", "south"),),
        {("north", "south"): ("active", {DNT: ("north", "south")})}),
    "a no and an order never joined": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01")), (),
        {("north",): ("active", {DNT: ("north", "south")}), ("south",): (DNT, {})}),
    "two records of one clinic, the order written after the no": Case(
        (no("southNo", "2026-10-01"), Said("southOrder", "2026-11-01")), (),
        {("southOrder",): ("active", {DNT: ("southNo", "southOrder")}), ("southNo",): (DNT, {})}),
    "three clinics, two joined and one apart": Case(
        (Said("east", "2026-09-01"), Said("north", "2026-10-01"), no("south", "2026-11-01")), (("north", "south"),),
        {("north", "south"): ("active", {DNT: ("north", "south")}), ("east",): ("active", {DNT: ("east", "south")})}),
    "a no that was later stopped": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01"), no("south", "2026-12-01", "stopped")), (("north", "south"),),
        {("north", "south"): ("active", {})}),
    "a no that was later cancelled": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01"), no("south", "2026-12-01", "cancelled")), (),
        {("north",): ("active", {}), ("south",): ("unknown", {})}),
    "a no its source says was entered in error": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01"), no("south", "2026-12-01", "entered-in-error")), (("north", "south"),),
        {("north", "south"): ("active", {})}),
    "a no the person says is wrong": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01")), (), {("north",): ("active", {})}, wrong=("south",)),
    "a cancelled prescription beside its renewal": Case(
        (Said("north", "2026-10-01"), Said("south", "2026-11-01", "cancelled")), (("north", "south"),),
        {("north", "south"): ("active", {})}),
    "a no and a later cancelled prescription, of which neither says to take it": Case(
        (no("south", "2026-10-01"), Said("north", "2026-11-01", "cancelled")), (("north", "south"),),
        {("north", "south"): (DNT, {})}),
    "a no and a later suggestion, which is no order": Case(
        (no("south", "2026-10-01"), proposal("north", "2026-11-01")), (("north", "south"),), {("north", "south"): (DNT, {})}),
    "a no and a stopped prescription": Case(
        (Said("north", "2026-10-01", "stopped"), no("south", "2026-11-01")), (("north", "south"),),
        {("north", "south"): ("stopped", {DNT: ("north", "south")})}),
    "a no still being drafted, which is not ready for action": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01", "draft")), (("north", "south"),), {("north", "south"): ("active", {})}),
    "a no on hold, which is temporarily withdrawn": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01"), no("south", "2026-12-01", "on-hold")), (("north", "south"),),
        {("north", "south"): ("active", {})}),
    "a no that is completed, which no longer holds": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01"), no("south", "2026-12-01", "completed")), (),
        {("north",): ("active", {}), ("south",): ("unknown", {})}),
    "a suggestion not to take it": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01", more=(("medicationRequestIntent", "proposal"),))),
        (("north", "south"),), {("north", "south"): ("active", {DNT: ("north", "south")})}),
    "a no of no stated status": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01", None)), (("north", "south"),),
        {("north", "south"): ("active", {DNT: ("north", "south")})}),
    "two nos": Case(
        (no("north", "2026-10-01"), no("south", "2026-11-01")), (("north", "south"),), {("north", "south"): (DNT, {})}),
    **{f"a no in force and another clinic's newer copy of it, {status}": Case(
        (no("north", "2026-10-01"), no("south", "2026-11-01", status)), (("north", "south"),), {("north", "south"): (DNT, {})})
       for status in ["on-hold", "draft", "completed", "stopped", "cancelled"]},
    "medicines with no code, joined by a person": Case(
        (Said("north", "2026-10-01", code=None), no("south", "2026-11-01", code=None)), (("north", "south"),),
        {("north", "south"): ("active", {DNT: ("north", "south")})}),
    "medicines with no code, apart": Case(
        (Said("north", "2026-10-01", code=None), no("south", "2026-11-01", code=None)), (),
        {("north",): ("active", {}), ("south",): (DNT, {})}),
    "a no of another medicine": Case(
        (Said("north", "2026-10-01"), no("south", "2026-11-01", code=NAPROXEN)), (),
        {("north",): ("active", {}), ("south",): (DNT, {})}),
}


def stating(**more):
    return tuple(more.items())


OTHERS = {
    "a vaccine given, which another clinic later says was not done": Case(
        (Said("north", "2026-10-01", "completed"), Said("south", "2026-10-02", "completed"), Said("south", "2026-11-01", "not-done")),
        (("north", "south"),), {("north", "south"): ("completed", {"says-no": ("north", "south")})}, CASCADE.Vaccination),
    "a condition one hospital rules out": Case(
        (Said("north", "2026-10-01", None, None, stating(clinicalStatus="active")),
         Said("south", "2026-11-01", None, None, stating(verificationStatus="refuted"))),
        (("north", "south"),), {("north", "south"): ("active", {"says-no": ("north", "south")})}, CASCADE.ProblemOrDiagnosis),
    "an allergy one hospital says was not found": Case(
        (Said("north", "2026-10-01", None, None, stating(clinicalStatus="active")),
         Said("south", "2026-11-01", None, None, stating(statedAbsent=True, clinicalStatus="active"))),
        (("north", "south"),), {("north", "south"): ("active", {"says-no": ("north", "south")})}, CASCADE.AllergyOrIntolerance),
    "a vaccine given and one planned": Case(
        (Said("north", "2026-10-01", "completed"), Said("south", "2026-11-01", None, None, stating(planned=True))),
        (("north", "south"),), {("north", "south"): ("completed", {})}, CASCADE.Vaccination),
    **{f"an allergy beside {age} record that none is known": Case(
        (Said("north", "2026-10-01", None, None, stating(clinicalStatus="active")),
         Said("south", made, None, None, stating(noneKnownCode="716186003", clinicalStatus="active"))),
        (("north", "south"),), {("north", "south"): ("active", {"says-no": ("north", "south")})}, CASCADE.AllergyOrIntolerance)
       for age, made in [("a newer", "2026-11-01"), ("an older", "2026-09-01")]},
    "two records that none is known": Case(
        (Said("north", "2026-10-01", None, None, stating(noneKnownCode="716186003", clinicalStatus="active")),
         Said("south", "2026-11-01", None, None, stating(noneKnownCode="716186003", clinicalStatus="active"))),
        (("north", "south"),), {("north", "south"): ("active", {})}, CASCADE.AllergyOrIntolerance),
    "a result and a newer record that it was not observed, whose status the entry then shows": Case(
        (Said("north", "2026-10-01", "final", None, stating(resultValueKind="quantity")),
         Said("south", "2026-11-01", "final", None, stating(statedAbsent=True))),
        (("north", "south"),), {("north", "south"): ("stated-absent", {"says-no": ("north", "south")})}, CASCADE.LaboratoryTestResult),
    "a condition two hospitals rule out": Case(
        (Said("north", "2026-10-01", None, None, stating(verificationStatus="refuted")),
         Said("south", "2026-11-01", None, None, stating(verificationStatus="refuted"))),
        (("north", "south"),), {("north", "south"): ("refuted", {})}, CASCADE.ProblemOrDiagnosis),
}
CASES = {**MEDICINES, **OTHERS}
ORDERS = [pytest.param(case, order, id=f"{name}, order {number}") for name, case in CASES.items()
          for number, order in enumerate(permutations(case.documents), 1)]


def record(name):
    return URIRef(f"urn:x:{name}")


class Clinics(Pod):
    def __init__(self, kind=CASCADE.PrescribedOrReportedMedication):
        self.KIND = kind
        self.NAME = CASCADE.drugName if kind == CASCADE.PrescribedOrReportedMedication else CASCADE.narrativeText
        super().__init__()
        self.add((SUBJECT, RDF.type, CASCADE.Subject), (PERSON, RDF.type, PROV.Person))

    def brought(self, each):
        """One import of one document."""
        self.import_(Document(each.words, made=each.made, of=each.of))
        version = URIRef(f"urn:x:version:{each.words.replace(' ', '-')}")
        self.add((version, CASCADE.patient, SUBJECT))
        if self.KIND == CASCADE.PrescribedOrReportedMedication:
            self.add((version, CASCADE.prescribedOrReported, Literal("prescribed")))
            if "medicationRequestIntent" not in dict(each.more):
                self.add((version, CASCADE.medicationRequestIntent, Literal("order")))
            if each.code is not None:
                self.add((version, CASCADE.rxNormCode, each.code))
        if each.status is not None:
            self.add((version, CASCADE.workflowStatus, Literal(each.status)))
        self.add(*((version, CASCADE[name], value if isinstance(value, (URIRef, Literal)) else Literal(value)) for name, value in each.more))

    def joins(self, *names):
        """A person's Same."""
        self.judged(CASCADE.Same, *map(record, names))

    def acknowledges(self, warning, *names, by=PERSON):
        """An Acknowledged over the records, which names the document each is shown from now (N16)."""
        store, current = self.derived("oxigraph", EVERYDAY), URIRef(CASCADE + "currentRevision")
        shown = {s: o for s, p, o in store.triples() if p == current}
        judgment = self.judged(CASCADE.Acknowledged, *map(record, names))
        documents = {o for s, p, o in self.triples if p == PROV.wasDerivedFrom and s in {shown[record(name)] for name in names}}
        self.add((judgment, CASCADE.answersWarningOfKind, warning), *((judgment, PROV.wasDerivedFrom, each) for each in documents))
        if by != PERSON:
            self.triples -= {(judgment, PROV.wasAttributedTo, PERSON)}
            self.add((judgment, PROV.wasAttributedTo, by))

    def shows(self, engine="oxigraph"):
        """Each entry by its records, with its status and its words, each with the records the review names for it; and
        the words that the review lists and the row lacks, which are none."""
        store = self.derived(engine, EVERYDAY)
        members, listed, review = {}, {}, {}
        for s, p, o in store.triples():
            if p == CASCADE.inEntry:
                members.setdefault(o, []).append(name_of(s))
        for row in store.select(query("reads/disagreements.rq")):
            listed.setdefault(row["entry"], {}).setdefault(str(row["disagreement"]), set()).update(
                {name_of(row["record"]), name_of(row["other"])})
        for row in store.select(query("reads/review.rq")):
            if str(row["kind"]) in (DNT, "says-no"):
                review.setdefault(row["about"], {}).setdefault(str(row["kind"]), []).append(name_of(row["named"]))
        rows = {row["entry"]: str(row.get("status")) for row in store.select(query("reads/entries.rq"))}
        assert {word for about in review for word in review[about] if word not in listed.get(about, {})} == set()
        return ({tuple(sorted(members[entry])): (status, {word: tuple(sorted(names)) for word, names in listed.get(entry, {}).items()})
                 for entry, status in rows.items()},
                {tuple(sorted(members[about])): {word: tuple(sorted(names)) for word, names in words.items()}
                 for about, words in review.items()})


def name_of(iri):
    return str(iri).rsplit(":", 1)[1]


def told(case, documents):
    pod = Clinics(case.kind)
    for each in documents:
        pod.brought(each)
    for names in case.joined:
        pod.joins(*names)
    for name in case.wrong:
        pod.judged(CASCADE.Erroneous, record(name))
    return pod


class TestWhatAnEntrysRecordsDisagreeOn:
    """What an entry's records disagree on · queries/derivations/do-not-take-disagreements.rq, says-no-disagreements.rq,
    queries/reads/disagreements.rq

    @rule currency C6h
    """

    class TestGivenTheRecordsOfSeveralClinics:
        """given the records of several clinics, imported in any order"""

        @pytest.mark.parametrize("case, order", ORDERS)
        def test_says_what_they_disagree_on_and_lists_the_records(self, case, order):
            """says what they disagree on, and lists the records

            The entry's status is that of a record that says yes while it holds one, whichever is newer; the word says that
            another says no, and the review names the records of each side.
            """
            rows, review = told(case, order).shows()
            assert rows == case.shows
            assert review == {entry: words for entry, (_, words) in case.shows.items() if words}

        @pytest.mark.parametrize("case", CASES.values(), ids=CASES)
        def test_says_the_same_on_rdflib(self, case):
            """says the same on rdflib too"""
            assert told(case, case.documents).shows("rdflib")[0] == case.shows

        def test_says_it_of_two_a_person_calls_different(self):
            """says it of two that a person calls different, as they share a code"""
            case = MEDICINES["a no and an order never joined"]
            pod = told(case, case.documents)
            pod.judged(CASCADE.Different, record("north"), record("south"))
            rows, review = pod.shows()
            assert (rows, review) == (case.shows, {("north",): {DNT: ("north", "south")}})

    class TestGivenADisagreementThePersonHasSeen:
        """given a disagreement the person has seen"""

        @staticmethod
        def seen(warning=DO_NOT_TAKE, names=("north", "south"), by=PERSON):
            pod = told(CASE, CASE.documents)
            pod.acknowledges(warning, *names, by=by)
            return pod

        def test_leaves_the_review_and_stays_on_the_row(self):
            """leaves the review, and stays on the row"""
            assert self.seen().shows() == (CASE.shows, {})

        @pytest.mark.parametrize("answer", [
            dict(warning=SAYS_NO), dict(names=("north",)), dict(by=CASCADE.CascadeMatcher)],
            ids=["of another word", "that names one of the two records", "that no person made"])
        def test_stays_in_the_review_after_an_answer(self, answer):
            """stays in the review after an answer"""
            assert self.seen(**answer).shows()[1] == {("north", "south"): {DNT: ("north", "south")}}

        @pytest.mark.parametrize("change", [
            no("south", "2026-12-01", more=(("medicationInstructions", "nor any other"),)), Said("north", "2026-12-01", "on-hold")],
            ids=["the record that says no", "the other record"])
        def test_comes_back_when_a_record_changes(self, change):
            """comes back when a record changes"""
            pod = self.seen()
            pod.brought(change)
            assert pod.shows()[1] == {("north", "south"): {DNT: ("north", "south")}}

        def test_comes_back_when_another_record_says_no(self):
            """comes back when another record says no, and names it beside the two"""
            pod = self.seen()
            pod.brought(no("west", "2026-12-01"))
            assert pod.shows()[1] == {("north", "south"): {DNT: ("north", "south", "west")}}


class TestWords:
    """The words of cascade:EntryDisagreements · queries/reads/, api/judge.schema.json

    @rule currency C6h
    """

    def test_has_each_word_in_both_reads_and_among_the_warnings_a_person_answers(self):
        """has each word in both reads, and among the warnings a person acknowledges but for those a Taking answers

        The words of a result's value and flags are on the row alone (C6i): the review has the matcher's finding of the two.
        So is that of an act whose number names a plan too, and of a medication whose status is not known, which ask nothing (C6h).
        """
        scheme, concepts = terms(), set(terms().subjects(SKOS.inScheme, CASCADE.EntryDisagreements))
        words = {str(scheme.value(each, SKOS.notation)): (name_of(scheme.value(each, CASCADE.disagreementProperty).replace("#", ":")),
                                                          name_of(each.replace("#", ":"))) for each in concepts}
        review, warns = query("reads/review.rq"), {word: pair for word, pair in words.items() if word in (DNT, "says-no")}
        rows = {word: (against, concept) for against, word, concept in
                re.findall(r'\(cascade:(\w+)\s+"([a-z-]+)"\s+cascade:(\w+)\)', review)}
        asks = {against: word for word, against in
                re.findall(r'BIND \("([a-z-]+)" AS \?kind\)\s+\{ SELECT .*\s+WHERE \{\s+\?\w+ cascade:(\w+)', review) if word in words}
        # The words that share one question, each by the property beside it.
        asks |= {against: word for against, word in re.findall(r'\(cascade:(\w+) "([a-z-]+)"\)', review) if word in words and word not in OF_A_RESULT}
        listed = dict(re.findall(r'\(cascade:(\w+)\s+"([a-z-]+)"\)', query("reads/disagreements.rq")))
        warning = documents()["judge.schema.json"]["$defs"]["acknowledged"]["properties"]["warning"]["x-cascade-values"]
        assert rows == warns
        assert asks == {against: word for word, (against, _) in words.items() if word not in warns and word not in (*OF_A_RESULT, "same-number-plan", "status-not-known")}
        assert listed == {against: word for word, (against, _) in words.items()}
        assert warning == {word: f"cascade:{concept}" for word, (_, concept) in warns.items()}


CASE = MEDICINES["one clinic's order becomes a no after the two were joined"]


class TestWhichMembersSayNo:
    """Which members say no · queries/derivations/negative-members.rq

    @rule matcher M26
    """

    def test_names_each_statement_the_scheme_lists_for_each_kind_it_applies_to_and_no_other(self):
        """names each statement the scheme lists, for each kind it applies to and no other"""
        scheme, kinds = terms(), sorted(set(terms().objects(None, CASCADE.appliesToClass)) | {CASCADE.Vaccination}, key=str)
        store, expected = ENGINES["oxigraph"](), set()
        for number, concept in enumerate(sorted(scheme.subjects(SKOS.inScheme, CASCADE.NegativeStatements), key=str)):
            value = scheme.value(concept, CASCADE.negativeValue)
            for kind in kinds:
                member, version = URIRef(f"urn:x:{number}-{name_of(kind.replace('#', ':'))}"), BNode()
                version = URIRef(f"{member}-version")
                store.add({(member, RDF.type, kind), (member, CASCADE.inEntry, URIRef(f"{member}-entry")),
                           (member, URIRef("http://purl.org/pav/hasCurrentVersion"), version), (version, PROV.specializationOf, member),
                           (version, scheme.value(concept, CASCADE.negativeProperty), Literal("any") if value is None else value)})
                applies = set(scheme.objects(concept, CASCADE.appliesToClass))
                if not applies or kind in applies:
                    expected.add((member, concept))
        store.add(store.construct(query("derivations/records.rq")))
        found = store.construct(query("derivations/negative-members.rq"))
        assert {(s, o) for s, _, o in found} == expected
