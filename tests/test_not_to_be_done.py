"""A vaccine or a procedure that one record plans and another asks not to be given or done: the mark, the question and the
date, in both orders of import, in one entry and in two."""

from itertools import permutations

import pytest

from contract import CASCADE, query
from test_entry_disagreements import DNT, EVERYDAY, name_of, record
from test_one_says_no import COLONOSCOPY, FLU, FLU_OTHER, HEPATITIS_B, SNOMED, P, V, brought, says, scope, shot, words

GASTROSCOPY = SNOMED["386831008"]
PAIR = ("north", "south")


def planned(of, made, day="2026-10-01", **what):
    return says(of, made, planned=True, plannedTime=day, **what)


def asked_not(of, made, **what):
    return says(of, made, doNotPerform=True, **what)


PLAN, NO = planned("north", "2026-06-01", vaccineCode=FLU), asked_not("south", "2026-09-01", vaccineCode=FLU)
SCOPE, NO_SCOPE = planned("north", "2026-06-01", procedureCode=COLONOSCOPY), asked_not("south", "2026-09-01", procedureCode=COLONOSCOPY)
# The kind, the documents and whether the plan, `north`, is marked beside `south`.
APART = {
    "a vaccine planned, and a newer file that it is not to be given": (V, [PLAN, NO], True),
    "a vaccine planned, and an older file that it is not to be given": (V, [PLAN, asked_not("south", "2026-03-01", vaccineCode=FLU)], True),
    "a vaccine by another code of its group": (V, [PLAN, asked_not("south", "2026-09-01", vaccineCode=FLU_OTHER)], True),
    "another vaccine": (V, [PLAN, asked_not("south", "2026-09-01", vaccineCode=HEPATITIS_B)], False),
    "a vaccine given, which is no plan": (V, [shot("north", "2026-06-01", "2026-03-10"), NO], False),
    "a plan replaced by a new plan": (V, [PLAN, planned("south", "2026-09-01", "2026-11-01", vaccineCode=FLU)], False),
    "a procedure planned": (P, [SCOPE, NO_SCOPE], True),
    "another procedure": (P, [SCOPE, asked_not("south", "2026-09-01", procedureCode=GASTROSCOPY)], False),
    "a procedure done, which is no plan": (P, [scope("north", "2026-06-01", "2026-03-10"), NO_SCOPE], False),
}
ORDERS = [pytest.param(kind, order, marked, id=f"{name}, order {number}") for name, (kind, documents, marked) in APART.items()
          for number, order in enumerate(permutations(documents), 1)]


def expected(*entry):
    return {entry: {DNT: PAIR}}


def dates(pod, engine="oxigraph"):
    """The date each entry shows, by its records, None where it shows none."""
    store = pod.derived(engine, EVERYDAY)
    members = {}
    for s, p, o in store.triples():
        if p == CASCADE.inEntry:
            members.setdefault(o, []).append(name_of(s))
    return {tuple(sorted(members[row["entry"]])): str(row["date"]) if row.get("date") is not None else None
            for row in store.select(query("reads/entries.rq"))}


class TestNotToBeDone:
    """A plan, and a record that asks that the thing not be given or done · queries/derivations/not-to-be-done-beside-planned.rq

    @rule currency C6h
    """

    class TestGivenTwoEntries:
        """given the two in two entries"""

        @pytest.mark.parametrize("kind, order, marked", ORDERS)
        def test_marks_the_plan_alone(self, kind, order, marked):
            """marks the plan and asks about the two, and marks nothing that is no plan for it"""
            assert words(brought(kind, order)) == ((expected("north"),) * 2 if marked else ({}, {}))

        @pytest.mark.parametrize("name", APART)
        def test_says_the_same_on_rdflib(self, name):
            """says the same on rdflib too"""
            kind, documents, marked = APART[name]
            assert words(brought(kind, documents), "rdflib")[0] == (expected("north") if marked else {})

        def test_asks_once(self):
            """leaves the review once they acknowledge it, and stays on the row"""
            pod = brought(V, [PLAN, NO])
            pod.acknowledges(CASCADE.DoNotTakeDisagreement, *PAIR)
            assert words(pod) == (expected("north"), {})

        def test_ends_with_a_different(self):
            """is over, mark and question, once they call the two different"""
            pod = brought(V, [PLAN, NO])
            pod.judged(CASCADE.Different, *map(record, PAIR))
            assert words(pod) == ({}, {})

    class TestGivenOneEntry:
        """given the two joined"""

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("newer", ["the request", "the plan"])
        def test_marks_the_entry_and_shows_no_planned_date(self, newer, engine):
            """marks the entry, asks about the two, and shows no date of the plan, whichever is the newer"""
            request = NO_SCOPE if newer == "the request" else asked_not("south", "2026-03-01", procedureCode=COLONOSCOPY)
            for order in permutations([SCOPE, request]):
                pod = brought(P, order)
                pod.joins(*PAIR)
                assert words(pod, engine)[0] == expected(*PAIR)
                assert dates(pod, engine) == {PAIR: None}

        def test_asks_about_the_two(self):
            """asks about the two"""
            pod = brought(P, [SCOPE, NO_SCOPE])
            pod.joins(*PAIR)
            assert words(pod)[1] == expected(*PAIR)

        def test_shows_no_planned_date_of_one_not_done(self):
            """shows no date of a plan for what another says was not done, and the day that one gives"""
            for day in [None, "2026-10-02"]:
                pod = brought(P, [SCOPE, scope("south", "2026-10-03", day, "not-done")])
                pod.joins(*PAIR)
                assert (words(pod), dates(pod)) == (({}, {}), {PAIR: day})

        def test_shows_the_date_of_two_plans(self):
            """shows the date of a plan beside another plan"""
            pod = brought(P, [SCOPE, planned("south", "2026-09-01", "2026-11-01", procedureCode=COLONOSCOPY)])
            pod.joins(*PAIR)
            assert dates(pod) == {PAIR: "2026-11-01"}


def not_done(day, **more):
    return scope("south", "2026-09-20", day, "not-done", **more)


def later_plan(day="2026-09-10"):
    return planned("north", "2026-06-01", day, procedureCode=COLONOSCOPY)


# A plan and one not done, and whether R1 gives the two as the same.
OF_ONE_CODE = {
    "planned again for a later day": ([later_plan(), not_done("2026-03-10")], False),
    "planned for that day": ([later_plan(), not_done("2026-09-10")], True),
    "planned for an earlier day": ([later_plan(), not_done("2026-09-12")], True),
    "planned for a later day of a month or a year that holds the other": ([later_plan("2026-09"), not_done("2026-09-10")], True),
    "planned for a later month": ([later_plan("2026-10"), not_done("2026-09")], False),
    "one not done on no day": ([later_plan(), not_done(None)], True),
    "a plan for no day": ([says("north", "2026-06-01", planned=True, procedureCode=COLONOSCOPY), not_done("2026-03-10")], True),
    "two plans": ([later_plan(), planned("south", "2026-09-01", "2026-11-01", procedureCode=COLONOSCOPY)], True),
    "two not done": ([scope("north", "2026-06-01", "2026-09-10", "not-done"), not_done("2026-03-10")], True),
    "a later plan, and one not to be done": ([later_plan(), asked_not("south", "2026-09-01", procedureCode=COLONOSCOPY)], True),
}


class TestPlannedAgain:
    """A procedure not done, and a plan of it · queries/matcher/same-code-key-joined-first.rq

    @rule matcher M4d
    """

    @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
    @pytest.mark.parametrize("name", OF_ONE_CODE)
    def test_joins_no_plan_for_a_later_day(self, name, engine):
        """gives the two as the same, both ways round, unless the plan is for a day after that of the one not done"""
        documents, same = OF_ONE_CODE[name]
        rows = brought(P, documents).derived(engine, EVERYDAY).select(query("matcher/same-code-key-joined-first.rq"))
        assert sorted((name_of(row["record"]), name_of(row["other"])) for row in rows) == ([PAIR, PAIR[::-1]] if same else [])
