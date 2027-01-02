"""What a person said in another pod and an app put into this one later (runtime/writes.feature, D1a) covers only what the
sources had said by that day, and what changed since is asked about once: a Same, a Different and an Acknowledged in the review."""

from itertools import permutations

import pytest
from rdflib import RDF, BNode, Literal, URIRef

from contract import CASCADE, PROV, query
from engines import ENGINES
from test_entry_disagreements import DNT, DO_NOT_TAKE, Clinics, Said, name_of, no, record
from test_newest_document import EVERYDAY

PAV_CREATED_ON = URIRef("http://purl.org/pav/createdOn")
CHANGED, POSSIBLY, DATES = "changed-since-judged", "possibly-same-medication", "dates-cannot-tell"
NORTH, SOUTH = Said("north", "2026-01-10"), Said("south", "2026-02-10")
IN_MAY = Said("south", "2026-05-10", more=(("medicationInstructions", "with food"),))
SOUTH_NO = no("south", "2026-02-10")
MARCH, APRIL = "2026-03-15T09:00:00Z", "2026-04-15T09:00:00Z"
BEFORE_SOUTH = "2026-02-01T09:00:00Z"


def active(of, made, **more):
    return Said(of, made, None, None, (("clinicalStatus", "active"), ("conditionCode", URIRef("http://snomed.info/id/38341003")), *more.items()))


class Pod(Clinics):
    def says(self, verdict, *names, at=None, put_in=False, warning=None):
        """What a person says of the records, which names the document each is shown from now (N16): said now, said `at` a time
        and put in now, or, where one is put in with no time, said on a day no one knows."""
        store, shown = self.derived("oxigraph", EVERYDAY), URIRef(CASCADE + "currentRevision")
        current = {s: o for s, p, o in store.triples() if p == shown}
        judgment = self.judged(verdict, *map(record, names), at=at, put_in=put_in and at is not None)
        revisions = {current[record(name)] for name in names}
        self.add(*((judgment, PROV.wasDerivedFrom, o) for s, p, o in set(self.triples) if p == PROV.wasDerivedFrom and s in revisions))
        if warning:
            self.add((judgment, CASCADE.answersWarningOfKind, warning))
        if put_in and at is None:
            self.triples = {each for each in self.triples if each[:2] != (judgment, PROV.generatedAtTime)}
            reason = BNode()
            self.add((judgment, CASCADE.valueAbsentForReason, reason), (reason, CASCADE.absentValueProperty, PROV.generatedAtTime),
                     (reason, CASCADE.absentReasonCode, URIRef("https://ns.cascadeprotocol.org/codes/data-absent-reason/unknown")))
        return judgment

    def matched(self, *names):
        """The matcher's Same of the records as they are now, made by a rule the pod runs."""
        versions = [v for v, p, o in self.triples if p == PROV.specializationOf and o in set(map(record, names))]
        judgment, row, asserted, assertion, rules = (URIRef(f"urn:x:{each}-{len(self.triples)}") for each in ("matched", "row", "asserted", "assertion", "rules"))
        self.add((judgment, RDF.type, CASCADE.Judgment), (judgment, CASCADE.verdict, CASCADE.Same),
                 (judgment, PROV.wasAttributedTo, CASCADE.CascadeMatcher), (judgment, CASCADE.matcherRule, CASCADE.SameMedicationCodeRule),
                 *((judgment, PROV.hadMember, record(name)) for name in names), *((judgment, PROV.wasDerivedFrom, v) for v in versions),
                 (rules, URIRef("http://purl.org/pav/hasCurrentVersion"), asserted), (row, CASCADE.rowOfRuleListVersion, asserted),
                 (row, CASCADE.matcherRule, CASCADE.SameMedicationCodeRule), (row, CASCADE.queryHash, Literal("made up")),
                 (assertion, CASCADE.assertedUnderRuleListVersion, asserted), (assertion, CASCADE.assertedJudgment, judgment))
        return judgment

    def asks(self, engine="oxigraph"):
        """Each item of the review, as its kind and the records it names."""
        store, items = self.derived(engine, EVERYDAY), {}
        for row in store.select(query("reads/review.rq")):
            items.setdefault((str(row["kind"]), row["about"]), []).append(name_of(row["named"]))
        return sorted((kind, "".join(each[0] for each in sorted(names))) for (kind, _), names in items.items())


def pod_of(*documents, kind=CASCADE.PrescribedOrReportedMedication):
    pod = Pod(kind)
    for each in documents:
        pod.brought(each)
    return pod


def seen(pod, **more):
    pod.says(CASCADE.Acknowledged, "north", "south", warning=DO_NOT_TAKE, **more)


ANSWERS = {
    "an Acknowledged of a do not take": ((NORTH, SOUTH_NO), no("south", "2026-05-10", more=(("medicationInstructions", "nor any other"),)), seen, DNT,
                                         CASCADE.PrescribedOrReportedMedication),
    "a Same": ((NORTH, SOUTH), IN_MAY, lambda pod, **more: pod.says(CASCADE.Same, "north", "south", **more), CHANGED,
               CASCADE.PrescribedOrReportedMedication),
    "a Different of two medicines of one code": ((NORTH, SOUTH), IN_MAY, lambda pod, **more: pod.says(CASCADE.Different, "north", "south", **more),
                                                 POSSIBLY, CASCADE.PrescribedOrReportedMedication),
    "a Different of two conditions of one code": (
        (active("north", "2026-01-10"), active("south", "2026-02-10")), active("south", "2026-05-10", narrativeText="worse"),
        lambda pod, **more: pod.says(CASCADE.Different, "north", "south", **more), DATES, CASCADE.ProblemOrDiagnosis),
}


@pytest.mark.parametrize("documents, in_may, answer, asked, kind", ANSWERS.values(), ids=ANSWERS)
class TestWhatACopiedAnswerCovers:
    """What a copied answer covers · queries/derivations/copied-answers-that-may-precede-a-state.rq, queries/reads/review.rq

    @rule naming N16
    """

    @pytest.mark.parametrize("engine", ENGINES)
    def test_covers_what_the_sources_had_said_by_the_day_it_was_given(self, documents, in_may, answer, asked, kind, engine):
        """covers what the sources had said by the day it was given"""
        pod = pod_of(*documents, kind=kind)
        answer(pod, at=MARCH, put_in=True)
        assert pod.asks(engine) == []

    @pytest.mark.parametrize("engine", ENGINES)
    def test_does_not_cover_what_a_source_said_later_and_the_next_answer_does(self, documents, in_may, answer, asked, kind, engine):
        """does not cover what a source said later: that is asked about once, and the answer given then settles it"""
        for order in permutations((*documents, in_may)):
            pod = pod_of(*order, kind=kind)
            answer(pod, at=MARCH, put_in=True)
            assert pod.asks(engine) == [(asked, "ns")], order
            answer(pod)
            assert pod.asks(engine) == [], order

    def test_is_asked_about_when_the_later_document_comes_after_it(self, documents, in_may, answer, asked, kind):
        """is asked about when the later document comes after it was put in"""
        pod = pod_of(*documents, kind=kind)
        answer(pod, at=MARCH, put_in=True)
        pod.brought(in_may)
        assert pod.asks() == [(asked, "ns")]

    @pytest.mark.parametrize("at", [BEFORE_SOUTH, None], ids=["before one of the records was made", "on a day no one knows"])
    def test_is_asked_about_once_where_it_was_said(self, documents, in_may, answer, asked, kind, at):
        """is asked about once where it was said"""
        pod = pod_of(*documents, kind=kind)
        answer(pod, at=at, put_in=True)
        assert pod.asks() == [(asked, "ns")]
        answer(pod)
        assert pod.asks() == []

    def test_is_not_asked_about_where_it_was_said_in_this_pod(self, documents, in_may, answer, asked, kind):
        """changes nothing where it was said in this pod, whatever the clock said"""
        pod = pod_of(*documents, kind=kind)
        answer(pod, at=BEFORE_SOUTH)
        assert pod.asks() == []


class TestWhatACopiedAnswerJoinsOrParts:
    """What a copied Same or Different joins or parts · queries/derivations/entries.rq

    @rule naming N16
    """

    @pytest.mark.parametrize("verdict, entries", [(CASCADE.Same, [["north", "south"]]), (CASCADE.Different, [["north"], ["south"]])],
                             ids=["a Same", "a Different"])
    def test_stays_as_the_person_said_while_it_is_asked_about(self, verdict, entries):
        """stays as the person said while it is asked about again"""
        pod = pod_of(NORTH, SOUTH, IN_MAY)
        pod.says(verdict, "north", "south", at=MARCH, put_in=True)
        held = {}
        for s, p, o in pod.derived("oxigraph", EVERYDAY).triples():
            if p == CASCADE.inEntry:
                held.setdefault(o, []).append(name_of(s))
        assert sorted(map(sorted, held.values())) == entries


class TestAQuestionOfAChangedSame:
    """A question of records that changed since they were judged the same · queries/reads/review.rq

    @rule naming N16
    """

    @pytest.mark.parametrize("engine", ENGINES)
    def test_is_asked_once_where_the_person_and_the_matcher_both_joined_them(self, engine):
        """is asked once where the person and the matcher both said it, and ten times over"""
        pod = pod_of(NORTH, SOUTH)
        pod.matched("north", "south")
        pod.brought(IN_MAY)
        assert pod.asks(engine) == [(CHANGED, "ns")]
        for day in range(11, 21 if engine == "oxigraph" else 13):
            pod.says(CASCADE.Same, "north", "south")
            assert pod.asks(engine) == []
            pod.brought(Said("south", f"2026-06-{day}", more=(("medicationInstructions", f"change {day}"),)))
            assert pod.asks(engine) == [(CHANGED, "ns")]

    def test_is_asked_of_the_larger_where_one_same_holds_all_the_records_of_another(self):
        """is asked of the larger where one Same holds all the records of another, and of both where neither does"""
        pod = pod_of(NORTH, SOUTH, Said("west", "2026-02-11"))
        pod.says(CASCADE.Same, "north", "south")
        pod.says(CASCADE.Same, "north", "south", "west")
        pod.brought(IN_MAY)
        assert pod.asks() == [(CHANGED, "nsw")]
        pod = pod_of(NORTH, SOUTH, Said("west", "2026-02-11"))
        pod.says(CASCADE.Same, "north", "south")
        pod.says(CASCADE.Same, "south", "west")
        pod.brought(IN_MAY)
        assert pod.asks() == [(CHANGED, "ns"), (CHANGED, "sw")]

    @pytest.mark.parametrize("copied, then, asked", [(CASCADE.Same, CASCADE.Different, CHANGED), (CASCADE.Different, CASCADE.Same, POSSIBLY)],
                             ids=["a Different after a Same", "a Same after a Different"])
    @pytest.mark.parametrize("engine", ENGINES)
    def test_is_settled_by_the_other_answer_too(self, copied, then, asked, engine):
        """is settled by the other answer too, until a record changes again"""
        pod = pod_of(NORTH, SOUTH, IN_MAY)
        pod.says(copied, "north", "south", at=MARCH, put_in=True)
        assert pod.asks(engine) == [(asked, "ns")]
        pod.says(then, "north", "south")
        assert pod.asks(engine) == []
        pod.brought(Said("south", "2026-06-10", more=(("medicationInstructions", "without food"),)))
        assert pod.asks(engine) == [(CHANGED, "ns")]

    def test_is_not_settled_by_a_different_of_one_of_the_others(self):
        """is not settled by a Different of one of the others, but by one of each"""
        pod = pod_of(NORTH, SOUTH, Said("west", "2026-02-11"))
        pod.says(CASCADE.Same, "north", "south", "west")
        pod.brought(IN_MAY)
        pod.says(CASCADE.Different, "north", "south")
        assert (CHANGED, "nsw") in pod.asks()
        pod.says(CASCADE.Different, "south", "west")
        assert (CHANGED, "nsw") not in pod.asks()

    def test_is_asked_of_a_record_the_persons_same_does_not_hold(self):
        """is asked of the matcher's where the person's does not hold all its records"""
        pod = pod_of(NORTH, SOUTH, Said("west", "2026-02-11"))
        pod.matched("south", "west")
        pod.says(CASCADE.Same, "north", "south")
        pod.brought(IN_MAY)
        assert pod.asks() == [(CHANGED, "ns"), (CHANGED, "sw")]
