"""When a source gives an act that was done and a plan of it under one number: which state the record reads, whether its entry
says that the number names a plan too, and that the person is not asked. In every order of import."""

import random
from itertools import permutations

import pytest
from rdflib import RDF, Literal, URIRef

from contract import CASCADE, PROV, query
from test_entry_disagreements import name_of
from test_newest_document import EVERYDAY, PERSON, SUBJECT, Pod, WithdrawnStory, file, pull

WORD = "same-number-plan"
MARCH, APRIL, JUNE, AUGUST = "2026-03-10", "2026-04-10", "2026-06-10", "2026-08-10"
VACCINE, PROCEDURE, VISIT = CASCADE.Vaccination, CASCADE.MedicalProcedure, CASCADE.HealthcareEncounter
KINDS = {"vaccine": VACCINE, "procedure": PROCEDURE, "visit": VISIT}

# What a version of each state says, by the first of these its name holds. "a plan" comes before "done" by name, and
# "planned" after it, so that no case rests on how two names sort. A "booked" visit is one whose status is planned.
STATES = {
    "booked": (("planned", True), ("workflowStatus", "planned")),
    "plan in error": (("planned", True), ("workflowStatus", "entered-in-error")),
    "none known": (("noneKnownCode", "no known immunizations"),),
    "said not to be there": (("statedAbsent", True),),
    "withdrawn": (("workflowStatus", "entered-in-error"),),
    "never done": (("workflowStatus", "not-done"),),
    "not to be": (("doNotPerform", True),),
    "called off": (("workflowStatus", "cancelled"),),
    "plan": (("planned", True),),
    "getting ready": (("workflowStatus", "preparation"),),
    "not known": (("workflowStatus", "unknown"),),
    "stopped": (("workflowStatus", "stopped"),),
    "under way": (("workflowStatus", "in-progress"),),
    "no status": (),
    "done": (("workflowStatus", "completed"),),
}


class Act(Pod):
    """A pod of one act of one source, under one number."""

    def __init__(self, kind=VACCINE):
        self.KIND, self.NAME = kind, CASCADE.narrativeText
        super().__init__()
        self.add((SUBJECT, RDF.type, CASCADE.Subject), (PERSON, RDF.type, PROV.Person))

    def withdrawal(self, version, says):
        stated = next(stated for state, stated in STATES.items() if state in says)
        if self.KIND == VISIT:
            stated = tuple(("workflowStatus", "finished") if each == ("workflowStatus", "completed") else each for each in stated)
        return [(version, CASCADE.patient, SUBJECT), *((version, CASCADE[name], Literal(value)) for name, value in stated)]

    def shows(self, engine="oxigraph"):
        """The state the record reads, and whether its entry says the word; and what the review asks, which is nothing."""
        store = self.derived(engine, EVERYDAY)
        now = [str(o).rsplit(":", 1)[1].replace("-", " ") for s, p, o in store.triples()
               if s == self.record and p == URIRef("http://purl.org/pav/hasCurrentVersion")]
        words = [(str(row["disagreement"]), name_of(row["record"]), name_of(row["other"])) for row in store.select(query("reads/disagreements.rq"))]
        assert words in ([], [(WORD, "record", "record")])
        return now[0] if now else None, bool(words)

    def asked(self):
        return sorted({str(row["kind"]) for row in self.derived("oxigraph", EVERYDAY).select(query("reads/review.rq"))})


def told(kind, *documents):
    pod = Act(kind)
    for each in documents:
        pod.import_(*(each if isinstance(each, tuple) else (each,)))
    return pod


# What is shown, and whether the entry says the word; a tuple is one import of several documents.
CASES = {
    "done, then planned": (("done", True), [file("done", MARCH), file("planned", JUNE)]),
    "done, then not to be done": (("done", True), [file("done", MARCH), file("not to be done", JUNE)]),
    "done, then a plan and a request not to": (("done", True), [
        file("done", MARCH), file("planned", JUNE), file("not to be done", AUGUST)]),
    "planned, then done": (("done", False), [file("planned", MARCH), file("done", JUNE)]),
    "planned, done and planned again": (("done", True), [
        file("planned", MARCH), file("done", JUNE), file("planned", AUGUST)]),
    "not to be done, then done": (("done", False), [file("not to be done", MARCH), file("done", JUNE)]),
    "both on one day, the plan the first by name": (("done", True), [file("done", MARCH), file("a plan", MARCH)]),
    "both on one day, the plan the last by name": (("done", True), [file("done", MARCH), file("planned", MARCH)]),
    "done, in words that changed, then planned": (("done anew", True), [
        file("done", MARCH), file("done anew", APRIL), file("planned", JUNE)]),
    "done in a file with no date, and planned in a dated one": (("done", True), [file("done"), file("planned", JUNE)]),
    "done by change time, and planned by a later one": (("done", True), [
        file("done", changed=MARCH), file("planned", changed=JUNE)]),
    "done and then planned, as a server answered": (("done", True), [
        pull("done", MARCH, made=MARCH), pull("planned", JUNE, made=JUNE)]),
    "with no status, then planned": (("no status", True), [file("no status", MARCH), file("planned", JUNE)]),
    "stopped after it began, then planned": (("stopped", True), [file("stopped", MARCH), file("planned", JUNE)]),
    "under way, then planned": (("under way", True), [file("under way", MARCH), file("planned", JUNE)]),
    # No state here says that anything was done, or the source took back the one that did.
    "never done, then planned": (("planned", False), [file("never done", MARCH), file("planned", JUNE)]),
    "being got ready, then planned": (("planned", False), [file("getting ready", MARCH), file("planned", JUNE)]),
    "not known, then planned": (("planned", False), [file("not known", MARCH), file("planned", JUNE)]),
    "called off, then planned": (("planned", False), [file("called off", MARCH), file("planned", JUNE)]),
    "none known, then planned": (("planned", False), [file("none known", MARCH), file("planned", JUNE)]),
    "said not to be there, then planned": (("planned", False), [file("said not to be there", MARCH), file("planned", JUNE)]),
    "done, then a plan entered in error": (("a plan in error", False), [file("done", MARCH), file("a plan in error", JUNE)]),
    "done, withdrawn, then planned": (("planned", False), [
        file("done", MARCH), file("withdrawn", APRIL), file("planned", JUNE)]),
    "done, corrected to never done, then planned": (("planned", False), [
        file("done", MARCH), file("never done", APRIL), file("planned", JUNE)]),
    "done, then withdrawn": (("withdrawn", False), [file("done", MARCH), file("withdrawn", JUNE)]),
    "done, planned, then withdrawn": (("withdrawn", False), [
        file("done", MARCH), file("planned", APRIL), file("withdrawn", JUNE)]),
    "done, then corrected to never done": (("never done", False), [file("done", MARCH), file("never done", JUNE)]),
}
# A visit whose source states the status planned, which FHIR's Encounter can go back to.
BY_STATUS = {
    "held, then planned by its status": (("booked", False), [file("done", changed=MARCH), file("booked", changed=JUNE)]),
    "under way, then planned by its status": (("booked", False), [file("under way", MARCH), file("booked", JUNE)]),
    "planned by its status, then held": (("done", False), [file("booked", MARCH), file("done", JUNE)]),
    "held, planned by its status, then a plan": (("planned", False), [
        file("done", MARCH), file("booked", APRIL), file("planned", JUNE)]),
    "planned by its status, held, then a plan": (("done", True), [
        file("booked", MARCH), file("done", APRIL), file("planned", JUNE)]),
}
ORDERS = [pytest.param(expected, order, id=f"{name}, order {number}")
          for name, (expected, documents) in CASES.items() for number, order in enumerate(permutations(documents), 1)]


class TestAnActDoneAndAPlanUnderOneNumber:
    """An act that was done and a plan of it under one number · queries/derivations/sightings-set-aside-for-what-was-done.rq

    @rule currency C2, C6h
    """

    class TestGivenBothFromOneSource:
        """given both from one source, imported in any order"""

        @pytest.mark.parametrize("expected, order", ORDERS)
        def test_reads_as_done_and_says_that_the_number_names_a_plan(self, expected, order):
            """reads as done whatever the dates, and says so where the plan is not the older of the two"""
            assert told(VACCINE, *order).shows() == expected

        @pytest.mark.parametrize("expected, documents", CASES.values(), ids=CASES)
        def test_reads_the_same_on_rdflib(self, expected, documents):
            """reads the same on rdflib"""
            assert told(VACCINE, *documents).shows("rdflib") == expected

        @pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)
        def test_reads_every_kind_by_one_rule_and_asks_nothing(self, kind):
            """reads a vaccine, a procedure and a visit alike, and asks the person nothing"""
            for later in (JUNE, MARCH):
                pod = told(kind, file("done", MARCH), file("a plan", later))
                assert (pod.shows(), pod.asked()) == (("done", True), [])

        @pytest.mark.parametrize("expected, documents", BY_STATUS.values(), ids=BY_STATUS)
        def test_shows_a_visit_its_source_set_back_to_planned(self, expected, documents):
            """shows a visit whose status its source set back to planned as planned: a status is the source's own later word"""
            for order in permutations(documents):
                assert told(VISIT, *order).shows() == expected
            assert told(VISIT, *documents).shows("rdflib") == expected

        def test_reads_both_of_one_document_as_done(self):
            """reads an act one import gives as done and as planned as done"""
            assert told(VISIT, (file("done", MARCH), file("a plan", MARCH))).shows() == ("done", True)

        def test_leaves_a_medication_as_it_was(self):
            """leaves a medication to its own rules: the newest state is shown, and no word is said"""
            pod = told(CASCADE.PrescribedOrReportedMedication, file("done", MARCH), file("not to be taken", JUNE))
            assert pod.reads() == "not to be taken"
            assert pod.shows() == ("not to be taken", False)

    class TestGivenWhatAPersonSaid:
        """given what a person said of the two"""

        def test_keeps_a_plan_the_person_entered(self):
            """shows a plan the person entered last, since what they say last counts"""
            pod = told(VACCINE, file("done", MARCH))
            pod.enters("planned", JUNE)
            assert pod.shows() == ("planned", False)

        def test_shows_the_plan_once_they_call_the_other_wrong(self):
            """shows the plan once they say that it was never done"""
            pod = told(VACCINE, file("done", MARCH), file("planned", JUNE))
            pod.judged(CASCADE.Erroneous, *pod.saying("done"))
            assert pod.shows() == ("planned", False)

        def test_shows_the_plan_where_they_place_it_last(self):
            """shows the plan where they say that it came after"""
            pod = told(VACCINE, file("done", MARCH), file("planned", JUNE))
            pod.placed_before("done", "planned")
            assert pod.shows() == ("planned", False)

    class TestGivenRandomDocuments:
        """given random documents of one act, in random orders"""

        @pytest.mark.parametrize("seed", range(40))
        def test_reads_what_the_rule_says(self, seed):
            """reads the state the rule written out below gives, whichever order they are imported in"""
            rng = random.Random(seed)
            story = PlannedStory(rng)
            for order in rng.sample(list(permutations(story.early)), 3):
                assert told(VACCINE, *order).shows() == story.rule(order), order


class PlannedStory(WithdrawnStory):
    """Four documents of one act, of any date, time and kind, one that says it was done and one a plan of it."""

    def __init__(self, rng):
        self.rng, self.records, self.action = rng, "a", "nothing"
        states = ("done", "done anew", "a plan", "planned", "not to be done", "never done", "not known", "withdrawn", "booked")
        self.early = [self.document("a", says=says) for says in
                      ("done", rng.choice(("a plan", "planned", "not to be done", "booked")), *(rng.choice(states) for _ in range(2)))]

    def rule(self, order):
        """The ladder's pick of all; but where that is a plan, or a plan was seen as late, its pick with no plan among them,
        where that says the act was done. No withdrawal here rests on the day a file was brought in (step 2b)."""
        seen = [self.seen(each, place) for place, each in enumerate(order)]
        of = self.standing(seen)
        pick = self.newest(of)
        without = [each for each in seen if "plan" not in each.says and not each.says.startswith("not to be")]
        done = self.newest(self.standing(without)) if without else None
        plan_as_late = any("plan" in says or says.startswith("not to be") for says in self.newest_of(of))
        if plan_as_late and done is not None and done.startswith("done") and pick in {done, *self.plans(seen)}:
            return done, True
        return pick, False

    @staticmethod
    def plans(seen):
        return {each.says for each in seen if "plan" in each.says or each.says.startswith("not to be")}

    def document(self, name, late=False, says=None):
        rng, day = self.rng, self.day(self.rng.randint(1, 12))
        kind = rng.choice(("made", "made", "gathered", "pulled") if says == "withdrawn" else ("made", "made", "gathered", "received", "pulled"))
        changed = {"changed": min(day, self.day(rng.randint(1, 12)))} if rng.random() < .4 else {}
        return pull(says, day, **changed) if kind == "pulled" else file(says, **{kind: day}, **changed)
