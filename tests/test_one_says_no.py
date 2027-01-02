"""An allergy, a vaccination or a procedure that one record states and a record of another entry says no to: the mark and the
question, in every order of import, and the ordinary cases that get neither."""

from itertools import permutations
from zlib import crc32

import pytest
from rdflib import OWL, RDF, XSD, Literal, Namespace, URIRef

from contract import CASCADE, PROV, query
from test_entry_disagreements import SAYS_NO, Clinics, Said, record

RXNORM, CVX = Namespace("http://purl.bioontology.org/ontology/RXNORM/"), Namespace("http://hl7.org/fhir/sid/cvx/")
SNOMED, OBO = Namespace("http://snomed.info/id/"), Namespace("http://purl.obolibrary.org/obo/")
# RxNorm's penicillin G, its potassium salt and amoxicillin; CVX's influenza codes 150 and 158, and 08, hepatitis B; SNOMED CT's colonoscopy.
PENICILLIN_G, PENICILLIN_G_POTASSIUM, AMOXICILLIN = RXNORM["7980"], RXNORM["7983"], RXNORM["723"]
FLU, FLU_OTHER, HEPATITIS_B, COLONOSCOPY = CVX["150"], CVX["158"], CVX["08"], SNOMED["73761001"]
TABLES = {CASCADE.ProductIngredients: (OBO.RO_0002248, [(PENICILLIN_G, PENICILLIN_G), (PENICILLIN_G_POTASSIUM, PENICILLIN_G)]),
          CASCADE.VaccineGroups: (OBO.RO_0002350, [(FLU, CVX["88"]), (FLU_OTHER, CVX["88"])])}
MARKED = ("north", "south")


def dated(text):
    return Literal(text, datatype={4: XSD.gYear, 7: XSD.gYearMonth, 10: XSD.date}.get(len(text), XSD.dateTime))


class Stated(Said):
    """A document whose version is what it states, so two files that state the same give one version twice."""

    @property
    def words(self):
        return f"{self.of} {crc32(repr((self.status, self.more)).encode())}"


def says(of, made, status=None, **more):
    """`made` may be None, of a file that gives no day."""
    return Stated(of, made, status, None, tuple((name, dated(value) if name.endswith(("Date", "Time")) else value) for name, value in more.items()))


def allergy(of, made, code=PENICILLIN_G, **more):
    return says(of, made, allergenCode=code, **{"clinicalStatus": "active", **more})


def ruled_out(of, made, code=PENICILLIN_G, **more):
    return says(of, made, allergenCode=code, verificationStatus="refuted", **more)


def shot(of, made, day, status="completed", code=FLU, **more):
    return says(of, made, status, vaccineCode=code, **({"vaccinationOccurrenceTime": day} if day else {}), **more)


def scope(of, made, day=None, status="completed", **more):
    return says(of, made, status, procedureCode=COLONOSCOPY, **({"procedureDate": day} if day else {}), **more)


A, V, P = CASCADE.AllergyOrIntolerance, CASCADE.Vaccination, CASCADE.MedicalProcedure
# The kind, the documents and whether the two are marked: `north` says yes and `south` says no.
CASES = {
    "an allergy another hospital rules out": (A, [allergy("north", "2026-06-01"), ruled_out("south", "2026-03-01")], True),
    "an allergy ruled out since": (A, [allergy("north", "2026-03-01"), ruled_out("south", "2026-06-01")], True),
    "an allergy another hospital states as absent": (A, [allergy("north", "2026-06-01"), allergy("south", "2026-03-01", statedAbsent=True)], True),
    "an allergy by another code of its ingredient": (A, [allergy("north", "2026-06-01"), ruled_out("south", "2026-03-01", PENICILLIN_G_POTASSIUM)], True),
    "an allergy recorded again since it was ruled out, and not said to be newly found":
        (A, [allergy("north", "2026-06-01", recordedDate="2026-05-01"), ruled_out("south", "2026-03-01")], True),
    "an allergy ruled out years ago and found since": (A, [allergy("north", "2026-06-01", onsetDate="2026-05-01"), ruled_out("south", "2019-03-01")], False),
    "an allergy ruled out years ago, with a reaction since":
        (A, [allergy("north", "2026-06-01", onsetDate="2010", lastReactionDate="2026-05"), ruled_out("south", "2019-03-01")], False),
    "an allergy found in the year it was ruled out": (A, [allergy("north", "2026-06-01", onsetDate="2026"), ruled_out("south", "2026-03-01")], True),
    "an allergy found since, and the hospital's later file that lists what it said years ago again":
        (A, [allergy("north", "2026-06-01", onsetDate="2026-05-01"), ruled_out("south", "2019-03-01"), ruled_out("south", "2026-07-01")], False),
    "an allergy found since, which the hospital listed and then ruled out again":
        (A, [allergy("north", "2026-06-01", onsetDate="2026-05-01"), ruled_out("south", "2019-03-01"), allergy("south", "2026-06-10", onsetDate="2026-05-01"),
             ruled_out("south", "2026-07-01")], True),
    "an allergy found since, beside a file that gives no day": (A, [allergy("north", "2026-06-01", onsetDate="2026-05-01"), ruled_out("south", None)], True),
    "an allergy of another substance": (A, [allergy("north", "2026-06-01"), ruled_out("south", "2026-03-01", AMOXICILLIN)], False),
    "an allergy beside one entered in error": (A, [allergy("north", "2026-06-01"), allergy("south", "2026-03-01", verificationStatus="entered-in-error")], False),
    "an allergy beside a record that no allergy is known":
        (A, [allergy("north", "2026-06-01"), says("south", "2026-03-01", noneKnownCode=SNOMED["716186003"])], False),
    "a shot another clinic says was not given that day": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a shot by another code of its group": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2026-03-11", "2026-03-10", "not-done", FLU_OTHER)], True),
    "a shot not given in March and given in April": (V, [shot("north", "2026-06-01", "2026-04-10"), shot("south", "2026-03-11", "2026-03-10", "not-done")], False),
    "a shot refused last year and given this year": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2025-03-11", "2025-03-10", "not-done")], False),
    "a shot of that month and one not given in it": (V, [shot("north", "2026-06-01", "2026-03"), shot("south", "2026-03-11", "2026-03", "not-done")], False),
    "another vaccine not given that day": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2026-03-11", "2026-03-10", "not-done", HEPATITIS_B)], False),
    "a shot given and one only planned": (V, [shot("north", "2026-06-01", "2026-03-10"), says("south", "2026-03-01", vaccineCode=FLU, planned=True, plannedTime="2026-03-10")], False),
    "a plan replaced by a new plan": (V, [says("north", "2026-06-01", vaccineCode=FLU, planned=True, plannedTime="2026-09-10"),
                                          says("south", "2026-03-01", vaccineCode=FLU, planned=True, plannedTime="2026-04-10")], False),
    "a procedure another clinic says was not done that day": (P, [scope("north", "2026-06-01", "2026-03-10"), scope("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a procedure said not done on no day, in a later file": (P, [scope("north", "2026-06-01", "2026-03-10"), scope("south", "2026-03-11", None, "not-done")], True),
    "a procedure of no day": (P, [scope("north", "2026-06-01"), scope("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a procedure called off and done a week later": (P, [scope("north", "2026-06-01", "2026-03-17"), scope("south", "2026-03-11", "2026-03-10", "not-done")], False),
    "a procedure called off on no day, in a file made before it was done": (P, [scope("north", "2026-06-01", "2026-03-17"), scope("south", "2026-03-11", None, "not-done")], False),
    "a procedure done, and another of it not done that autumn": (P, [scope("north", "2026-06-01", "2026-03-10"), scope("south", "2026-10-11", "2026-10-10", "not-done")], False),
    "a procedure of a month, and one not done on a day of it": (P, [scope("north", "2026-06-01", "2026-03"), scope("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a stay of several days, and one not done within it":
        (P, [scope("north", "2026-06-01", "2026-03-08", procedureEndDate="2026-03-12"), scope("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "two that no record of says yes": (A, [ruled_out("north", "2026-06-01"), ruled_out("south", "2026-03-01")], False),
    "an illness, which a rule of its own keeps apart":
        (CASCADE.ProblemOrDiagnosis, [says("north", "2026-06-01", conditionCode=SNOMED["84757009"], clinicalStatus="active"),
                                      says("south", "2026-03-01", conditionCode=SNOMED["84757009"], verificationStatus="refuted")], False),
}

# The same of two records that one clinic keeps: its own yes and no are two events, unless they are of one code and one day.
OF_ONE_CLINIC = {
    "a vaccine given in place of another of its group": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2026-03-11", "2026-03-10", "not-done", FLU_OTHER)], False),
    "one shot given and not given that day": (V, [shot("north", "2026-06-01", "2026-03-10"), shot("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a procedure done and not done that day": (P, [scope("north", "2026-06-01", "2026-03-10"), scope("south", "2026-03-11", "2026-03-10", "not-done")], True),
    "a procedure done years ago, and another not done on no day": (P, [scope("north", "2026-06-01", "2016-02-01"), scope("south", "2026-06-02", None, "not-done")], False),
    "a procedure of no day, and another not done": (P, [scope("north", "2026-06-01"), scope("south", "2026-03-11", "2026-03-10", "not-done")], False),
    "a procedure of a month, and one not done on a day of it": (P, [scope("north", "2026-06-01", "2026-03"), scope("south", "2026-03-11", "2026-03-10", "not-done")], False),
    "two procedures of a month, one not done": (P, [scope("north", "2026-06-01", "2026-03"), scope("south", "2026-03-11", "2026-03", "not-done")], False),
    "a stay of several days, and one not done within it":
        (P, [scope("north", "2026-06-01", "2026-03-08", procedureEndDate="2026-03-12"), scope("south", "2026-03-11", "2026-03-10", "not-done")], False),
    "an allergy ruled out, whose days tell nothing apart": (A, [allergy("north", "2026-06-01"), ruled_out("south", "2026-03-01")], True),
}


class Hospitals(Clinics):
    def __init__(self, kind):
        super().__init__(kind)
        for table, _ in TABLES.items():
            name = str(table).rsplit("#", 1)[1]
            series, version = URIRef(f"urn:x:{name}"), URIRef(f"urn:x:{name}-1")
            self.add((series, RDF.type, CASCADE.ReferenceSeries), (series, CASCADE.tableKind, table), (version, PROV.specializationOf, series))

    def derived(self, engine, pipeline):
        store = super().derived(engine, [])
        for table, (relation, rows) in TABLES.items():
            name = str(table).rsplit("#", 1)[1]
            store.add([triple for at, (code, group) in enumerate(rows) for row in [URIRef(f"urn:x:{name}-row-{at}")] for triple in
                       [(row, OWL.annotatedSource, code), (row, OWL.annotatedProperty, relation), (row, OWL.annotatedTarget, group)]],
                      f"urn:x:{name}-1", alone=True)
        for relative in pipeline:
            store.add(store.construct(query(relative)))
        return store

    def kept_by(self, organization):
        """The document that came last is this organization's."""
        document, act, by = (URIRef(f"urn:x:{name}-{self.acts}{end}") for name, end in (("document", "-0"), ("custody", ""), ("custody-by", "")))
        keeper = URIRef(f"urn:x:{organization}")
        self.add((keeper, RDF.type, CASCADE.Organization), (document, PROV.wasGeneratedBy, act), (act, PROV.qualifiedAssociation, by),
                 (by, PROV.hadRole, CASCADE.CustodianRole), (by, PROV.agent, keeper))


def brought(kind, documents, keepers=None):
    """`keepers` names the organization that keeps each record's documents, where they name one."""
    pod = Hospitals(kind)
    for each in documents:
        pod.brought(each)
        if keepers:
            pod.kept_by(keepers[each.of])
    return pod


def words(pod, engine="oxigraph"):
    """The words of each entry, each with the records it names, and the same of the review."""
    rows, review = pod.shows(engine)
    return {entry: said for entry, (_, said) in rows.items() if said}, review


def expected(marked):
    return {("north",): {"says-no": MARKED}} if marked else {}


ORDERS = [pytest.param(kind, order, marked, id=f"{name}, order {number}") for name, (kind, documents, marked) in CASES.items()
          for number, order in enumerate(permutations(documents), 1)]


class TestOneRecordSaysNo:
    """An allergy, a vaccination or a procedure, and a record of another entry that says no to it ·
    queries/derivations/says-no-disagreements.rq

    @rule currency C6h
    """

    class TestGivenTheTwoInAnyOrder:
        """given the two, imported in any order"""

        @pytest.mark.parametrize("kind, order, marked", ORDERS)
        def test_marks_the_one_that_says_yes_unless_the_days_put_them_apart(self, kind, order, marked):
            """marks the one that says yes and asks about the two, unless the days put them apart"""
            assert words(brought(kind, order)) == (expected(marked), expected(marked))

        @pytest.mark.parametrize("name", CASES)
        def test_says_the_same_on_rdflib(self, name):
            """says the same on rdflib too"""
            kind, documents, marked = CASES[name]
            assert words(brought(kind, documents), "rdflib")[0] == expected(marked)

    class TestGivenTwoRecordsOfOneClinic:
        """given the two, both of one clinic, imported in any order"""

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("name", OF_ONE_CLINIC)
        def test_marks_an_act_only_of_one_code_and_one_day(self, name, engine):
            """marks a shot or a procedure only where the two are of one code and one day, and an allergy as it does between two hospitals"""
            kind, documents, marked = OF_ONE_CLINIC[name]
            for order in permutations(documents) if engine == "oxigraph" else [documents]:
                assert words(brought(kind, order, {"north": "clinic", "south": "clinic"}), engine) == (expected(marked), expected(marked))

        def test_reads_two_organizations_judged_the_same_as_one(self):
            """reads two organizations that were judged the same as one clinic, and two that were not as two"""
            kind, documents, _ = OF_ONE_CLINIC["a vaccine given in place of another of its group"]
            pod = brought(kind, documents, {"north": "clinic", "south": "clinic-again"})
            assert words(pod) == (expected(True), expected(True))
            pod.joins("clinic", "clinic-again")
            assert words(pod) == ({}, {})

    class TestGivenAnAnswer:
        """given what the person said of the two"""

        @staticmethod
        def pod(*more):
            kind, documents, _ = CASES["an allergy another hospital rules out"]
            return brought(kind, [*documents, *more])

        def test_asks_once(self):
            """leaves the review once they acknowledge it, stays on the row, and does not come back when a file says the same again"""
            pod = self.pod()
            pod.acknowledges(SAYS_NO, *MARKED)
            assert words(pod) == (expected(True), {})

        def test_asks_nothing_new_of_a_file_that_says_the_same(self):
            """asks nothing when the file that rules it out is downloaded again after the day it was found"""
            pod = brought(A, [allergy("north", "2026-06-01", onsetDate="2026-05-01"), ruled_out("south", "2026-03-01")])
            for month in ["2026-06-02", "2026-07-02", "2026-08-02"]:
                pod.brought(ruled_out("south", month))
                assert words(pod) == ({}, {})

        def test_asks_again_when_one_changes(self):
            """comes back when one of them says something else"""
            pod = self.pod()
            pod.acknowledges(SAYS_NO, *MARKED)
            pod.brought(ruled_out("south", "2026-07-01", recordedDate="2026-07-01"))
            assert words(pod) == (expected(True), expected(True))

        def test_ends_with_a_different(self):
            """is over, mark and question, once they call the two different"""
            pod = self.pod()
            pod.judged(CASCADE.Different, *map(record, MARKED))
            assert words(pod) == ({}, {})

        def test_ends_with_a_different_from_a_record_of_the_same_entry(self):
            """is over for a record the entry also holds, as the two of it are one allergy"""
            pod = self.pod(allergy("east", "2026-06-02"))
            pod.joins("east", "north")
            pod.judged(CASCADE.Different, *map(record, MARKED))
            assert words(pod) == ({}, {})

        def test_asks_of_another_that_says_no(self):
            """asks of another record that says no, which they said nothing of"""
            pod = self.pod(ruled_out("west", "2026-04-01"))
            pod.judged(CASCADE.Different, *map(record, MARKED))
            named = {("north",): {"says-no": ("north", "west")}}
            assert words(pod) == (named, named)

        def test_stays_where_a_different_was_said_elsewhere_before_the_state(self):
            """stays where a Different put into the pod later may be of before what a source says now"""
            pod = self.pod(ruled_out("south", "2026-05-01", recordedDate="2026-05-01"))
            pod.judged(CASCADE.Different, *map(record, MARKED), put_in=True)
            assert words(pod) == (expected(True), expected(True))

    def test_names_every_record_that_says_no_in_one_question(self):
        """names every record that says no in one question"""
        kind, documents, _ = CASES["an allergy another hospital rules out"]
        for order in permutations([*documents, ruled_out("west", "2026-04-01")]):
            named = {("north",): {"says-no": ("north", "south", "west")}}
            assert words(brought(kind, order)) == (named, named)
