"""When one record of a condition says that it is over and another that it is active: whether the condition is among the
active ones and which word its entry carries; nothing is asked. In both orders of import and under either's name."""

from dataclasses import replace
from itertools import permutations, product

import pytest
from rdflib import XSD, Literal, URIRef

from contract import CASCADE, PROV, query
from test_allergies_called_over import Allergies, Reads, active, over
from test_entry_disagreements import name_of
from test_newest_document import EVERYDAY, time

AUGUST, OCTOBER, NOVEMBER, DECEMBER = "2026-08-05", "2026-10-05", "2026-11-05", "2026-12-05"
# The pod's imports start on 2, 3, 4... June 2026: the person speaks between two of them.
MARCH, APRIL, MAY = "2026-03-05", "2026-04-05", "2026-05-05"
AFTER_NONE, AFTER_ONE, AFTER_TWO, AFTER_THREE = (f"2026-06-0{day}T12:00:00Z" for day in (1, 2, 3, 4))


class Conditions(Allergies):
    OF, NAMED = CASCADE.ProblemOrDiagnosis, (CASCADE.conditionName, Literal("Heart failure"))

    def says(self, name, each, custodian=None, again=False):
        """As an allergy's, and a state that gives a name of its own has that one alone."""
        super().says(name, each, custodian, again)
        if any(term == "conditionName" for term, _ in each.more):
            self.triples -= {(s, p, o) for s, p, o in self.triples if (p, o) == self.NAMED and s == URIRef(f"urn:x:version:{self.worded[name].replace(' ', '-')}")}

    def enters(self, name, status, day, written=None):
        """What a person enters of the condition themselves; written later than said, where it was put in with its day (A12, D1a)."""
        super().enters(name, status, day)
        if written:
            revision = URIRef(f"urn:x:entered-{day}")
            self.triples -= {each for each in self.triples if each[:2] == (revision, PROV.generatedAtTime)}
            self.add((revision, PROV.generatedAtTime, time(written)))


def typed(day):
    return Literal(day, datatype={4: XSD.gYear, 7: XSD.gYearMonth}.get(len(day), XSD.date))


def began(day, *, ended=None):
    return (("onsetDate", typed(day)), *((("abatementDate", typed(ended)),) if ended else ()))


def flagged(status, names="ab"):
    """Listed among the current ones with the word, and not asked about."""
    return Reads(status, True, names)


def visit(day=None, **more):
    """A visit's diagnosis, which gives the condition no clinical status."""
    return replace(active(day, **more), status=None)


def coded(*codes):
    return tuple(("conditionCode", URIRef(code if code.startswith("http") else f"https://ns.cascadeprotocol.org/codes/{code}")) for code in codes)


def called(name, *codes):
    return (("conditionName", name), *coded(*codes))


def led(pod):
    """The record the one entry is led by, and the date it shows."""
    store = pod.derived("oxigraph", EVERYDAY)
    [lead] = {name_of(o) for _, p, o in store.triples() if p == URIRef(CASCADE + "leadMember")}
    [row] = store.select(query("reads/entries.rq"))
    return lead, row.get("date")


KNEE = "http://snomed.info/id/239873007"
LEFT, RIGHT = called("Osteoarthritis of left knee", KNEE, "icd10cm/M17.12"), called("Osteoarthritis of right knee", KNEE, "icd10cm/M17.11")
ACTIVE, OVER, UNSTATED = Reads("active", True), Reads("resolved", False), Reads("None", False)
IN_2020, IN_JUNE = began("2019-03-01", ended="2020-04-01"), began("2026-06-01")

# Each pair, and what the entry reads; where no time orders the two its status is by a name, and is not checked.
PAIRS = {
    "active in October and resolved in November": (active(OCTOBER), over(NOVEMBER), flagged("resolved")),
    "active in October and inactive in November": (active(OCTOBER), over(NOVEMBER, "inactive"), flagged("inactive")),
    "active in October and in remission in November": (active(OCTOBER), over(NOVEMBER, "remission"), flagged("remission")),
    "a recurrence in October and resolved in November": (over(OCTOBER, "recurrence"), over(NOVEMBER), flagged("resolved")),
    "a relapse in October and in remission in November": (over(OCTOBER, "relapse"), over(NOVEMBER, "remission"), flagged("remission")),
    "resolved in October and active in November": (active(NOVEMBER), over(OCTOBER), ACTIVE),
    "resolved in October and a recurrence in November": (over(NOVEMBER, "recurrence"), over(OCTOBER), Reads("recurrence", False)),
    "of one day": (active(OCTOBER), over(OCTOBER), flagged("any")),
    "active with no date and resolved in October": (active(), over(OCTOBER), flagged("resolved")),
    "active in October and resolved with no date": (active(OCTOBER), over(), flagged("active")),
    "resolved in both": (over(OCTOBER), over(NOVEMBER), OVER),
    "no status and no days in October, and resolved in November": (visit(OCTOBER), over(NOVEMBER), flagged("resolved")),
    "no status, begun in June, and resolved with no end in November": (visit(OCTOBER, more=IN_JUNE), over(NOVEMBER), flagged("resolved")),
    "no status and no days in October, and over in 2020": (visit(OCTOBER), over(NOVEMBER, more=IN_2020), flagged("resolved")),
    "no status, begun in June, and over in 2020": (visit(OCTOBER, more=IN_JUNE), over(NOVEMBER, more=IN_2020), UNSTATED),
    "no status, begun in June, in the newer document, and over in 2020": (visit(NOVEMBER, more=IN_JUNE), over(OCTOBER, more=IN_2020), UNSTATED),
    "no status, begun before the other ended": (visit(OCTOBER, more=began("2019-05-01")), over(NOVEMBER, more=IN_2020), OVER),
    "no status, begun the day the other ended": (visit(OCTOBER, more=began("2020-04-01")), over(NOVEMBER, more=IN_2020), OVER),
    "no status, begun in the year the other ended": (visit(OCTOBER, more=began("2020")), over(NOVEMBER, more=IN_2020), flagged("resolved")),
    "no status, with an end of its own, and resolved": (visit(OCTOBER, more=began("2026-06-01", ended="2026-06-09")), over(NOVEMBER), OVER),
    "active, begun in June with an end of its own, and over in 2020": (
        active(OCTOBER, more=began("2026-06-01", ended="2026-06-09")), over(NOVEMBER, more=IN_2020), flagged("resolved")),
    "refuted, begun in June, and over in 2020": (
        active(OCTOBER, more=(*IN_JUNE, ("verificationStatus", "refuted"))), over(NOVEMBER, more=IN_2020), OVER),
    "refuted in October, and resolved in November": (active(OCTOBER, more=(("verificationStatus", "refuted"),)), over(NOVEMBER), OVER),
    "one episode, which the other says has ended": (
        active(OCTOBER, more=began("2024-03-01")), over(NOVEMBER, more=began("2024-03-01", ended="2026-09-01")), flagged("resolved")),
    "an episode that began after the other had ended": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), ACTIVE),
    "an episode that began after the other, of no known onset, had ended": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")[1:]), ACTIVE),
    "an episode that began the day the other ended": (
        active(OCTOBER, more=began("2024-04-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), flagged("resolved")),
    "an episode that began in the year the other ended": (
        active(OCTOBER, more=began("2024-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024")), flagged("resolved")),
    "an episode that began in the month after the other ended": (
        active(OCTOBER, more=began("2024-05")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04")), ACTIVE),
    "an episode beside one that ended before it began": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2025-03-01", ended="2024-04-01")), flagged("resolved")),
    "an episode of no known onset beside one that ended": (
        active(OCTOBER), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), flagged("resolved")),
    "an episode beside an older one of no known end": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2024-03-01")), flagged("resolved")),
}
CASES = [pytest.param(one, other, reads, swapped, turned, id=f"{name}, {'ba'[not swapped]} first named{', turned' if turned else ''}")
         for name, (one, other, reads) in PAIRS.items() for swapped, turned in product([False, True], repeat=2)]


def told(*files, turned=False):
    """Each of the files: a record's name, what it says and its document's custodian."""
    pod = Conditions()
    for name, each, custodian in reversed(files) if turned else files:
        pod.says(name, each, custodian=custodian)
    pod.joins(*sorted({name for name, _, _ in files}))
    return pod


def shown(pod, expected, engine="oxigraph"):
    found = pod.allergy(engine)
    return found if expected.status != "any" else replace(found, status="any")


class TestAConditionOneRecordSaysIsOver:
    """A condition one record says is over · queries/derivations/active-allergies-with-one-over.rq,
    active-allergies-beside-one-over.rq, active-conditions-their-source-ended-since.rq, allergies-listed-as-active.rq, queries/reads/

    @rule currency C6h
    """

    class TestGivenTwoRecords:
        """given two hospitals' records of one condition"""

        @pytest.mark.parametrize("one, other, reads, swapped, turned", CASES)
        def test_reads_as_the_table_says(self, one, other, reads, swapped, turned):
            """reads as the table says, in either order of import and under either name, and asks nothing"""
            one_name, other_name = "ba" if swapped else "ab"
            assert shown(told((one_name, one, "north"), (other_name, other, "south"), turned=turned), reads) == reads

        @pytest.mark.parametrize("one, other, reads", PAIRS.values(), ids=PAIRS)
        def test_reads_the_same_on_rdflib(self, one, other, reads):
            """reads the same on rdflib too"""
            assert shown(told(("a", one, "north"), ("b", other, "south")), reads, "rdflib") == reads

    class TestGivenOneHospitalThatChangedItsMind:
        """given one hospital that said active, and then over"""

        @pytest.mark.parametrize("later", ["a", "b"], ids=["the same record", "a record of another name"])
        @pytest.mark.parametrize("turned", [False, True])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_leaves_the_list_unmarked(self, later, turned, engine):
            """leaves the list, unmarked, when its own later document says that it is over"""
            files = (("a", active(OCTOBER), "north"), (later, over(NOVEMBER), "north"))
            pod = Conditions()
            for name, each, custodian in reversed(files) if turned else files:
                pod.says(name, each, custodian=custodian)
            if later == "b":
                pod.joins("a", "b")
            assert pod.allergy(engine) == OVER

        @pytest.mark.parametrize("one, other", [
            (active(OCTOBER), over(OCTOBER)), (active(), over(NOVEMBER)), (active(OCTOBER), over()),
            (active(changed=OCTOBER), over(changed=NOVEMBER))],
            ids=["of one day", "active with no date", "over with no date", "two records a server still gives"])
        @pytest.mark.parametrize("turned", [False, True])
        def test_marks_it_where_no_later_document_says_so(self, one, other, turned):
            """keeps it listed, marked, where no later document of the hospital says it: a change time is the record's own, and the other still stands"""
            read = told(("a", one, "north"), ("b", other, "north"), turned=turned).allergy()
            assert (read.listed, read.marked, read.asked) == (True, "ab", "")

        @pytest.mark.parametrize("end, onset, reads", [
            ("2018-06-01", None, flagged("resolved")), ("2018", None, flagged("resolved")), ("2026-10-04", None, flagged("resolved")),
            (OCTOBER, None, OVER), ("2026-10-20", None, OVER), ("2018-06-01", "2017-01-01", OVER), ("2016-06-01", None, OVER)],
            ids=["an episode before", "one that ended in a year before", "one that ended the day before", "the end is that day", "the end is after that day",
                 "the active one has the same onset", "no end that can be, before its own onset"])
        @pytest.mark.parametrize("names, engine", [("ab", "oxigraph"), ("ba", "oxigraph"), ("ab", "rdflib")])
        def test_marks_it_where_what_ended_is_an_episode_before(self, end, onset, reads, names, engine):
            """keeps it listed, marked, where the active record gives no onset and the episode that is over had ended before the document that said active"""
            pod = told((names[0], active(OCTOBER, more=began(onset) if onset else ()), "north"),
                       (names[1], over(NOVEMBER, more=began("2017-01-01", ended=end)), "north"))
            assert pod.allergy(engine) == reads

        def test_marks_it_where_its_latest_document_says_both(self):
            """keeps it listed, marked, where its latest document gives the active one again beside the one that is over"""
            pod = told(("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "north"))
            pod.says("a", active(NOVEMBER), custodian="north", again=True)
            read = pod.allergy()
            assert (read.listed, read.marked, read.asked) == (True, "ab", "")

        @pytest.mark.parametrize("files", list(permutations([
            ("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "north"), ("c", active(AUGUST), "south")])))
        def test_marks_another_hospitals_older_active(self, files):
            """keeps it listed, marked, beside another hospital's older active one, and names not what the first took back"""
            assert told(*files).allergy() == flagged("resolved", "bc")

        @pytest.mark.parametrize("files", list(permutations([
            ("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "north"), ("c", active(DECEMBER), "south")])))
        def test_follows_another_hospitals_later_active(self, files):
            """reads active, unmarked, when another hospital's later document says so, be it a repeat (C6)"""
            assert told(*files).allergy() == ACTIVE

        def test_lists_an_episode_that_began_since(self):
            """lists it, unmarked, where another that is active began after the one that is over had ended"""
            assert told(("a", active(OCTOBER, more=began("2024-03-01")), "north"), ("b", over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), "north"),
                        ("c", active(OCTOBER, more=began("2026-09-01")), "south")).allergy() == ACTIVE

    class TestGivenAnIllnessThatCameBack:
        """given a list that says that it was over in 2020, and a record of it that began since"""

        @pytest.mark.parametrize("status, reads", [("active", ACTIVE), (None, UNSTATED)], ids=["active", "no status"])
        @pytest.mark.parametrize("listed, seen", [(OCTOBER, OCTOBER), (NOVEMBER, OCTOBER), (OCTOBER, NOVEMBER)],
                                 ids=["of one day", "the list's file newer", "the visit's file newer"])
        @pytest.mark.parametrize("names", ["ab", "ba"])
        @pytest.mark.parametrize("turned", [False, True])
        def test_reads_as_the_later_record_says(self, status, reads, listed, seen, names, turned):
            """reads as the later record says, unmarked, and takes its date from it, in any order of one hospital's files"""
            pod = told((names[0], over(listed, more=IN_2020), "north"), (names[1], replace(visit(seen, more=IN_JUNE), status=status), "north"), turned=turned)
            assert pod.allergy() == reads
            [row] = pod.derived("oxigraph", EVERYDAY).select(query("reads/entries.rq"))
            assert str(row.get("date")) == "2026-06-01"

        @pytest.mark.parametrize("files", list(permutations([
            ("a", over(NOVEMBER, more=IN_2020), "north"), ("b", visit(OCTOBER, more=IN_JUNE), "north"), ("c", over(NOVEMBER, more=began("2026-06-01", ended="2026-07-01")), "south")])))
        def test_reads_over_once_that_episode_is(self, files):
            """is over again, unmarked, once a record says when that episode ended"""
            assert told(*files).allergy() == OVER

        @pytest.mark.parametrize("status, reads", [("active", ACTIVE), (None, UNSTATED)], ids=["active", "no status"])
        def test_puts_aside_what_the_person_entered_of_the_old_one(self, status, reads):
            """reads as the hospital's later record says where the person entered that the earlier one was over"""
            pod = told(("a", replace(visit(OCTOBER, more=IN_JUNE), status=status), "north"))
            pod.enters("b", "resolved", NOVEMBER)
            pod.add(*((URIRef("urn:x:version:b-entered"), CASCADE[term], value) for term, value in IN_2020))
            pod.joins("a", "b")
            assert pod.allergy() == reads

        def test_follows_a_before(self):
            """reads over where the person says that the later record's state is the older one"""
            pod = told(("a", active(OCTOBER, more=IN_JUNE), "north"), ("b", over(NOVEMBER, more=IN_2020), "south"))
            pod.is_placed_before("a", "b")
            assert pod.allergy() == OVER

    class TestGivenTwoSides:
        """given one that is over and one that is active, of one broad code, and a name of the left and one of the right"""

        @pytest.mark.parametrize("ended, custodian, marked", [
            (over(NOVEMBER, more=RIGHT), "north", "ab"), (over(NOVEMBER, "remission", more=RIGHT), "north", "ab"), (over(OCTOBER, more=RIGHT), "north", "ab"),
            (over(NOVEMBER, more=RIGHT), "south", "ab"), (over(more=RIGHT), "north", "ab"), (over(AUGUST, more=RIGHT), "north", ""),
            (over(NOVEMBER, more=(*RIGHT, *began("2019-03-01", ended="2026-10-20"))), "north", "ab")],
            ids=["in its hospital's next file", "in remission there", "in the same file", "in another hospital's next file", "in a file of no date", "in a file before",
                 "with days of its own"])
        @pytest.mark.parametrize("names, turned, engine", [
            *product(["ab", "ba"], [False, True], ["oxigraph"]), ("ab", False, "rdflib")])
        def test_reads_as_the_active_one(self, ended, custodian, marked, names, turned, engine):
            """reads active, listed, by the active one's record and with its date or none, in any order of import"""
            pod = told((names[0], active(OCTOBER, more=LEFT), "north"), (names[1], ended, custodian), turned=turned)
            assert pod.allergy(engine) == Reads("active", True, marked)
            assert led(pod) == (names[0], None)

        @pytest.mark.parametrize("one, other", [
            ("Otitis media, left ear", "Otitis media, right ear"), ("RIGHT HEART FAILURE", "left heart failure"),
            ("Breast cancer (Left)", "Right-sided breast cancer")])
        @pytest.mark.parametrize("turned", [False, True])
        def test_reads_the_side_in_any_letter_case(self, one, other, turned):
            """stays active whatever the codes, where each name has one side as a word of its own"""
            for goes, ended in ((one, other), (other, one)):
                pod = told(("a", active(OCTOBER, more=called(goes, KNEE)), "north"), ("b", over(NOVEMBER, more=called(ended, KNEE)), "north"), turned=turned)
                assert pod.allergy() == Reads("active", True, "ab")

        @pytest.mark.parametrize("one, other", [
            (LEFT, LEFT), (called("Osteoarthritis of knee", KNEE, "icd10cm/M17.9"), RIGHT), (LEFT, called("Osteoarthritis of knee", KNEE, "icd10cm/M17.9")),
            (called("Bilateral osteoarthritis of knees", KNEE, "icd10cm/M17.0"), RIGHT), (called("Arthritis of left and right knee", KNEE), RIGHT),
            (called("Cleft lip", KNEE), called("Bright red rash on the right", KNEE)), (coded(KNEE, "icd10cm/M17.12"), coded(KNEE, "icd10cm/M17.11")),
            (called("Normal pregnancy, first trimester", "http://snomed.info/id/77386006", "icd10cm/Z34.01"),
             called("Normal pregnancy, third trimester", "http://snomed.info/id/77386006", "icd10cm/Z34.03"))],
            ids=["one side", "the active one has none", "the one that is over has none", "both sides of the active one", "both words", "no word of its own",
                 "a side in the codes alone", "two codes of one pregnancy"])
        @pytest.mark.parametrize("turned", [False, True])
        def test_ends_one_not_of_the_other_side(self, one, other, turned):
            """is over, unmarked, as its hospital's next file says, where the names do not state opposite sides"""
            assert told(("a", active(OCTOBER, more=one), "north"), ("b", over(NOVEMBER, more=other), "north"), turned=turned).allergy() == OVER

        def test_ends_a_record_by_its_own_next_state(self):
            """is over once the record's own source says so, under whatever name"""
            pod = told(("a", active(OCTOBER, more=LEFT), "north"))
            pod.says("a", over(NOVEMBER, more=RIGHT), custodian="north")
            assert pod.allergy() == OVER

        @pytest.mark.parametrize("files", list(permutations([
            ("a", active(OCTOBER, more=LEFT), "north"), ("b", over(NOVEMBER, more=LEFT), "north"), ("c", over(DECEMBER, more=RIGHT), "south")])))
        def test_is_over_once_each_is(self, files):
            """is over, unmarked, once the active one's own hospital has ended that side"""
            assert told(*files).allergy() == OVER

        @pytest.mark.parametrize("files", list(permutations([
            ("a", active(AUGUST, more=called("Osteoarthritis of knee", KNEE)), "north"), ("b", over(NOVEMBER, more=LEFT), "north"), ("c", active(OCTOBER, more=RIGHT), "north")])))
        def test_reads_as_the_one_of_the_other_side_that_is_active(self, files):
            """stays active beside a closed one of the other side, and one of no side names no more than its hospital took back"""
            pod = told(*files)
            assert pod.allergy() == Reads("active", True, "bc")

        def test_follows_what_the_person_said(self):
            """follows a person's Before, and what they entered as over with the active one before them"""
            files = ("a", active(OCTOBER, more=LEFT), "north"), ("b", over(NOVEMBER, more=RIGHT), "south")
            pod = told(*files)
            pod.is_placed_before("a", "b")
            assert pod.allergy() == OVER
            pod = told(*files)
            pod.enters("c", "resolved", DECEMBER)
            pod.joins("a", "b", "c")
            assert pod.allergy() == OVER

    class TestGivenWhatAPersonSaid:
        """given what a person said"""

        @pytest.mark.parametrize("turned", [False, True])
        @pytest.mark.parametrize("status, reads", [("active", ACTIVE), ("resolved", OVER)])
        def test_follows_what_they_entered_last(self, status, reads, turned):
            """follows, unmarked, what they entered of their own condition after the hospitals' records"""
            files = [("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "south")]
            pod = Conditions()
            for name, each, custodian in reversed(files) if turned else files:
                pod.says(name, each, custodian=custodian)
            pod.enters("c", status, DECEMBER)
            pod.joins("a", "b", "c")
            assert pod.allergy() == reads

        def test_marks_hospitals_that_disagree_after_an_older_entry(self):
            """marks two hospitals' records that disagree after what the person entered as active, and names theirs too"""
            pod = told(("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "south"))
            pod.enters("c", "active", AUGUST)
            pod.joins("a", "b", "c")
            assert pod.allergy() == flagged("resolved", "abc")

        @pytest.mark.parametrize("names, status, engine", [
            *product(["ab", "ba"], ["resolved", "inactive", "remission"], ["oxigraph"]), ("ab", "resolved", "rdflib")])
        @pytest.mark.parametrize("before", [True, False], ids=["they spoke first", "the clinic's came in first"])
        def test_keeps_what_they_entered_as_active(self, names, status, before, engine):
            """keeps one the person entered as active listed, marked, when a clinic's later record says that it is over"""
            pod, (own, clinic) = Conditions(), names
            if before:
                pod.enters(own, "active", AFTER_NONE)
            pod.says(clinic, over(DECEMBER, status), custodian="south")
            if not before:
                pod.enters(own, "active", AFTER_ONE)
            pod.joins(*names)
            assert pod.allergy(engine) == flagged(status)

        def test_reads_no_word_of_an_entry_with_no_status(self):
            """marks none where the person entered it with no status: they did not say that it is active"""
            pod = told(("a", over(DECEMBER), "south"))
            pod.enters("b", "active", AFTER_ONE)
            pod.triples -= {each for each in pod.triples if each[:2] == (URIRef("urn:x:version:b-entered"), CASCADE.clinicalStatus)}
            pod.joins("a", "b")
            assert pod.allergy() == OVER

        @pytest.mark.parametrize("came", [active(APRIL), active(), active(changed=APRIL), visit(APRIL)], ids=["of April", "of no day", "changed in April", "a visit's, of no status"])
        @pytest.mark.parametrize("names, engine", [("ab", "oxigraph"), ("ba", "oxigraph"), ("ab", "rdflib")])
        def test_marks_an_active_record_that_came_in_after_they_spoke(self, came, names, engine):
            """keeps it listed, marked, when a record they had not seen says active, though it is older than their own word; and no more once they enter it again"""
            pod, (own, hospital) = Conditions(), names
            pod.enters(own, "resolved", AFTER_NONE)
            pod.says(hospital, came, custodian="north")
            pod.joins(*names)
            assert pod.allergy(engine) == flagged("resolved")
            pod.enters("c", "resolved", AFTER_ONE)
            pod.joins("a", "c")
            assert pod.allergy(engine) == OVER

        @pytest.mark.parametrize("came", [active(APRIL), active(), active(changed=APRIL), visit(APRIL)], ids=["of April", "of no day", "changed in April", "a visit's, of no status"])
        def test_follows_them_over_a_record_they_had(self, came):
            """follows, unmarked, their word over a record the pod held when they spoke, also once another says with them that it is over"""
            pod = told(("a", came, "north"))
            pod.enters("b", "resolved", AFTER_ONE)
            pod.joins("a", "b")
            assert pod.allergy() == OVER
            pod.says("a", came, custodian="north", again=True)
            assert pod.allergy() == OVER
            pod.says("c", over(DECEMBER), custodian="south")
            pod.joins("a", "c")
            assert pod.allergy() == OVER

        def test_marks_a_record_that_says_something_new(self):
            """marks one that the pod held, once its source gives it in another state that is active, of an older day than they spoke on"""
            pod = told(("a", active(MARCH), "north"))
            pod.enters("b", "resolved", AFTER_ONE)
            pod.says("a", over(APRIL, "recurrence"), custodian="north")
            pod.joins("a", "b")
            assert pod.allergy() == flagged("resolved")

        @pytest.mark.parametrize("since", [
            [over(APRIL), active(MAY)], [active(MAY), over(APRIL)], [over(changed=APRIL), active(changed=MAY)]],
            ids=["in the order of their days", "the newer one first", "by when it changed"])
        @pytest.mark.parametrize("names, engine", [("ab", "oxigraph"), ("ba", "oxigraph"), ("ab", "rdflib")])
        def test_marks_a_record_its_source_ended_and_then_called_active_again(self, since, names, engine):
            """marks one that the pod held, once its source has called it over and then active in the words it had before: that is news, until they enter it again"""
            pod, (own, hospital) = Conditions(), names
            pod.says(hospital, active(changed=MARCH) if since[0].changed else active(MARCH), custodian="north")
            words = pod.worded[hospital]
            pod.enters(own, "resolved", AFTER_ONE)
            for each in since:
                if each.status == "active":
                    pod.worded[hospital] = words
                pod.says(hospital, each, custodian="north", again=each.status == "active")
            pod.joins(*names)
            assert pod.allergy(engine) == flagged("resolved")
            pod.enters("c", "resolved", AFTER_THREE)
            pod.joins("a", "c")
            assert pod.allergy(engine) == OVER

        @pytest.mark.parametrize("files, again, reads", [
            ([over(MARCH), active(APRIL)], [over(MARCH), active(APRIL)], OVER),
            ([over(MARCH), active(APRIL)], [over(MARCH + "T17:00:00Z"), active(APRIL + "T17:00:00Z")], OVER),
            ([over(changed=MARCH), active(changed=APRIL)], [over(MAY, changed=MARCH), active(MAY, changed=APRIL)], OVER),
            ([over(MARCH), active(APRIL)], [over(MAY), active("2026-05-06")], flagged("resolved"))],
            ids=["of the same days", "of the same days, later in them", "changed at the same times, in later documents", "of later days"])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_marks_no_files_they_had_that_come_again(self, files, again, reads, engine):
            """marks none once the files the pod held when they spoke come again with other bytes, five times; files of later days that say the same are news"""
            pod, words = Conditions(), []
            for each in files:
                pod.says("a", each, custodian="north")
                words.append(pod.worded["a"])
            pod.enters("b", "resolved", AFTER_TWO)
            pod.joins("a", "b")
            assert pod.allergy(engine) == OVER
            for month in range(5):
                for said, each in zip(words, again):
                    pod.worded["a"] = said
                    pod.says("a", each, custodian="north", again=True)
                if engine == "oxigraph" or month == 4:
                    assert pod.allergy(engine) == reads

        def test_follows_their_newest_word_of_their_own(self):
            """follows, unmarked, what they entered last over what they entered before"""
            pod = Conditions()
            pod.enters("a", "active", AFTER_NONE)
            pod.enters("b", "resolved", AFTER_ONE)
            pod.joins("a", "b")
            assert pod.allergy() == OVER

        @pytest.mark.parametrize("held, reads", [
            ([active(APRIL)], OVER), ([active(changed=APRIL)], OVER), ([active(OCTOBER, changed=APRIL)], ACTIVE), ([active()], flagged("resolved")),
            ([active(MARCH), over(APRIL, "recurrence")], flagged("resolved"))],
            ids=["of an earlier day", "changed on an earlier day", "changed on an earlier day, in a later document", "of no day", "in two states"])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_reads_an_entry_put_in_with_its_day_by_the_days_alone(self, held, reads, engine):
            """of an entry put in with the day it was said, follows it over a record held in one state, of a day no later, and no other"""
            pod = Conditions()
            for each in held:
                pod.says("a", each, custodian="north")
            pod.enters("b", "resolved", "2026-05-05", written=DECEMBER)
            pod.joins("a", "b")
            assert pod.allergy(engine) == reads

        def test_follows_an_entry_put_in_before_an_older_record_came(self):
            """follows an entry put in with its day over a record of an earlier day that came in later: no one can tell that they had not seen it"""
            pod = Conditions()
            pod.enters("b", "resolved", "2026-05-05", written=AFTER_NONE)
            pod.says("a", active(APRIL), custodian="north")
            pod.joins("a", "b")
            assert pod.allergy() == OVER

        @pytest.mark.parametrize("earlier, later, reads", [("a", "b", OVER), ("b", "a", ACTIVE)])
        def test_follows_a_before(self, earlier, later, reads):
            """follows a Before, which says which state is the newer one"""
            pod = told(("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "south"))
            pod.is_placed_before(earlier, later)
            assert pod.allergy() == reads
