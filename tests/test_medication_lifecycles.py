"""The status codes are HL7's CodeSystems for FHIR R4, pinned under tests/terminology/hl7-fhir-r4/ (CC0)."""

import json
import re
from pathlib import Path

import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import RDF

from contract import QUERIES, query
from engines import ENGINES

CODE_SYSTEMS = Path(__file__).parent / "terminology" / "hl7-fhir-r4"
CASCADE = "https://ns.cascadeprotocol.org/cascade#"
PAV = "http://purl.org/pav/"
DERIVATION = "derivations/medication-lifecycles.rq"
DISPENSE_DERIVATION = "derivations/medication-dispense-lifecycles.rq"
DISPENSE_CLASSES = {
    "completed": "MedicationDispenseCompleted",
    "preparation": "MedicationDispenseInProgress", "in-progress": "MedicationDispenseInProgress",
    "on-hold": "MedicationDispenseInProgress",
    "cancelled": "MedicationDispenseNotCompleted", "declined": "MedicationDispenseNotCompleted",
    "stopped": "MedicationDispenseNotCompleted",
    "entered-in-error": "MedicationDispenseEnteredInError", "unknown": "MedicationDispenseUnknown",
}


def code_system(file):
    """The CodeSystem's address and the codes it lists."""
    def walk(concepts):
        for concept in concepts:
            yield concept["code"]
            yield from walk(concept.get("concept", []))

    listed = json.loads((CODE_SYSTEMS / file).read_text(encoding="utf-8"))
    return listed["url"], set(walk(listed["concept"]))


def codes(file):
    return code_system(file)[1]


LISTS = {"request": "codesystem-medicationrequest-status.json",
         "statement": "codesystem-medication-statement-status.json"}
STEP_3_CLASSES = {
    "request": {
        "active": "MedicationActive", "on-hold": "MedicationPaused", "stopped": "MedicationStopped",
        "cancelled": "MedicationNotTaken", "completed": "MedicationUnknown", "draft": "MedicationUnknown",
        "unknown": "MedicationUnknown", "entered-in-error": "MedicationEnteredInError",
    },
    "statement": {
        "active": "MedicationActive", "on-hold": "MedicationPaused", "stopped": "MedicationStopped",
        "not-taken": "MedicationNotTaken", "completed": "MedicationStopped", "intended": "MedicationUnknown",
        "unknown": "MedicationUnknown", "entered-in-error": "MedicationEnteredInError",
    },
}
# What a version states for its record to be read as a request, by rule L1, or as a statement.
INTENT = (("medicationRequestIntent", "order"), ("prescribedOrReported", "prescribed"))
ACTIVITY_IN_INT_MOOD = (("prescribedOrReported", "prescribed"),)
STATEMENT = (("prescribedOrReported", "reportedUse"),)
AS_LIST = {"request": INTENT, "statement": STATEMENT}


def derived(engine, record_class, derivation, statuses, stated=()):
    """What the derivation gives a record of the class that states each status (None: states none) and each of `stated`,
    by the local name of its property, alone in an entry of its own, by the local name of the property."""
    store = ENGINES[engine]()
    triples = set()
    for number, status in enumerate(statuses):
        record, entry, version = (URIRef(f"urn:x:{name}{number}") for name in ("record", "entry", "version"))
        triples |= {(record, RDF.type, URIRef(CASCADE + record_class)), (record, URIRef(CASCADE + "inEntry"), entry),
                    (record, URIRef(PAV + "hasCurrentVersion"), version)}
        if status is not None:
            triples.add((version, URIRef(CASCADE + "workflowStatus"), Literal(status)))
        triples |= {(version, URIRef(CASCADE + name), Literal(value)) for name, value in stated}
    store.add(triples)
    found = store.construct(query(derivation))
    return {status: {p.removeprefix(CASCADE): o for s, p, o in found if s == URIRef(f"urn:x:record{number}")}
            for number, status in enumerate(statuses)}


def medication_lifecycles(engine, statuses, stated=STATEMENT):
    """The class the medication derivation gives each status, by its local name."""
    found = derived(engine, "PrescribedOrReportedMedication", DERIVATION, statuses, stated)
    return {status: found[status]["currentVersionStatusLifecycle"].removeprefix(CASCADE) for status in statuses}


def dispense_lifecycles(engine, statuses):
    """The class the dispense derivation gives each status, by its local name."""
    found = derived(engine, "MedicationDispense", DISPENSE_DERIVATION, statuses)
    return {status: found[status]["currentVersionStatusLifecycle"].removeprefix(CASCADE) for status in statuses}


class TestMedicationStatusCodes:
    """Medication status codes the lifecycle derivations class · queries/derivations/medication-lifecycles.rq,
    queries/derivations/medication-dispense-lifecycles.rq

    A medication's status is classed as active, stopped, not taken, paused, unknown or entered in error, and a
    pharmacy's dispense by a table of its own. HL7 publishes the status codes a FHIR server may send; these derivations class every one of
    them by name, so none falls through to unknown.

    @rule lifecycle L1
    @rule lifecycle L2
    """

    class TestGivenAMedicationThatStatesEachCode:
        """given a medication that states each code of HL7's two medication status lists"""

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        @pytest.mark.parametrize("listed", sorted(LISTS))
        def test_classes_every_code_of_its_own_list_as_the_third_step_of_l1_names_it(self, engine, listed):
            """classes every code of its own list as the third step of L1 names it

            A request states each code of `MedicationRequest.status`, and a statement each code of
            `MedicationStatement.status`. The class the derivation gives it is compared with the class L1's third step
            names for that code in that list, and the codes with the ones HL7 lists, so a code HL7 adds, or one falling
            through to a later step, fails here.
            """
            _, listed_codes = code_system(LISTS[listed])
            assert medication_lifecycles(engine, sorted(listed_codes), AS_LIST[listed]) == STEP_3_CLASSES[listed]

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        @pytest.mark.parametrize("stated, completed", [
            (INTENT, "MedicationUnknown"),
            (ACTIVITY_IN_INT_MOOD, "MedicationUnknown"), (STATEMENT, "MedicationStopped"),
        ], ids=["request", "int-mood-activity", "statement"])
        def test_reads_completed_by_what_the_record_is(self, engine, stated, completed):
            """reads completed by what the record is

            A record that states completed is a request when it states a request intent, reported or not, or is a
            C-CDA activity in INT mood, which the pod records as prescribed with no intent: its course may go on, so
            its class is unknown. Any other is a statement, which is no longer being taken. Free text containing
            completed is read the same way.
            """
            assert medication_lifecycles(engine, ["completed", "course completed"], stated) == {
                "completed": completed, "course completed": completed}

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        @pytest.mark.parametrize("stated, expired", [
            (INTENT, "MedicationUnknown"), (ACTIVITY_IN_INT_MOOD, "MedicationUnknown"),
            (STATEMENT, "MedicationStopped"),
        ], ids=["request", "int-mood-activity", "statement"])
        def test_reads_expired_by_what_the_record_is(self, engine, stated, expired):
            """reads expired by what the record is

            An expired prescription is past its validity period, which limits dispensing and says nothing of use, so a
            request's class is unknown; a statement that says expired is stopped.
            """
            assert medication_lifecycles(engine, ["expired"], stated) == {"expired": expired}

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        @pytest.mark.parametrize("listed, other", [("request", "statement"), ("statement", "request")])
        def test_reads_a_code_only_the_other_list_holds_as_that_list_does(self, engine, listed, other):
            """reads a code only the other list holds as that list does

            A source that is not FHIR may write either list's code of any record, so a code one list alone holds has
            that list's class of either kind of record.
            """
            only = sorted(codes(LISTS[other]) - codes(LISTS[listed]))
            assert only
            assert medication_lifecycles(engine, only, AS_LIST[listed]) == {
                code: STEP_3_CLASSES[other][code] for code in only}

    class TestGivenARequestThatTheMedicationNotBeTaken:
        """given a request that the medication not be taken, as FHIR's doNotPerform or a negated C-CDA activity in INT mood"""

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        @pytest.mark.parametrize("stated, not_standing", [(INTENT, ["on-hold", "draft", "completed", "stopped", "cancelled"]),
                                                          (ACTIVITY_IN_INT_MOOD, ["on-hold", "suspended", "aborted", "cancelled"])],
                                 ids=["request", "int-mood-activity"])
        def test_says_do_not_take_unless_its_status_says_the_request_does_not_stand(self, engine, stated, not_standing):
            """says do not take unless its status says that the request does not stand

            FHIR R4's Request pattern: "A status of 'active' when doNotPerform is true means that the request to not
            perform is currently in force. A status of completed for a "doNotPerform" request indicates that the period of
            non-performance is now satisfied and the request no longer holds." One on hold "has been temporarily
            withdrawn", and a draft is "not yet complete or ready for action". A C-CDA activity's completed may say only that
            "the prescription writing has been completed" (C-CDA on FHIR), so it does not say that the request is over.
            One stopped or cancelled was withdrawn, and says neither that taking the medication ended nor that it was not
            taken, so it is unknown too. One entered in error has that class, which says only that the record is void.
            """
            void = dict.fromkeys(["entered-in-error", "nullified"], "MedicationEnteredInError")
            standing = [each for each in ["active", "completed", "unknown", "see pharmacy", None] if each not in not_standing]
            assert medication_lifecycles(engine, [*standing, *not_standing, *void], (*stated, ("doNotPerform", True))) == {
                **dict.fromkeys(standing, "MedicationDoNotTake"), **dict.fromkeys(not_standing, "MedicationUnknown"), **void}

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_is_read_by_its_status_where_do_not_perform_is_false(self, engine):
            """is read by its status where doNotPerform is false, which asks that it be taken"""
            assert medication_lifecycles(engine, ["active"], (*INTENT, ("doNotPerform", False))) == {
                "active": "MedicationActive"}

    class TestGivenAProposal:
        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_is_unknown_unless_entered_in_error(self, engine):
            """is unknown unless entered in error

            FHIR R4 calls a request of intent proposal "a suggestion made by someone/something that doesn't have an
            intention to ensure it occurs", which is no evidence that the medication is being taken, nor that it is not. One
            stopped or cancelled says only that the suggestion was withdrawn.
            """
            suggested = ["active", "on-hold", "completed", "draft", "unknown", "stopped", "cancelled"]
            proposal = (("medicationRequestIntent", "proposal"), ("prescribedOrReported", "prescribed"))
            assert medication_lifecycles(engine, [*suggested, "entered-in-error"], proposal) == {
                **dict.fromkeys(suggested, "MedicationUnknown"), "entered-in-error": "MedicationEnteredInError"}

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_that_the_medication_not_be_taken_says_do_not_take(self, engine):
            """that the medication not be taken says do not take, the first of the two that L1 reads"""
            stated = (("medicationRequestIntent", "proposal"), ("prescribedOrReported", "prescribed"), ("doNotPerform", True))
            assert medication_lifecycles(engine, ["active"], stated) == {"active": "MedicationDoNotTake"}

    class TestGivenTheDerivationsRowsForHl7sCodes:
        def test_keys_each_by_its_code_system_and_has_one_for_every_code_of_each_list(self):
            """keys each by its CodeSystem and has one for every code of each list

            Each row of L1's third step names the CodeSystem its code is of, and each list's codes each have a row for
            that list, so one list's meaning of a code is never taken for the other's.
            """
            text = (QUERIES / DERIVATION).read_text(encoding="utf-8")
            rows = re.findall(r'\(3 +(<[^>]*>|UNDEF) +"([^"]*)" +cascade:\w+\)', text)
            assert rows
            found = {}
            for system, code in rows:
                found.setdefault(system.strip("<>"), []).append(code)
            expected = {url: sorted(re.sub("[^a-z0-9]+", " ", code) for code in listed)
                        for url, listed in (code_system(file) for file in LISTS.values())}
            assert {system: sorted(listed) for system, listed in found.items()} == expected

    class TestGivenAMedicationThatStatesNoCode:
        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_is_unknown_by_the_second_step_of_l1(self, engine):
            """is unknown by the second step of L1, on the record and not only on its entry

            One medication whose current version states no status is given to the derivation. The record's own class
            is unknown, as L1's order says.
            """
            assert medication_lifecycles(engine, [None]) == {None: "MedicationUnknown"}

    class TestGivenHl7sListOfDispenseStatusCodes:
        """given HL7's list of MedicationDispense status codes"""

        def test_holds_exactly_the_nine_codes_that_l2_gives_a_class(self):
            """holds exactly the nine codes that L2 gives a class

            The codes in HL7's `MedicationDispense.status` list are compared with the nine codes the test holds as the
            ones L2 gives a class, so a code HL7 adds, or one L2 names that HL7 does not, fails here.
            """
            assert set(codes("codesystem-medicationdispense-status.json")) == set(DISPENSE_CLASSES)

    class TestGivenADispenseThatStatesEachCode:
        """given a dispense that states each of those codes"""

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_has_the_class_l2_gives_its_code(self, engine):
            """has the class L2 gives its code

            One dispense states each of the nine codes. The class the derivation gives it is compared with the class L2
            names for that code: completed, in progress, not completed, entered in error or unknown.
            """
            assert dispense_lifecycles(engine, sorted(DISPENSE_CLASSES)) == DISPENSE_CLASSES

    class TestGivenADispenseThatStatesNoCode:
        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_is_unknown_on_the_record_and_not_only_on_its_entry(self, engine):
            """is unknown on the record and not only on its entry

            One dispense whose current version states no status is given to the derivation. The record's own class is
            unknown, as L2 says an absent status is.
            """
            assert dispense_lifecycles(engine, [None]) == {None: "MedicationDispenseUnknown"}
