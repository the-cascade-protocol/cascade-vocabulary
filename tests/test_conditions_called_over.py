"""When one record of a condition says that it is over and another that it is active: whether the condition is among the
active ones and which word its entry carries; nothing is asked. In both orders of import and under either's name."""

from dataclasses import replace
from itertools import permutations, product

import pytest
from rdflib import XSD, Literal

from contract import CASCADE
from test_allergies_called_over import Allergies, Reads, active, over

AUGUST, OCTOBER, NOVEMBER, DECEMBER = "2026-08-05", "2026-10-05", "2026-11-05", "2026-12-05"


class Conditions(Allergies):
    OF, NAMED = CASCADE.ProblemOrDiagnosis, (CASCADE.conditionName, Literal("Heart failure"))


def typed(day):
    return Literal(day, datatype={4: XSD.gYear, 7: XSD.gYearMonth}.get(len(day), XSD.date))


def began(day, *, ended=None):
    return (("onsetDate", typed(day)), *((("abatementDate", typed(ended)),) if ended else ()))


def flagged(status, names="ab"):
    """Listed among the current ones with the word, and not asked about."""
    return Reads(status, True, names)


ACTIVE, OVER = Reads("active", True), Reads("resolved", False)

# Each pair, and what the entry reads; where no time orders the two its status is by a name, and is not checked.
PAIRS = {
    "active in October and resolved in November": (active(OCTOBER), over(NOVEMBER), flagged("resolved")),
    "active in October and inactive in November": (active(OCTOBER), over(NOVEMBER, "inactive"), flagged("inactive")),
    "active in October and in remission in November": (active(OCTOBER), over(NOVEMBER, "remission"), flagged("remission")),
    "a recurrence in October and resolved in November": (over(OCTOBER, "recurrence"), over(NOVEMBER), flagged("resolved")),
    "a relapse in October and in remission in November": (over(OCTOBER, "relapse"), over(NOVEMBER, "remission"), flagged("remission")),
    "resolved in October and active in November": (active(NOVEMBER), over(OCTOBER), ACTIVE),
    "resolved in October and a recurrence in November": (over(NOVEMBER, "recurrence"), over(OCTOBER), Reads("recurrence", False)),
    "of one day": (active(OCTOBER), over(OCTOBER), flagged("None")),
    "active with no date and resolved in October": (active(), over(OCTOBER), flagged("resolved")),
    "active in October and resolved with no date": (active(OCTOBER), over(), flagged("active")),
    "resolved in both": (over(OCTOBER), over(NOVEMBER), OVER),
    "no status in October, and resolved in November": (replace(active(OCTOBER), status=None), over(NOVEMBER), OVER),
    "refuted in October, and resolved in November": (active(OCTOBER, more=(("verificationStatus", "refuted"),)), over(NOVEMBER), OVER),
    "one episode, which the other says has ended": (
        active(OCTOBER, more=began("2024-03-01")), over(NOVEMBER, more=began("2024-03-01", ended="2026-09-01")), flagged("resolved")),
    "an episode that began after the other had ended": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), OVER),
    "an episode that began after the other, of no known onset, had ended": (
        active(OCTOBER, more=began("2026-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")[1:]), OVER),
    "an episode that began the day the other ended": (
        active(OCTOBER, more=began("2024-04-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), flagged("resolved")),
    "an episode that began in the year the other ended": (
        active(OCTOBER, more=began("2024-09-01")), over(NOVEMBER, more=began("2024-03-01", ended="2024")), flagged("resolved")),
    "an episode that began in the month after the other ended": (
        active(OCTOBER, more=began("2024-05")), over(NOVEMBER, more=began("2024-03-01", ended="2024-04")), OVER),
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
    return found if expected.status != "None" else replace(found, status="None")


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

        def test_keeps_an_episode_that_began_since(self):
            """keeps it off the list where the one left that is active began after the one that is over had ended"""
            assert told(("a", active(OCTOBER, more=began("2024-03-01")), "north"), ("b", over(NOVEMBER, more=began("2024-03-01", ended="2024-04-01")), "north"),
                        ("c", active(OCTOBER, more=began("2026-09-01")), "south")).allergy() == OVER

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
            """marks two hospitals' records that disagree after what the person entered, and names theirs not"""
            pod = told(("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "south"))
            pod.enters("c", "active", AUGUST)
            pod.joins("a", "b", "c")
            assert pod.allergy() == flagged("resolved")

        @pytest.mark.parametrize("earlier, later, reads", [("a", "b", OVER), ("b", "a", ACTIVE)])
        def test_follows_a_before(self, earlier, later, reads):
            """follows a Before, which says which state is the newer one"""
            pod = told(("a", active(OCTOBER), "north"), ("b", over(NOVEMBER), "south"))
            pod.is_placed_before(earlier, later)
            assert pod.allergy() == reads
