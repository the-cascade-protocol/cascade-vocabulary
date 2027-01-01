"""Which of several prescriptions of one medicine an entry shows first, and when it says that the directions of its
prescriptions, of the lists that hold it and of what the person entered differ, in every order their documents can be
imported in."""

import copy
import random
from dataclasses import dataclass
from itertools import combinations, permutations, product

import pytest
from rdflib import RDF, BNode, Literal, URIRef
from rdflib.namespace import XSD

from contract import CASCADE, PROV, query
from engines import ENGINES
from test_newest_document import CURRENT_VERSION, EVERYDAY, PERSON, SAME, SUBJECT, Document, Pod, as_written, time


@dataclass(frozen=True)
class Prescription:
    """What a document or the person says of one prescription or, with `said` "reportedUse", of the medicine on a list of
    what the person takes. `directions` are its dosages, each a dict of the dosage's terms by their
    local name; `made` and `changed` date the document and the record's last change at its source. `state` names one that says
    something else of the prescription than another of its name."""
    name: str
    written: str | None = None
    directions: tuple = ()
    status: str | None = "active"
    made: str | None = "2026-12-20"
    changed: str | None = None
    names_prior: str | None = None
    said: str = "prescribed"
    intent: str | None = "order"
    not_to_be_taken: bool = False
    state: str = ""

    @property
    def words(self):
        return f"{self.name} {self.state}".strip()


def dosage(words=None, dose=None, unit="tablet", **elements):
    """A dosage: its words, its dose and the elements of its timing."""
    return {**({"dosageText": words} if words else {}), **({"dosageDoseQuantity": (dose, unit)} if dose else {}), **elements}


def every(period, unit, times=1):
    return {"dosageRepeatFrequency": times, "dosageRepeatPeriod": period, "dosageRepeatPeriodUnit": unit}


BID, QD = (Literal(code, datatype=URIRef("http://terminology.hl7.org/CodeSystem/v3-GTSAbbreviation")) for code in ("BID", "QD"))
JUNE = (dosage("1 tablet once a day", 1, **every(1, "d")),)
NOVEMBER = (dosage("2 tablets once a day", 2, **every(1, "d")),)


class Medicine(Pod):
    """A pod of prescriptions of one medicine, which a person's Same joins in one entry."""
    KIND, NAME = CASCADE.PrescribedOrReportedMedication, CASCADE.drugName

    def __init__(self):
        super().__init__()
        making, association = BNode(), BNode()
        self.add((SUBJECT, RDF.type, CASCADE.Subject), (PERSON, RDF.type, PROV.Person), (SAME, RDF.type, CASCADE.Judgment),
                 (SAME, CASCADE.verdict, CASCADE.Same), (SAME, PROV.wasAttributedTo, PERSON),
                 (SAME, PROV.generatedAtTime, time("2026-06-01")), (SAME, PROV.wasGeneratedBy, making),
                 (making, PROV.qualifiedAssociation, association), (association, PROV.agent, PERSON),
                 (association, PROV.hadRole, CASCADE.PatientRole))

    def says(self, each):
        """The version of the prescription a document or the person gives."""
        record, version = URIRef(f"urn:x:{each.name}"), URIRef(f"urn:x:version:{each.words.replace(' ', '-')}")
        self.add((SAME, PROV.hadMember, record), (version, CASCADE.patient, SUBJECT),
                 (version, CASCADE.prescribedOrReported, Literal(each.said)))
        for value, term in ((each.status and Literal(each.status), CASCADE.workflowStatus),
                            (each.written and as_written(each.written), CASCADE.prescriptionWrittenDate),
                            (each.intent and Literal(each.intent), CASCADE.medicationRequestIntent),
                            (each.names_prior and URIRef(f"urn:x:{each.names_prior}"), CASCADE.priorPrescription),
                            (each.not_to_be_taken and Literal(True), CASCADE.doNotPerform)):
            if value:
                self.add((version, term, value))
        for number, stated in enumerate(each.directions):
            node = URIRef(f"{version}#structured-dosage-{number}")
            self.add((version, CASCADE.structuredDosage, node), (node, RDF.type, CASCADE.StructuredDosage))
            for term, values in stated.items():
                for value in values if isinstance(values, list) else [values]:
                    if isinstance(value, tuple):
                        number_stated, unit = value
                        value = URIRef(f"{node}-{term}")
                        self.add((value, CASCADE.decimalValue, Literal(str(number_stated), datatype=XSD.decimal)))
                        if unit:
                            self.add((value, CASCADE.ucumUnit if unit in ("mg", "g", "mL", "ml", "{tbl}", "{tablet}") else CASCADE.unitText, Literal(unit)))
                    elif isinstance(value, float):
                        value = Literal(str(value), datatype=XSD.decimal)
                    self.add((node, CASCADE[term], value if isinstance(value, (URIRef, Literal)) else Literal(value)))

    def file_of(self, *prescriptions):
        """One import of a document for each prescription."""
        self.import_(*(Document(each.words, made=each.made, changed=each.changed, of=each.name) for each in prescriptions))
        for each in prescriptions:
            self.says(each)

    def is_entered(self, each, day):
        self.turn_to(each.name)
        self.enters(each.name, day)
        self.says(each)

    def is_placed_before(self, earlier, later):
        """A person's Before between the current states of two prescriptions."""
        first, second = (next(iter(self.held[URIRef(f"urn:x:{name}")][0])) for name in (earlier, later))
        self.judged(CASCADE.Before, first, second, earlier=first)

    def shown(self, engine="oxigraph"):
        """What the entry shows, and what the review says of its directions."""
        store = self.derived(engine, EVERYDAY)
        rows = store.select(query("reads/entries.rq"))
        assert len(rows) == 1, rows
        row, triples = rows[0], store.triples()
        picks = {p: name_of(o) for s, p, o in triples if p in (CASCADE.statusFrom, CASCADE.dateFrom)}
        review = [(row["about"], name_of(row["named"])) for row in store.select(query("reads/review.rq"))
                  if str(row["kind"]) == "directions-differ"]
        assert {about for about, _ in review} <= {row["entry"]} and len(set(review)) == len(review)
        flag = row.get("directionsDiffer")
        assert flag is None or flag.toPython() is True
        assert (flag is None) == (not review)
        return Shown(name_of(row["lead"]), picks.get(CASCADE.statusFrom), picks.get(CASCADE.dateFrom), str(row.get("status")),
                     frozenset(name for _, name in review))


@dataclass(frozen=True)
class Shown:
    lead: str
    status_from: str
    date_from: str
    status: str
    differ: frozenset

    @property
    def first(self):
        """The one prescription the entry takes its lead, its status and its date from."""
        assert self.lead == self.status_from == self.date_from, self
        return self.lead


def name_of(iri):
    return str(iri).rsplit(":", 1)[1]


def told(prescriptions, entered=(), befores=(), later=()):
    """A pod each prescription is imported in by a file of its own, in the order given, the later ones after what the person said."""
    pod = Medicine()
    for each in prescriptions:
        pod.file_of(each)
    for each, day in entered:
        pod.is_entered(each, day)
    for earlier, after in befores:
        pod.is_placed_before(earlier, after)
    for each in later:
        pod.file_of(each)
    return pod


def in_every_order(prescriptions, **said):
    """What the entry shows, the same whatever order the files are imported in."""
    shown = {told(order, **said).shown() for order in permutations(prescriptions)}
    assert len(shown) == 1, shown
    return shown.pop()


june = Prescription("june", "2026-06-01", JUNE)
november = Prescription("november", "2026-11-02", NOVEMBER)
on_a_list = Prescription("list", None, JUNE, said="reportedUse", intent=None)


def like(prescription, **changes):
    return Prescription(**{**vars(prescription), **changes})


class TestWhichPrescriptionAnEntryShowsFirst:
    """Which of several prescriptions of one medicine an entry shows first · runtime/currency.feature C6e"""

    class TestGivenOneADayWrittenInJuneAndTwoADayWrittenInNovember:
        """given one a day written in June and two a day written in November, both active"""

        @pytest.mark.parametrize("a, b", [
            pytest.param(june, november, id="in documents of one day"),
            pytest.param(like(june, changed="2026-12-01"), like(november, changed="2026-11-02"), id="June's changed at its source since"),
            pytest.param(like(june, made="2026-12-28"), november, id="June's in the newer document"),
            pytest.param(like(june, made=None), like(november, made=None), id="in documents of no date"),
            pytest.param(june, like(november, names_prior="june"), id="November's naming June's as its prior"),
            pytest.param(like(june, names_prior="november"), november, id="June's naming November's as its prior"),
            pytest.param(like(june, written="2026-06"), november, id="June's written in a month"),
            pytest.param(like(june, written="2025"), like(november, written="2026-01-01T08:00:00-05:00"), id="a year, and a time the day after it")])
        def test_shows_novembers_first_and_says_that_they_differ(self, a, b):
            """shows November's directions first and says that June's differ, whichever file was imported first"""
            shown = in_every_order([a, b])
            assert (shown.first, shown.status, shown.differ) == ("november", "active", {"june", "november"})

        def test_shows_them_so_from_one_file(self):
            """shows the same from one file that holds both, by either engine"""
            for engine in ENGINES:
                pod = Medicine()
                pod.file_of(june, november)
                shown = pod.shown(engine)
                assert (shown.first, shown.status, shown.differ) == ("november", "active", {"june", "november"})

        def test_does_so_whatever_the_records_are_named(self):
            """shows the later written first whichever name is the lesser"""
            shown = in_every_order([like(june, name="a"), like(november, name="b")])
            assert shown.first == "b" and in_every_order([like(june, name="b"), like(november, name="a")]).first == "a"

    class TestGivenPrescriptionsNoWrittenDayOrders:
        """given prescriptions of which the written days put neither later"""

        MORNING = like(june, name="morning", written="2026-11-02", directions=(dosage("1 tablet in the morning", 1, dosageWhen="MORN"),))
        NOON = like(june, name="noon", written="2026-11-02", directions=(dosage("1 tablet at noon", 1, dosageWhen="NOON"),))

        def test_says_that_a_morning_one_and_a_noon_one_differ(self):
            """says that a morning and a noon prescription of one day differ, and shows either first by the documents alone"""
            assert in_every_order([self.MORNING, self.NOON]).differ == {"morning", "noon"}
            for newer, other in permutations([self.MORNING, self.NOON]):
                assert in_every_order([like(newer, made="2026-12-28"), other]).first == newer.name

        @pytest.mark.parametrize("a, b", [
            pytest.param("2026-11-02", "2026-11-02T09:00:00Z", id="a day and a time on it"),
            pytest.param("2026-11-02T08:00:00Z", "2026-11-02T09:00:00Z", id="two times on one day"),
            pytest.param("2026-11", "2026-11-02", id="a month and a day in it"),
            pytest.param("2026", "2026-11", id="a year and a month in it"),
            pytest.param("2026-11-02T20:00:00-05:00", "2026-11-03T01:00:00Z", id="one instant on two days"),
            pytest.param(None, "2026-11-02", id="no day and a day"),
            pytest.param("2026-11-02", None, id="a day and no day"),
            pytest.param(None, None, id="no day at all")])
        def test_leaves_them_to_the_documents(self, a, b):
            """shows the one in the newer document first, and says that they differ"""
            shown = in_every_order([like(june, written=a, made="2026-12-28"), like(november, written=b)])
            assert (shown.lead, shown.status_from, shown.differ) == ("june", "june", {"june", "november"})

        @pytest.mark.parametrize("written", [None, "2026-06-01", "2026"])
        def test_shows_the_one_that_names_the_other_as_its_prior(self, written):
            """shows the one that names the other as its prior prescription first, and still says that they differ"""
            shown = in_every_order([like(june, made="2026-12-28"), like(november, written=written, names_prior="june")])
            assert (shown.lead, shown.status_from, shown.differ) == ("november", "november", {"june", "november"})

        def test_shows_one_where_each_names_the_other(self):
            """shows the one in the newer document where each names the other, or itself, as its prior prescription"""
            shown = in_every_order([like(june, written=None, names_prior="november", made="2026-12-28"),
                                    like(november, written=None, names_prior="june")])
            assert shown.lead == "june"
            assert in_every_order([like(june, names_prior="june")]).first == "june"

        def test_shows_the_latest_day_where_names_run_in_a_ring(self):
            """shows the later written first where a third with no day names it and is named by the earlier one"""
            third = like(june, name="undated", written=None, names_prior="november")
            shown = in_every_order([like(june, names_prior="undated"), november, third])
            assert shown.lead != "june"

    class TestGivenWhatAPersonSaid:
        """given what a person said of the prescriptions"""

        def test_follows_a_before_against_the_written_day(self):
            """shows June's first where a person placed November's before it, and still says that they differ"""
            shown = in_every_order([june, november], befores=[("november", "june")])
            assert (shown.first, shown.differ) == ("june", {"june", "november"})
            assert told([june, november], befores=[("november", "june")]).shown("rdflib") == shown

        def test_keeps_the_before_over_one_written_between(self):
            """keeps June's first where a third was written between the two"""
            september = like(june, name="september", written="2026-09-01")
            assert in_every_order([june, september, november], befores=[("november", "june")]).first == "june"

        def test_shows_a_prescription_written_after_what_they_said_of(self):
            """shows a later prescription first than the ones the Before names, and one the Before says nothing of"""
            december = like(november, name="december", written="2026-12-01")
            assert in_every_order([june, november, december], befores=[("november", "june")]).first == "december"
            september = like(june, name="september", written="2026-09-01")
            assert in_every_order([june, september, november], befores=[("september", "june")]).first == "november"

        def test_holds_no_before_over_a_day_for_one_that_states_none(self):
            """shows November's first where a Before places one with no written day before June's, and says nothing of November"""
            undated = like(june, name="undated", written=None)
            assert in_every_order([undated, june, november], befores=[("undated", "june")]).first == "november"

        @pytest.mark.parametrize("changed, first", [("2026-12-10", "november"), ("2026-11-03", "june")])
        def test_keeps_the_before_until_the_prescription_changed_since(self, changed, first):
            """keeps June's first until November's, stopped and then active, is given as changed since, in every order"""
            given = like(november, made="2026-11-04", changed="2026-11-03")
            later = [like(given, made="2026-11-05", changed="2026-11-02", status="stopped", state="stopped"),
                     like(given, made="2026-12-11", changed=changed)]
            if first == "november":
                later[0] = like(later[0], made="2026-12-02", changed="2026-12-01")
            for order in permutations(later):
                assert in_every_order([like(june, made="2026-06-03", changed="2026-06-02"), given], befores=[("november", "june")],
                                      later=order).first == first

        @pytest.mark.parametrize("made, changed", [("2026-12-01", "2026-06-20"), ("2026-12-11", "2026-12-10")])
        def test_keeps_the_before_where_the_one_placed_last_is_edited(self, made, changed):
            """keeps June's first when June's is edited, whenever that was, in every order"""
            given = [like(june, made="2026-06-03", changed="2026-06-02"), like(november, made="2026-11-04", changed="2026-11-03")]
            edited = like(given[0], made=made, changed=changed, state="edited")
            for order in permutations([edited, like(given[1], made="2026-12-05")]):
                assert in_every_order(given, befores=[("november", "june")], later=order).first == "june"

        def test_keeps_the_before_whichever_revision_it_names(self):
            """keeps June's first where November's had been stopped and active again when the person placed it"""
            november_s = [like(november, made="2026-11-04", changed="2026-11-03"), like(november, made="2026-11-21", changed="2026-11-20"),
                          like(november, made="2026-11-11", changed="2026-11-10", status="stopped", state="stopped")]
            for order in permutations(november_s):
                pod = told([june, *order])
                for revision in pod.saying("november"):
                    judged = copy.deepcopy(pod)
                    (of_june, _), = judged.held[URIRef("urn:x:june")][0].items()
                    judged.judged(CASCADE.Before, revision, of_june, earlier=revision)
                    assert judged.shown().first == "june"

        def test_takes_no_status_from_one_placed_before_another_through_one_that_states_none(self):
            """takes b's status and not a's, where a person placed a's before one that states no status and that before b's"""
            a = like(june, name="a", written=None, made="2026-12-28", changed="2026-12-27")
            b = like(a, name="b", made="2026-06-03", changed="2026-06-02", status="on-hold")
            shown = in_every_order([a, like(a, name="x", status=None), b], befores=[("a", "x"), ("x", "b")])
            assert (shown.lead, shown.status_from, shown.status) == ("b", "b", "paused")

        def test_takes_two_befores_that_disagree_for_none(self):
            """shows November's first where two Befores place each before the other"""
            assert in_every_order([june, november], befores=[("november", "june"), ("june", "november")]).first == "november"

        def test_shows_what_they_entered_first(self):
            """leads with the prescription a person entered, though a document's was written later, and says that they differ"""
            shown = in_every_order([like(november, made="2026-11-03")], entered=[(june, "2026-12-01")])
            assert (shown.first, shown.differ) == ("june", {"june", "november"})

        def test_shows_the_later_of_two_they_entered(self):
            """leads with the later written of two prescriptions a person entered"""
            assert in_every_order([], entered=[(november, "2026-12-01"), (june, "2026-12-02")]).first == "november"

    class TestGivenAPrescriptionThatIsNotActive:
        """given a prescription that is not active beside one that is"""

        @pytest.mark.parametrize("status", ["stopped", "completed", "cancelled", "on-hold"])
        def test_shows_the_active_one_written_later(self, status):
            """shows November's, active, though June's was ended at its source since, and says nothing of a difference"""
            shown = in_every_order([like(june, status=status, made="2026-12-28"), november])
            assert (shown.first, shown.status, shown.differ) == ("november", "active", frozenset())

        def test_leaves_the_order_to_the_documents_where_the_later_is_not_active(self):
            """shows June's, in the newer document, where November's was stopped"""
            shown = in_every_order([like(june, made="2026-12-28"), like(november, status="stopped")])
            assert (shown.first, shown.status, shown.differ) == ("june", "active", frozenset())

        def test_takes_the_status_from_it_beside_a_completed_one_the_person_entered(self):
            """leads with the one the person entered, completed, and takes the status from the document's, active, whichever was
            written or said last, as completed says nothing of whether the medicine is taken"""
            for (entered, document), made in product(((june, november), (november, june)), ("2026-11-20", "2026-12-20")):
                shown = in_every_order([like(document, made=made)], entered=[(like(entered, status="completed"), "2026-12-01")])
                assert (shown.lead, shown.status_from, shown.status) == (entered.name, document.name, "active")
                assert shown.differ == {"june", "november"}

        def test_keeps_the_word_of_a_person_who_entered_that_it_was_stopped(self):
            """leads with the one the person entered, stopped, and takes the status from it, beside one a document gave before as
            active, whichever was written last"""
            for entered, document in ((june, november), (november, june)):
                shown = in_every_order([like(document, made="2026-11-20")], entered=[(like(entered, status="stopped"), "2026-12-01")])
                assert (shown.first, shown.status) == (entered.name, "stopped")

        @pytest.mark.parametrize("changes", [{"intent": "proposal"}, {"not_to_be_taken": True}, {"not_to_be_taken": True, "status": "completed"}],
                                 ids=["a proposal", "one not to be taken", "one not to be taken, over"])
        def test_counts_no_record_that_is_no_prescription_to_take(self, changes):
            """gives no weight to the later written day, or the directions, of what is no prescription to take"""
            shown = in_every_order([like(june, made="2026-12-28"), like(november, **changes)])
            assert (shown.first, shown.differ) == ("june", frozenset())

        def test_compares_no_directions_of_a_lead_that_asked_that_it_not_be_taken(self):
            """says nothing of a difference where the record shown first asked that it not be taken, and no longer does"""
            shown = in_every_order([june], entered=[(like(november, not_to_be_taken=True, status="completed"), "2026-12-01")])
            assert (shown.lead, shown.differ) == ("november", frozenset())

        @pytest.mark.parametrize("status, shows", [("active", "active"), ("stopped", "stopped")])
        def test_takes_no_status_from_a_proposal_beside_an_order(self, status, shows):
            """shows the order's status, where a proposal of the medicine is in the newer document, and never the proposal's"""
            shown = in_every_order([like(june, status=status), like(november, intent="proposal", made="2026-12-28")])
            assert (shown.status_from, shown.status) == ("june", shows)

        def test_shows_a_proposal_alone_as_unknown(self):
            """takes the status of a proposal where the entry holds no other record that states one"""
            assert in_every_order([like(june, status=None), like(november, intent="proposal")]).status == "unknown"

        @pytest.mark.parametrize("asks", [dict(), dict(status=None), dict(intent="proposal"), dict(intent="proposal", status=None)],
                                 ids=["an order", "one of no status", "itself a proposal", "a proposal of no status"])
        @pytest.mark.parametrize("newer", ["june", "november"])
        def test_says_do_not_take_beside_a_proposal(self, asks, newer):
            """says do not take where a request that it not be taken is beside a proposal, whichever document is the newer"""
            shown = in_every_order([like(each, **says, **({"made": "2026-12-28"} if each.name == newer else {})) for each, says in
                                    [(june, {"not_to_be_taken": True, **asks}), (november, {"intent": "proposal"})]])
            assert (shown.status_from, shown.status) == ("june", "do-not-take")

        def test_takes_no_status_from_a_proposal_not_to_take_it_that_was_stopped(self):
            """shows the order as active beside a proposal that it not be taken, since stopped, in the newer document"""
            shown = in_every_order([june, like(november, intent="proposal", not_to_be_taken=True, status="stopped", made="2026-12-28")])
            assert (shown.status_from, shown.status) == ("june", "active")

    class TestGivenAPrescriptionEnteredInError:
        """given a prescription its source has marked entered in error · runtime/currency.feature C6"""

        JUNE = like(june, made="2026-06-03", changed="2026-06-02")
        SEPTEMBER = like(june, name="september", written="2026-09-01", made="2026-09-03", changed="2026-09-02")
        NOVEMBER = like(november, made="2026-11-04", changed="2026-11-03")
        IN_ERROR = like(NOVEMBER, made="2026-12-02", changed="2026-12-01", status="entered-in-error", state="in error")
        JUNE_IN_ERROR = like(JUNE, made="2026-12-20", changed="2026-12-19", status="entered-in-error", state="in error")

        @pytest.mark.parametrize("status", ["entered-in-error", "nullified", "Entered in Error"])
        def test_shows_the_other_where_the_later_is_in_error(self, status):
            """shows June's first, its status and its day, however the source says that November's is in error"""
            shown = in_every_order([self.JUNE, like(self.IN_ERROR, status=status)])
            assert (shown.first, shown.status, shown.differ) == ("june", "active", frozenset())

        def test_shows_the_other_where_the_earlier_is_in_error(self):
            """shows November's first where June's is in error, the last that its source changed"""
            for of_november in (self.NOVEMBER, like(self.NOVEMBER, said="reportedUse", intent=None)):
                shown = in_every_order([self.JUNE_IN_ERROR, of_november])
                assert (shown.first, shown.status, shown.differ) == ("november", "active", frozenset())

        def test_shows_the_one_changed_last_where_both_are_in_error(self):
            """shows the one its source changed last, as entered in error, where no other is left"""
            shown = in_every_order([self.JUNE_IN_ERROR, self.IN_ERROR])
            assert (shown.first, shown.status) == ("june", "entered-in-error")

        def test_shows_it_again_once_it_is_restored(self):
            """shows November's first again where its source took the mark back, whichever document came first"""
            restored = like(self.NOVEMBER, made="2026-12-11", changed="2026-12-10")
            shown = in_every_order([self.JUNE, self.NOVEMBER, self.IN_ERROR, restored])
            assert (shown.first, shown.status, shown.differ) == ("november", "active", {"june", "november"})

        @pytest.mark.parametrize("before", [("june", "november"), ("november", "june")])
        def test_is_not_brought_back_by_a_before(self, before):
            """shows June's first whichever of the two a person placed last, after the mark or before it"""
            assert in_every_order([self.JUNE, self.IN_ERROR], befores=[before]).first == "june"
            assert in_every_order([self.JUNE, self.NOVEMBER], befores=[before], later=[self.IN_ERROR]).first == "june"

        def test_orders_the_others_by_a_before_through_it(self):
            """shows b's where a person placed a's before the one in error and that before b's, though a's changed last"""
            a = like(self.JUNE, name="a", made="2026-12-28", changed="2026-12-27")
            b = like(a, name="b", made="2026-06-03", changed="2026-06-02")
            wrong = like(self.IN_ERROR, name="x", written=a.written)
            through = [("a", "x"), ("x", "b")]
            assert in_every_order([a, wrong, b], befores=through).first == "b"
            assert told([a, wrong, b], befores=through).shown("rdflib").first == "b"
            longer = [("a", "x"), ("x", "y"), ("y", "b")]
            assert in_every_order([a, wrong, like(wrong, name="y"), b], befores=longer).first == "b"
            assert in_every_order([a, wrong, b], befores=[*through, ("b", "a")]).first == "a"

        def test_leaves_the_others_in_their_order(self):
            """shows the last written of the two left, or the one a person's Before places last"""
            three = [self.JUNE, self.SEPTEMBER, self.IN_ERROR]
            assert in_every_order(three).first == "september"
            assert in_every_order(three, befores=[("september", "june")]).first == "june"
            assert in_every_order([self.JUNE, like(self.SEPTEMBER, status="entered-in-error"), self.IN_ERROR]).first == "june"

        def test_keeps_what_the_person_entered_first_but_for_one_in_error(self):
            """leads with the person's own entry, and not with one of theirs in error while another is left"""
            day, wrong = "2026-12-05", like(self.JUNE, status="entered-in-error")
            assert in_every_order([self.IN_ERROR], entered=[(self.JUNE, day)]).first == "june"
            assert in_every_order([self.NOVEMBER], entered=[(wrong, day)]).first == "november"
            assert in_every_order([], entered=[(self.SEPTEMBER, "2026-12-04"), (wrong, day)]).first == "september"
            assert in_every_order([self.IN_ERROR], entered=[(wrong, day)]).first == "june"

        def test_takes_no_status_or_day_from_it_where_the_other_states_none(self):
            """gives a status of unknown and no day, and not those of the one in error, where the other states neither"""
            shown = in_every_order([like(self.JUNE, status=None, written=None), self.IN_ERROR])
            assert (shown.lead, shown.status_from, shown.date_from, shown.status) == ("june", None, None, "unknown")

        @pytest.mark.parametrize("changes", [{"status": "stopped"}, {"status": "cancelled"}, {"status": "not-taken"}, {"not_to_be_taken": True, "status": "active"}],
                                 ids=["stopped", "cancelled", "not taken", "not to be taken"])
        def test_leaves_one_that_says_no_in_another_way(self, changes):
            """shows November's first, the last its source changed, where it asks that it not be taken, and June's, active, where
            November's is over (C6e, 5); and takes the status and the day from June's"""
            shown = in_every_order([self.JUNE, like(self.IN_ERROR, **changes)])
            first = "november" if "not_to_be_taken" in changes else "june"
            assert (shown.lead, shown.status_from, shown.date_from) == (first, "june", "june")

        def test_does_the_same_for_a_dispense(self):
            """shows the other of two dispenses where the later is in error in words that no exclusion reads, by either engine"""
            class Dispenses(Medicine):
                KIND = CASCADE.MedicationDispense

            for engine in ENGINES:
                for order in permutations([like(self.JUNE, status="completed"), like(self.IN_ERROR, status="Entered in error")]):
                    pod = Dispenses()
                    for each in order:
                        pod.file_of(each)
                    shown = pod.shown(engine)
                    assert (shown.lead, shown.status_from, shown.status) == ("june", "june", "completed")

    class TestGivenThreeActivePrescriptions:
        """given three active prescriptions"""

        def test_shows_the_last_written_and_names_each_that_differs(self):
            """shows the last written first and names each whose directions differ from another's"""
            september = like(june, name="september", written="2026-09-01")
            shown = in_every_order([like(june, made="2026-12-28"), like(september, directions=()), november])
            assert (shown.first, shown.differ) == ("november", {"june", "november"})
            assert in_every_order([june, september, november]).differ == {"june", "september", "november"}


    class TestGivenARenewalATaperOrADayToCome:
        """given the harder cases of cascade-vocabulary#889 that nothing above names"""

        def test_shows_the_latest_of_refills_and_lists_nothing(self):
            """shows the latest of three refills with the same directions first, and lists nothing"""
            refills = [like(june, name=f"refill-{month}", written=f"2026-{month}-01", made=f"2026-12-{28 - int(month)}") for month in ("06", "08", "10")]
            shown = in_every_order(refills)
            assert (shown.first, shown.differ) == ("refill-10", frozenset())

        def test_lists_a_taper_written_as_several_prescriptions(self):
            """says that the steps of a taper differ where each is an active prescription of its own"""
            steps = [like(june, name=f"step-{dose}", written="2026-11-02", directions=(dosage(f"{dose} tablets a day", dose, **every(1, "d")),)) for dose in (3, 2, 1)]
            assert in_every_order(steps).differ == {"step-3", "step-2", "step-1"}

        def test_shows_one_written_for_a_day_to_come(self):
            """shows a prescription written for January before that day comes, and says that the two differ"""
            january = like(november, name="january", written="2027-01-04")
            shown = in_every_order([like(june, made="2026-12-28"), january])
            assert (shown.first, shown.differ) == ("january", {"june", "january"})


ONCE = every(1, "d")
TAPER = (dosage("2 tablets a day for a week", 2, dosageSequence=1, **ONCE), dosage("then 1 tablet a day", 1, dosageSequence=2, **ONCE))
ALIKE = {
    "the same words": ([dosage("1 tablet once a day")], [dosage("1 tablet once a day")]),
    "the same words, in other capitals and spaces": ([dosage("Take 1 tablet  once a day")], [dosage("take 1 TABLET once a day ")]),
    "one amount and timing in other words": ([dosage("1 tablet once a day", 1, **ONCE)], [dosage("take one each morning", 1, **ONCE)]),
    "one amount and timing, one side with no words": ([dosage("1 tablet once a day", 1, **ONCE)], [dosage(None, 1, **ONCE)]),
    "one timing code": ([dosage("twice daily", 1, dosageTimingCodeInOtherSystem=BID)], [dosage("morning and night", 1, dosageTimingCodeInOtherSystem=BID)]),
    "24 hours and a day": ([dosage("daily", 1, **every(24, "h"))], [dosage("once a day", 1, **ONCE)]),
    "a week and 7 days": ([dosage("weekly", 1, **every(1, "wk"))], [dosage("every 7 days", 1, **every(7, "d"))]),
    "1 and 1.0": ([dosage("daily", "1", **every(1, "d"))], [dosage("once a day", "1.0", **every(1.0, "d"))]),
    "no times stated in the period, and one": ([dosage("daily", 1, dosageRepeatPeriod=1, dosageRepeatPeriodUnit="d")], [dosage("once a day", 1, **ONCE)]),
    "a unit, and none": ([dosage("daily", 1, **ONCE)], [dosage("once a day", 1, unit=None, **ONCE)]),
    "two dosages in another order": ([dosage("a", 1, dosageWhen="MORN"), dosage("b", 2, dosageWhen="HS")],
                                     [dosage("c", 2, dosageWhen="HS"), dosage("d", 1, dosageWhen="MORN")]),
    "events in another order": ([dosage("a", 1, dosageWhen=["MORN", "HS"])], [dosage("b", 1, dosageWhen=["HS", "MORN"])]),
    "a course that starts on another day": ([dosage("a", 1, dosageBoundsPeriodStart=as_written("2026-06-01"), **ONCE)],
                                            [dosage("b", 1, dosageBoundsPeriodStart=as_written("2026-11-02"), **ONCE)]),
    "a sequence of one, and none": ([dosage("a", 1, dosageSequence=1, **ONCE)], [dosage("b", 1, **ONCE)]),
    "a route beside, in a dosage of its own": ([dosage("a", 1, **ONCE), dosage(None, dosageRouteText="by mouth")], [dosage("b", 1, **ONCE)]),
    "a limit only one states": ([dosage("a", 1, dosageMaxDosePerAdministration=(2, "tablet"), **ONCE)], [dosage("b", 1, **ONCE)]),
    "a taper, twice": (TAPER, TAPER),
    "a taper numbered from 0, and from 1": ([{**step, "dosageSequence": number} for number, step in enumerate(TAPER)], TAPER),
    "a full stop at the end": ([dosage("1 tablet once a day.")], [dosage("1 tablet once a day")]),
    "UCUM annotations in other words": ([dosage("a", 1, "{tbl}", **ONCE)], [dosage("b", 1, "{tablet}", **ONCE)]),
    "the litre's two symbols": ([dosage("a", 5, "ml", **ONCE)], [dosage("b", 5, "mL", **ONCE)]),
    "one amount and timing, with other instructions for the patient": (
        [dosage("a", 1, dosagePatientInstructionText="with food", **ONCE)], [dosage("b", 1, dosagePatientInstructionText="with water", **ONCE)]),
    "the same instructions for the patient, and nothing more": ([dosage(dosagePatientInstructionText="Take one daily.")], [dosage(dosagePatientInstructionText="take one daily")]),
    "a timing code and a timing in elements, in the same words that say no amount": (
        [dosage("as directed", 1, dosageTimingCodeInOtherSystem=QD)], [dosage("as directed", 1, **every(1, "d", 2))]),
    "directions, and none": ([dosage("1 tablet once a day", 1, **ONCE)], []),
    "an amount and no word of when, and both": ([dosage(None, 1)], [dosage("1 tablet once a day", 1, **ONCE)]),
    "as needed, twice, and no word more": ([dosage(None, 1, dosageAsNeeded=True)], [dosage(None, 1, dosageAsNeeded=True)]),
}
DIFFERING = {
    "words, with nothing more": ([dosage("1 tablet once a day")], [dosage("take one daily")]),
    "the amount": (JUNE, NOVEMBER),
    "the amount, in the same words": ([dosage("as directed", 1, **ONCE)], [dosage("as directed", 2, **ONCE)]),
    "a range and a dose": ([dosage("a", 1, **ONCE)], [dosage("b", dosageDoseRangeLow=(1, "tablet"), dosageDoseRangeHigh=(2, "tablet"), **ONCE)]),
    "the instructions for the patient, and nothing more": ([dosage(dosagePatientInstructionText="take one daily")], [dosage(dosagePatientInstructionText="take two daily")]),
    "the instructions for the patient, in the same words beside": (
        [dosage("as directed", dosagePatientInstructionText="take one daily")], [dosage("as directed", dosagePatientInstructionText="take two daily")]),
    "the dose in words, the timing alike in elements": ([dosage("1 tablet", **ONCE)], [dosage("2 tablets", **ONCE)]),
    "an annotation and a unit": ([dosage("a", 5, "{tablet}", **ONCE)], [dosage("b", 5, "mL", **ONCE)]),
    "the unit": ([dosage("a", 5, "mg", **ONCE)], [dosage("b", 5, "mL", **ONCE)]),
    "how often": ([dosage("a", 1, **ONCE)], [dosage("b", 1, **every(1, "d", 2))]),
    "how often at most": ([dosage("a", 1, **ONCE)], [dosage("b", 1, dosageRepeatFrequencyMax=2, **ONCE)]),
    "the event": ([dosage("a", 1, dosageWhen="MORN")], [dosage("b", 1, dosageWhen="NOON")]),
    "the time of day": ([dosage("a", 1, dosageTimeOfDay=Literal("08:00:00", datatype=XSD.time))],
                        [dosage("b", 1, dosageTimeOfDay=Literal("20:00:00", datatype=XSD.time))]),
    "a day of the week": ([dosage("a", 1, dosageDayOfWeek="mon")], [dosage("b", 1, dosageDayOfWeek=["mon", "thu"])]),
    "the timing code": ([dosage("a", 1, dosageTimingCodeInOtherSystem=BID)], [dosage("a", 1, dosageTimingCodeInOtherSystem=QD)]),
    "each day and as needed": ([dosage("a", 1, **ONCE)], [dosage("b", 1, dosageAsNeeded=True, **ONCE)]),
    "each day and as needed, with no words": ([dosage(None, 1, **ONCE)], [dosage(None, 1, dosageAsNeeded=True)]),
    "one timing in words, the amount alike": ([dosage("1 tablet daily", 1)], [dosage("1 tablet twice daily", 1)]),
    "elements, and other words alone": ([dosage("1 tablet once a day", 1, **ONCE)], [dosage("take two")]),
    "elements with no words, and words alone": ([dosage(None, 2, **ONCE)], [dosage("1 tablet once a day")]),
    "the words of the timing": ([dosage(None, 1, dosageTimingCodeText="every morning")], [dosage(None, 1, dosageTimingCodeText="every evening")]),
    "which dose goes with which time": ([dosage("a", 1, dosageWhen="MORN"), dosage("b", 2, dosageWhen="HS")],
                                        [dosage("c", 2, dosageWhen="MORN"), dosage("d", 1, dosageWhen="HS")]),
    "a dosage more": ([dosage("a", 1, dosageWhen="MORN")], [dosage("a", 1, dosageWhen="MORN"), dosage("b", 1, dosageWhen="HS")]),
    "a taper, and its last step": (TAPER, [dosage("1 tablet a day", 1, **ONCE)]),
    "two tapers, one up and one down": (TAPER, [dosage("a", 1, dosageSequence=1, **ONCE), dosage("b", 2, dosageSequence=2, **ONCE)]),
    "the limit": ([dosage("a", 1, dosageMaxDosePerAdministration=(2, "tablet"), **ONCE)],
                  [dosage("b", 1, dosageMaxDosePerAdministration=(4, "tablet"), **ONCE)]),
    "a timing code and a timing in elements, with no words": ([dosage(None, 1, dosageTimingCodeInOtherSystem=BID)], [dosage(None, 1, **ONCE)]),
}


class TestWhenDirectionsDiffer:
    """When an entry says that its active members' directions differ · runtime/currency.feature C6f"""

    @pytest.mark.parametrize("engine", sorted(ENGINES))
    @pytest.mark.parametrize("a, b, differ", [
        *(pytest.param(*pair, False, id=f"alike: {name}") for name, pair in ALIKE.items()),
        *(pytest.param(*pair, True, id=f"differing: {name}") for name, pair in DIFFERING.items())])
    def test_says_so_where_the_amount_or_the_timing_differs(self, engine, a, b, differ):
        """names both prescriptions where the amount or the timing they state differs, and lists nothing where neither does"""
        for first, second in ((a, b), (b, a)) if engine == "oxigraph" else ((a, b),):
            shown = told([like(june, directions=tuple(first)), like(november, directions=tuple(second))]).shown(engine)
            assert shown.differ == ({"june", "november"} if differ else frozenset())

    @pytest.mark.parametrize("a, b", [
        pytest.param(like(on_a_list, made="2026-12-28"), november, id="the list in the newer document"),
        pytest.param(like(on_a_list, directions=NOVEMBER, made="2026-12-28"), june, id="the list with the other dose"),
        pytest.param(like(on_a_list, written="2026-06-01", made="2026-12-28"), november, id="a list that dates the prescription")])
    def test_names_a_list_that_leads_and_the_prescription_it_differs_from(self, a, b):
        """says that a list's directions differ from an active prescription's, where the list leads the entry"""
        shown = in_every_order([a, b])
        assert (shown.lead, shown.status_from, shown.status, shown.differ) == ("list", "list", "active", {"list", b.name})

    def test_names_a_list_behind_a_prescription(self):
        """says so too where the prescription, in the newer document, leads"""
        for each in (on_a_list, like(on_a_list, written="2026-12-01"), like(on_a_list, changed="2026-12-01")):
            shown = in_every_order([each, like(november, made="2026-12-28")])
            assert (shown.lead, shown.status_from, shown.differ) == ("november", "november", {"list", "november"})

    def test_names_two_lists(self):
        """says that the directions of two lists differ, with no prescription beside them"""
        other = like(on_a_list, name="other", directions=NOVEMBER)
        assert in_every_order([on_a_list, other]).differ == {"list", "other"}
        assert in_every_order([on_a_list, other, november]).differ == {"list", "other", "november"}

    @pytest.mark.parametrize("kind", [{"said": "reportedUse", "intent": None}, {"intent": "plan"}], ids=["a report of its use", "self-prescribed"])
    def test_names_what_the_person_entered(self, kind):
        """says that what a person entered differs from a prescription, and leads with it"""
        entered = like(on_a_list, name="entered", **{"said": "prescribed", **kind})
        shown = in_every_order([november], entered=[(entered, "2026-12-01")])
        assert (shown.lead, shown.differ) == ("entered", {"entered", "november"})

    def test_names_a_medicine_a_document_reports_as_self_prescribed(self):
        """compares a request whose intent is plan, as US Core reports a medicine the person takes with no order"""
        reported = like(june, name="reported", written=None, intent="plan", made="2026-12-28")
        assert in_every_order([reported, november]).differ == {"reported", "november"}

    @pytest.mark.parametrize("changes", [
        pytest.param({"directions": ()}, id="no directions"),
        pytest.param({"directions": NOVEMBER}, id="the same directions"),
        pytest.param({"directions": (dosage("take two each morning", 2, **every(24, "h")),)}, id="the same directions in other words"),
        *(pytest.param({"status": status}, id=status) for status in ("completed", "stopped", "not-taken", "entered-in-error", "on-hold"))])
    def test_lists_nothing_for_a_list_that_says_no_other(self, changes):
        """lists nothing for a list that states no directions, the same ones, or that the medicine is not being taken"""
        assert in_every_order([like(on_a_list, made="2026-12-28", **changes), november]).differ == frozenset()
        entered = like(on_a_list, name="entered", **changes)
        assert in_every_order([november], entered=[(entered, "2026-12-01")]).differ == frozenset()

    @pytest.mark.parametrize("a", [
        pytest.param(like(on_a_list, status=None), id="a list with no status"),
        pytest.param(like(on_a_list, status="unknown"), id="a list of status unknown"),
        pytest.param(like(on_a_list, status="intended"), id="a list of what the person intends to take"),
        pytest.param(like(june, name="list", written=None, status="completed"), id="a completed request of no written day"),
        pytest.param(like(november, name="list", written="2026-12-01", directions=JUNE, status="completed"), id="a completed request written later")])
    def test_names_a_lead_whose_status_says_neither(self, a):
        """says that the lead's directions differ from an active prescription's where the lead's own class is unknown, and
        lists nothing where the same member is behind the prescription"""
        shown = in_every_order([like(a, made="2026-12-28"), november])
        assert (shown.lead, shown.differ) == ("list", {"list", "november"})
        behind = like(a, made="2026-12-10", written=a.written and "2026-10-01")
        shown = in_every_order([behind, like(november, made="2026-12-28")])
        assert (shown.lead, shown.differ) == ("november", frozenset())

    def test_names_what_the_person_entered_with_no_status(self):
        """compares a person's own entry that states no status, as it leads"""
        shown = in_every_order([november], entered=[(like(on_a_list, name="entered", status=None), "2026-12-01")])
        assert (shown.lead, shown.differ) == ("entered", {"entered", "november"})

    def test_compares_no_other_member_whose_status_says_neither(self):
        """compares the lead with the active members alone, and names no other member of class unknown"""
        first, other = like(on_a_list, status=None, made="2026-12-28"), like(on_a_list, name="other", status=None, directions=TAPER)
        assert in_every_order([first, other]).differ == frozenset()
        assert in_every_order([first, other, november]).differ == {"list", "november"}

    @pytest.mark.parametrize("changes", [
        *(pytest.param({"status": status}, id=status) for status in ("stopped", "on-hold", "cancelled")),
        pytest.param({"status": None, "not_to_be_taken": True}, id="no status, and not to be taken"),
        pytest.param({"status": None, "intent": "proposal"}, id="no status, and a proposal")])
    def test_lists_nothing_for_a_lead_that_is_not_to_be_followed(self, changes):
        """lists nothing where the lead is negative or a proposal, or where the newest is stopped, paused or cancelled, and so
        does not lead"""
        shown = in_every_order([like(june, written=None, made="2026-12-28", **changes), november])
        assert (shown.lead, shown.differ) == ("june" if changes["status"] is None else "november", frozenset())

    def test_lists_nothing_for_a_taper_in_one_prescription(self):
        """lists nothing for one prescription whose dosages are the steps of a taper"""
        assert in_every_order([like(june, directions=TAPER)]).differ == frozenset()

    def test_lists_nothing_for_two_records_of_one_prescription(self):
        """lists nothing for two records of one prescription, the one in elements and the other worded otherwise"""
        copy = like(june, name="copy", directions=(dosage("take one tablet by mouth daily", 1, **every(24, "h")),))
        assert in_every_order([june, copy]).differ == frozenset()


MEANINGS = {"one a day": (1, ONCE), "two a day": (2, ONCE), "one twice a day": (1, every(1, "d", 2)), "one at night": (1, {"dosageWhen": "HS"})}


class Prescribed:
    """Random prescriptions of one medicine and lists that hold it, some with no directions, and at times one that the
    person entered or a person's Before, or two in a chain. What each means is drawn first, then how it
    is written, so what the entry must say is known with no query."""
    DAYS = ["2026-01-05", "2026-01-06", "2026-03-31", "2026-04-01", "2026-06-01", None]

    def __init__(self, rng):
        self.meant, self.worded, self.prescriptions = {}, {}, []
        for name in rng.sample("abcd", rng.choice([2, 2, 3, 3, 4])):
            meaning = rng.choice(list(MEANINGS))
            words = f"{meaning}{rng.choice(['', ', as told'])}"
            dose, timing = MEANINGS[meaning]
            in_elements = rng.random() < 0.6
            self.meant[name], self.worded[name] = in_elements and meaning, words
            listed = rng.random() < 0.3
            day = rng.choice(self.DAYS)
            self.prescriptions.append(Prescription(
                name, day and day + rng.choice(["", "", "T09:00:00Z", "T21:00:00Z"]),
                () if rng.random() < 0.1 else (dosage(words, dose, **timing) if in_elements else dosage(words),), rng.choice(["active", "active", "active", "stopped", "completed", "entered-in-error", None]),
                made=f"2026-{rng.randint(7, 9):02}-{rng.randint(1, 28):02}",
                changed=rng.choice([None, f"2026-0{rng.randint(1, 6)}-15"]),
                names_prior=rng.choice([None, None, *"abcd"]),
                **({"said": "reportedUse", "intent": None} if listed else {})))
        names = [each.name for each in self.prescriptions]
        self.entered = [(self.prescriptions[0], "2026-12-01")] if rng.random() < 0.25 else []
        self.befores = [tuple(rng.sample(names, 2))] if not self.entered and rng.random() < 0.3 else []
        orders = list(permutations(self.prescriptions[len(self.entered):]))
        self.orders = rng.sample(orders, min(4, len(orders)))
        others = [name for name in names if self.befores and name not in self.befores[0]]
        if others and rng.random() < 0.6:
            self.befores.append((self.befores[0][1], rng.choice(others)))

    def __repr__(self):
        return f"{self.prescriptions} {self.entered} {self.befores}"

    def shown(self, order):
        return told(order, self.entered, self.befores).shown()

    def active(self):
        return [each for each in self.prescriptions if each.status == "active"]

    def left(self):
        """The names of the members in the running: those not entered in error, or all where each is."""
        return {each.name for each in self.prescriptions if each.status != "entered-in-error"} or {each.name for each in self.prescriptions}

    def giving_status(self):
        """The names of the members in the running that may give the status: each that states one, but for a completed
        prescription while another in the running is active, as it says nothing of whether the medicine is taken."""
        stating = [each for each in self.prescriptions if each.name in self.left() and each.status]
        active = any(each.status == "active" for each in stating)
        return {each.name for each in stating if not (active and (each.status, each.said) == ("completed", "prescribed"))}

    def placed(self):
        """Each pair a person's Befores order, directly or through others."""
        return {*self.befores, *((first, last) for first, middle in self.befores for again, last in self.befores if middle == again)}

    def compared(self, lead):
        """The members whose directions count: the active ones, and the lead where its status says neither, as none says,
        and as completed does of a request alone."""
        return [each for each in self.prescriptions if each.status == "active" or each.name == lead
                and (each.status is None or (each.status, each.said) == ("completed", "prescribed"))]

    def differ(self, a, b):
        """Whether two members' directions differ: never where one has none, in meaning where both are in elements, else
        in words."""
        if not a.directions or not b.directions:
            return False
        if self.meant[a.name] and self.meant[b.name]:
            return self.meant[a.name] != self.meant[b.name]
        return self.worded[a.name] != self.worded[b.name]


class TestWhatNoOrderOfImportChanges:
    """What an entry of several prescriptions shows, in any order of import · runtime/currency.feature C6e, C6f"""

    @pytest.mark.parametrize("seed", range(30))
    def test_shows_the_last_written_and_says_what_differs(self, seed):
        """shows one answer for every order of import, none entered in error while another is not, of the others what the
        person entered first, but for the status of a completed prescription beside an active record, else no active
        prescription behind an earlier one unless a person said so, and a difference exactly where two members that count have one, a list's
        or the person's own included, which no choice of the first depends on"""
        story = Prescribed(random.Random(seed))
        shown = {story.shown(order) for order in story.orders}
        assert len(shown) == 1, story
        shown, by_name = shown.pop(), {each.name: each for each in story.prescriptions}
        for first, running in ((shown.lead, story.left()), (shown.status_from, story.giving_status())):
            befores = [before for before in story.placed() if running.issuperset(before)]
            if not running:
                assert first is None, story
                continue
            assert first in running and first not in [earlier for earlier, _ in befores], story
            if story.entered and story.entered[0][0].name in running:
                assert first == story.entered[0][0].name, story
            elif first not in [later for _, later in befores] and by_name[first].written and by_name[first].said == "prescribed":
                assert not [each for each in story.active() if each.said == "prescribed" and each.written and each.written[:10] > by_name[first].written[:10]], story
        assert shown.differ == {each.name for pair in combinations(story.compared(shown.lead), 2) if story.differ(*pair) for each in pair}, story
        same = [like(each, directions=JUNE) for each in story.prescriptions]
        assert told(same[len(story.entered):], [(same[0], day) for _, day in story.entered], story.befores).shown().lead == shown.lead, story
