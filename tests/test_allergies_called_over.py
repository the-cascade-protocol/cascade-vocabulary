"""When one record of an allergy says that it is over and another that it is active: whether the allergy is among the active
ones, which word its entry carries and whether the person is asked. In both orders of import and under either's name."""

from dataclasses import dataclass, replace
from itertools import permutations, product

import pytest
from rdflib import RDF, Literal, URIRef

from contract import CASCADE, PROV, query
from test_entry_disagreements import Clinics, name_of, record
from test_newest_document import EVERYDAY, SUBJECT, Document

WORD = "still-active"
OCTOBER, NOVEMBER, DECEMBER = "2026-10-05", "2026-11-05", "2026-12-05"


@dataclass(frozen=True)
class Allergy:
    """What a document says of an allergy, and the times its source gives: when the document was made, and when the record
    last changed; neither, where it gives none."""
    status: str | None
    made: str | None = None
    changed: str | None = None
    pulled: str | None = None
    more: tuple = ()


def active(made=None, **more):
    return Allergy("active", made, **more)


def over(made=None, status="resolved", **more):
    return Allergy(status, made, **more)


class Allergies(Clinics):
    OF, NAMED = CASCADE.AllergyOrIntolerance, (CASCADE.allergenName, Literal("Penicillin"))

    def __init__(self):
        super().__init__(self.OF)
        self.worded = {}

    def says(self, name, each, custodian=None, again=False):
        """One import of one document that gives the record this state; again, in the words of its last one."""
        words = self.worded[name] = self.worded[name] if again else f"{name} {self.acts}"
        self.import_(Document(words, made=each.made, changed=each.changed, pulled=each.pulled, of=name,
                              server=f"https://{name}.example/fhir" if each.pulled else None))
        version, document = URIRef(f"urn:x:version:{words.replace(' ', '-')}"), URIRef(f"urn:x:document-{self.acts}-0")
        self.add((version, CASCADE.patient, SUBJECT), (version, *self.NAMED),
                 *((version, CASCADE[term], value if isinstance(value, URIRef) else Literal(value)) for term, value in each.more))
        if each.status is not None:
            self.add((version, CASCADE.clinicalStatus, Literal(each.status)))
        if custodian:
            custody, keeper = URIRef(f"urn:x:custody-{self.acts}"), URIRef(f"urn:x:{custodian}")
            self.add((keeper, RDF.type, CASCADE.Organization), (document, PROV.wasAttributedTo, keeper), (document, PROV.wasGeneratedBy, custody),
                     (custody, PROV.qualifiedAssociation, URIRef(f"{custody}-by")),
                     (URIRef(f"{custody}-by"), PROV.hadRole, CASCADE.CustodianRole), (URIRef(f"{custody}-by"), PROV.agent, keeper))

    def enters(self, name, status, day):
        """What a person enters of the allergy themselves."""
        self.turn_to(name)
        super().enters(f"{name} entered", day)
        version = URIRef(f"urn:x:version:{name}-entered")
        self.add((version, CASCADE.patient, SUBJECT), (version, CASCADE.clinicalStatus, Literal(status)))

    def current(self):
        """The current revision of each record."""
        return {name_of(s): o for s, p, o in self.derived("oxigraph", EVERYDAY).triples() if p == URIRef(CASCADE + "currentRevision")}

    def is_answered(self, verdict, *names, at=None, put_in=False):
        """A person's answer over the records, which names the document each is shown from (N16); one put in after it was said
        says so, and with no time that no one knows the day (D1a)."""
        shown = self.current()
        judgment = self.judged(verdict, *map(record, names), at=at, put_in=put_in and at is not None)
        if put_in and at is None:
            absent = URIRef(f"{judgment}#absent-generatedAtTime")
            self.triples -= {each for each in self.triples if each[:2] == (judgment, PROV.generatedAtTime)}
            self.add((judgment, CASCADE.valueAbsentForReason, absent), (absent, RDF.type, CASCADE.ValueAbsentForReason),
                     (absent, CASCADE.absentValueProperty, PROV.generatedAtTime),
                     (absent, CASCADE.absentReasonCode, URIRef("https://ns.cascadeprotocol.org/codes/data-absent-reason/unknown")))
        revisions = {shown[name] for name in names}
        self.add(*((judgment, PROV.wasDerivedFrom, o) for s, p, o in list(self.triples) if p == PROV.wasDerivedFrom and s in revisions))

    def is_placed_before(self, earlier, later):
        """A person's Before that says the one record's state is older than the other's."""
        shown = self.current()
        self.judged(CASCADE.Before, shown[earlier], shown[later], earlier=shown[earlier])

    def allergy(self, engine="oxigraph"):
        """Of the one entry: its status, whether it is among the active allergies, the records its word is about, and those
        the review names."""
        store = self.derived(engine, EVERYDAY)
        [row] = store.select(query("reads/entries.rq"))
        listed = list(store.select(query("reads/entries.rq").replace("(UNDEF UNDEF)", '(UNDEF "active")')))
        said, asked = set(), set()
        for each in store.select(query("reads/disagreements.rq")):
            if str(each["disagreement"]) == WORD:
                said |= {name_of(each["record"]), name_of(each["other"])}
        for each in store.select(query("reads/review.rq")):
            if str(each["kind"]) == WORD:
                asked.add(name_of(each["named"]))
        return Reads(str(row.get("status")), len(listed) == 1, "".join(sorted(said)), "".join(sorted(asked)))


@dataclass(frozen=True)
class Reads:
    """What an entry shows: its status, whether it is listed as active, and the names of the records marked and asked about."""
    status: str
    listed: bool
    marked: str = ""
    asked: str = ""


def disputed(status, names="ab"):
    return Reads(status, True, names, names)


ACTIVE, OVER = Reads("active", True), Reads("resolved", False)
NONE_KNOWN = URIRef("http://snomed.info/id/716186003")

# Each pair, and what the entry reads; where no time orders the two its status is by a name, and is not checked.
PAIRS = {
    "active in October and over in November": (active(OCTOBER), over(NOVEMBER), disputed("resolved")),
    "active in October and inactive in November": (active(OCTOBER), over(NOVEMBER, "inactive"), disputed("inactive")),
    "over in October and active in November": (active(NOVEMBER), over(OCTOBER), ACTIVE),
    "over in October and active in November, by when each record changed": (active(changed=NOVEMBER), over(changed=OCTOBER), ACTIVE),
    "over in October, in a document of December, and active in November": (
        active(NOVEMBER, changed=NOVEMBER), over(OCTOBER, changed=OCTOBER), ACTIVE),
    "of one day": (active(OCTOBER), over(OCTOBER), disputed(None)),
    "of one day, the active one later that day": (active("2026-10-05T17:00:00Z"), over("2026-10-05T09:00:00Z"), disputed("active")),
    "active with no date and over in October": (active(), over(OCTOBER), disputed("resolved")),
    "active in October and over with no date": (active(OCTOBER), over(), disputed("active")),
    "neither with a date": (active(), over(), disputed(None)),
    "two servers' answers that say no time, active in the later": (active(pulled=NOVEMBER), over(pulled=OCTOBER), disputed("active")),
    "over in November and refuted in October": (Allergy("active", OCTOBER, more=(("verificationStatus", "refuted"),)), over(NOVEMBER), OVER),
    "over in October and stated as absent in November": (Allergy("active", NOVEMBER, more=(("statedAbsent", True),)), over(OCTOBER), OVER),
    "over in October and none known in November": (Allergy("active", NOVEMBER, more=(("noneKnownCode", NONE_KNOWN),)), over(OCTOBER), OVER),
    "active in October and refuted in November, once over": (
        active(OCTOBER), over(NOVEMBER, more=(("verificationStatus", "refuted"),)), ACTIVE),
    "over in both": (over(OCTOBER), over(NOVEMBER), OVER),
    "active in both": (active(OCTOBER), active(NOVEMBER), ACTIVE),
    "over in November, and no status in October": (Allergy(None, OCTOBER), over(NOVEMBER), OVER),
}
CASES = [pytest.param(one, other, reads, swapped, turned, id=f"{name}, {'ba'[not swapped]} first named{', turned' if turned else ''}")
         for name, (one, other, reads) in PAIRS.items() for swapped, turned in product([False, True], repeat=2)]


def told(one, other, names=("a", "b"), turned=False):
    pod, records = Allergies(), list(zip(names, (one, other)))
    for name, each in reversed(records) if turned else records:
        pod.says(name, each)
    pod.joins(*names)
    return pod


def shown(pod, expected, engine="oxigraph"):
    found = pod.allergy(engine)
    return found if expected.status != "None" else replace(found, status="None")


CALLED_OVER = (active(OCTOBER), over(NOVEMBER))
ANSWERS = [CASCADE.StillPresent, CASCADE.NoLongerPresent, CASCADE.NotSureIfPresent]


def of_two_hospitals(one=CALLED_OVER[0], other=CALLED_OVER[1]):
    pod = Allergies()
    pod.says("a", one, custodian="north")
    pod.says("b", other, custodian="south")
    pod.joins("a", "b")
    return pod


def repeats(pod, name, each, under=None):
    """The next document of the record's hospital, which says the same of it, under its own name or a new one."""
    pod.says(under or name, each, custodian={"a": "north", "b": "south"}[name], again=under is None)
    if under:
        pod.joins(name, under)


class TestAnAllergyOneRecordSaysIsOver:
    """An allergy one record says is over · queries/derivations/active-allergies-beside-one-over.rq,
    allergies-listed-as-active.rq, answers-on-whether-allergies-are-present.rq, allergies-that-say-the-same.rq, queries/reads/

    @rule currency C6h
    """

    class TestGivenTwoRecords:
        """given two records of one allergy"""

        @pytest.mark.parametrize("one, other, reads, swapped, turned", CASES)
        def test_reads_as_the_table_says(self, one, other, reads, swapped, turned):
            """reads as the table says, in either order of import and under either name"""
            reads = replace(reads, status=str(reads.status))
            assert shown(told(one, other, ("b", "a") if swapped else ("a", "b"), turned), reads) == reads

        @pytest.mark.parametrize("one, other, reads", PAIRS.values(), ids=PAIRS)
        def test_reads_the_same_on_rdflib(self, one, other, reads):
            """reads the same on rdflib too"""
            reads = replace(reads, status=str(reads.status))
            assert shown(told(one, other), reads, "rdflib") == reads

        def test_reads_two_records_of_one_hospital_as_of_two(self):
            """reads two records of one hospital as it does two hospitals': neither names the other, so each speaks for itself"""
            pod = Allergies()
            pod.says("a", active(OCTOBER), custodian="hospital")
            pod.says("b", over(NOVEMBER), custodian="hospital")
            pod.joins("a", "b")
            assert pod.allergy() == disputed("resolved")

        @pytest.mark.parametrize("status, document, reads", [
            ("active", over(OCTOBER), Reads("resolved", True, "ab")), ("active", over(DECEMBER), Reads("resolved", True, "ab")),
            ("resolved", active(OCTOBER), ACTIVE)])
        def test_lists_what_the_person_entered_as_active(self, status, document, reads):
            """takes no status from what the person entered, as no allergy does (C6), but lists one they say is active, marked and not asked about"""
            pod = Allergies()
            pod.says("a", document)
            pod.enters("b", status, NOVEMBER)
            pod.joins("a", "b")
            assert pod.allergy() == reads

    class TestGivenOneRecord:
        """given one record"""

        @pytest.mark.parametrize("turned", [False, True])
        def test_leaves_the_list_when_its_own_hospital_says_it_is_over(self, turned):
            """leaves the list, unmarked, when its own hospital says that it is over"""
            pod = Allergies()
            for each in reversed(CALLED_OVER) if turned else CALLED_OVER:
                pod.says("a", each)
            assert pod.allergy() == OVER

    class TestGivenThreeRecords:
        """given three records"""

        @pytest.mark.parametrize("names", list(permutations("abc")), ids="".join)
        def test_marks_none_called_over_before_the_newest_says_it_is_active(self, names):
            """marks none called over before the newest record says that it is active"""
            first, second, newest = names
            pod = Allergies()
            for name, each in ((newest, active(DECEMBER)), (first, active(OCTOBER)), (second, over(NOVEMBER))):
                pod.says(name, each)
            pod.joins(*names)
            assert pod.allergy() == ACTIVE

        def test_names_each_record_that_says_either(self):
            """names each record that says it is active or over, and none that says neither"""
            pod = told(*CALLED_OVER)
            pod.says("c", over(DECEMBER, "inactive"))
            pod.says("d", Allergy(None, OCTOBER))
            pod.joins("a", "c", "d")
            assert pod.allergy() == disputed("inactive", "abc")

    class TestGivenWhatAPersonSaid:
        """given what a person said"""

        @pytest.mark.parametrize("verdict", [CASCADE.StillPresent, CASCADE.NoLongerPresent, CASCADE.NotSureIfPresent], ids=name_of)
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_asks_once(self, verdict, engine):
            """asks once, and keeps the word; the allergy leaves the list when the person says it is over, and then alone"""
            pod = told(*CALLED_OVER)
            pod.is_answered(verdict, "a", "b")
            assert pod.allergy(engine) == replace(disputed("resolved"), asked="", listed=verdict != CASCADE.NoLongerPresent)

        def test_takes_one_that_reads_active_off_the_list(self):
            """takes one whose status reads active off the list too"""
            pod = told(active(OCTOBER), over())
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            assert pod.allergy() == Reads("active", False, "ab")

        @pytest.mark.parametrize("name, each, status, news", [
            ("a", active(DECEMBER), "active", True), ("c", active(DECEMBER), "active", True), ("c", active(OCTOBER), "resolved", True),
            ("b", over(DECEMBER, "inactive"), "inactive", False), ("c", over(DECEMBER), "resolved", False)],
            ids=["the active one changed", "another active, later", "another active, earlier", "the one that is over changed", "another that is over"])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_lists_and_asks_again_only_once_a_source_disagrees_with_them(self, name, each, status, news, engine):
            """lists it again, marked and asked about, once a record says something new and is active; one that agrees it is over is no news"""
            pod = told(*CALLED_OVER)
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            pod.says(name, each)
            if name == "c":
                pod.joins("a", "c")
            names = "".join(sorted({"a", "b", name}))
            assert pod.allergy(engine) == Reads(status, news, names, names if news else "")

        @pytest.mark.parametrize("name, each, asked", [("c", over(NOVEMBER), True), ("b", over(DECEMBER, "inactive"), True), ("c", active(OCTOBER), False), ("a", active(NOVEMBER), False)],
                                 ids=["another that is over", "the one that is over changed", "another active", "the active one changed"])
        def test_asks_again_after_still_present_only_once_a_source_says_it_is_over(self, name, each, asked):
            """asks again after "still present" once a record says something new and is over; one that agrees it is active is no news"""
            pod = told(*CALLED_OVER)
            pod.is_answered(CASCADE.StillPresent, "a", "b")
            pod.says(name, each)
            if name == "c":
                pod.joins("a", "c")
            read, names = pod.allergy(), "".join(sorted({"a", "b", name}))
            assert (read.listed, read.marked, read.asked) == (True, names, names if asked else "")

        @pytest.mark.parametrize("names", list(permutations("abc")), ids="".join)
        def test_names_each_record_of_both_sides(self, names):
            """names a record that a later active one settled too, where another is not settled, so that one answer stands for all"""
            settled, newest, undated = names
            pod = Allergies()
            for name, each in ((settled, over(OCTOBER)), (newest, active(NOVEMBER)), (undated, over())):
                pod.says(name, each)
            pod.joins(*names)
            read = pod.allergy()
            assert (read.listed, read.marked, read.asked) == (True, "abc", "abc")

        def test_asks_while_an_answer_names_only_one_of_the_records(self):
            """asks, and lists it, while an answer names only one of the records it is about"""
            pod = told(*CALLED_OVER)
            pod.is_answered(CASCADE.NoLongerPresent, "b")
            assert pod.allergy() == disputed("resolved")

        def test_follows_the_newest_answer(self):
            """lists it again when the person's newest answer is that they still have it"""
            pod = told(*CALLED_OVER)
            for day, verdict in ((NOVEMBER, CASCADE.NoLongerPresent), (DECEMBER, CASCADE.StillPresent)):
                pod.is_answered(verdict, "a", "b", at=day)
            assert pod.allergy() == replace(disputed("resolved"), asked="")

        def test_names_what_they_entered_beside_a_hospitals_active(self):
            """asks where a hospital says that it is active too, and names what the person entered with it"""
            pod = told(*CALLED_OVER)
            pod.enters("c", "active", DECEMBER)
            pod.joins("a", "c")
            assert pod.allergy() == disputed("resolved", "abc")

        def test_keeps_one_its_sources_plainly_give(self):
            """keeps one that its sources plainly give as active, though the person says it is over"""
            pod = Allergies()
            pod.says("a", active(OCTOBER))
            pod.is_answered(CASCADE.NoLongerPresent, "a")
            assert pod.allergy() == ACTIVE

        @pytest.mark.parametrize("earlier, later, reads", [("a", "b", OVER), ("b", "a", ACTIVE)])
        def test_follows_a_before(self, earlier, later, reads):
            """follows a Before: where the person says which state is the newer one, that one stands, and nothing is asked"""
            pod = told(*CALLED_OVER)
            pod.is_placed_before(earlier, later)
            assert pod.allergy() == reads

        def test_follows_a_before_for_the_record_it_names(self):
            """follows a Before for the record it names alone: another that says it is active keeps it listed"""
            pod = told(*CALLED_OVER)
            pod.says("c", active(OCTOBER))
            pod.joins("a", "c")
            pod.is_placed_before("a", "b")
            assert pod.allergy() == disputed("resolved", "bc")

        def test_follows_a_before_beside_a_second_that_is_over(self):
            """follows a Before that says the active state is older than one that is over, where a second record is over too"""
            pod = told(*CALLED_OVER)
            pod.says("c", over(NOVEMBER))
            pod.joins("a", "c")
            pod.is_placed_before("a", "b")
            assert pod.allergy() == OVER

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("more, custodian, covered", [
            ((), "north", True), ((("allergyCriticality", "high"),), "north", False), ((), "east", False)],
            ids=["nothing new", "a criticality", "another hospital"])
        def test_does_not_ask_again_for_a_new_name(self, more, custodian, covered, engine):
            """does not ask again, nor list it again, when the same hospital's next document says the same under another name"""
            pod = Allergies()
            pod.says("a", active(OCTOBER), custodian="north")
            pod.says("b", over(DECEMBER), custodian="south")
            pod.joins("a", "b")
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            pod.says("c", active(NOVEMBER, more=more), custodian=custodian)
            pod.joins("a", "c")
            assert pod.allergy(engine) == Reads("resolved", not covered, "abc", "" if covered else "abc")

        @pytest.mark.parametrize("under", [None, "c"], ids=["its own name", "a new name"])
        @pytest.mark.parametrize("name", ["a", "b"], ids=["the active one", "the one that is over"])
        @pytest.mark.parametrize("verdict", [None, *ANSWERS], ids=lambda each: each and name_of(each) or "no answer")
        def test_reads_a_hospitals_repeat_as_nothing_new(self, verdict, name, under):
            """reads a hospital's later repeat as nothing new: what the person said was over stays off the list, and no answer is asked for twice"""
            pod = of_two_hospitals()
            if verdict:
                pod.is_answered(verdict, "a", "b")
            repeats(pod, name, active(DECEMBER) if name == "a" else over(DECEMBER), under)
            marked = f"ab{under or ''}"
            if verdict == CASCADE.NoLongerPresent:
                assert pod.allergy() == Reads("active" if name == "a" else "resolved", False, marked)
            elif name == "a":
                assert pod.allergy() == ACTIVE
            else:
                assert pod.allergy() == replace(disputed("resolved", marked), asked="" if verdict else marked)

        @pytest.mark.parametrize("under", [None, "c"], ids=["its own name", "a new name"])
        def test_reads_a_repeat_the_same_on_rdflib(self, under):
            """reads the repeat of one the person said is over the same on rdflib too"""
            pod = of_two_hospitals()
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            repeats(pod, "a", active(DECEMBER), under)
            assert pod.allergy("rdflib") == Reads("active", False, f"ab{under or ''}")

        @pytest.mark.parametrize("verdict, listed", [(CASCADE.NoLongerPresent, False), (CASCADE.StillPresent, True)], ids=["over", "still there"])
        def test_takes_an_answer_given_after_the_repeat(self, verdict, listed):
            """takes the newest answer, also one given after the repeat"""
            pod = of_two_hospitals()
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b", at=NOVEMBER)
            repeats(pod, "a", active(DECEMBER))
            pod.is_answered(verdict, "a", "b", at=DECEMBER)
            assert pod.allergy() == (ACTIVE if listed else Reads("active", False, "ab"))

        @pytest.mark.parametrize("more", [(("allergyCriticality", "high"),), (("severityStatedForAllergy", "severe"),)], ids=["criticality", "severity"])
        @pytest.mark.parametrize("name", ["a", "c"], ids=["its own name", "a new name"])
        def test_lists_it_again_when_a_later_active_says_more(self, name, more):
            """lists it again, marked and asked about, when the later document that says it is active says something new of it"""
            pod = of_two_hospitals()
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            pod.says(name, active(DECEMBER, more=more), custodian="north")
            if name == "c":
                pod.joins("a", "c")
            assert pod.allergy() == disputed("active", "".join(sorted({"a", "b", name})))

        def test_lists_it_again_when_another_hospital_says_it_is_active(self):
            """lists it again, marked and asked about, when a hospital the person was not asked about says later that it is active"""
            pod = of_two_hospitals()
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            pod.says("c", active(DECEMBER), custodian="east")
            pod.joins("a", "c")
            assert pod.allergy() == disputed("active", "abc")

        def test_stays_off_the_list_when_another_agrees_and_a_hospital_repeats_itself(self):
            """stays off the list when a third clinic agrees that it is over, and then the first hospital says the same again"""
            pod = of_two_hospitals()
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            pod.says("c", over(NOVEMBER), custodian="east")
            pod.joins("a", "c")
            assert pod.allergy() == Reads("resolved", False, "abc")
            repeats(pod, "a", active(DECEMBER))
            assert pod.allergy() == Reads("active", False, "abc")

    class TestGivenAnAnswerPutInAfterItWasSaid:
        """given an answer put into this pod after it was said"""

        JANUARY, MARCH, SAID, MAY = "2026-01-05", "2026-03-05", "2026-04-15", "2026-05-05"
        SEVERE = (("severityStatedForAllergy", "severe"),)
        NORTH, SOUTH = ("a", active(JANUARY), "north"), ("b", over(MARCH), "south")
        IN_MAY = ("a", active(MAY, more=SEVERE), "north")
        LISTED_AND_ASKED = Reads("active", True, "ab", "ab")

        def pod_of(self, *files):
            pod = Allergies()
            for name, each, custodian in files:
                pod.says(name, each, custodian=custodian)
            pod.joins(*sorted({name for name, _, _ in files}))
            return pod

        def put_in(self, *files, verdict=CASCADE.NoLongerPresent, at=SAID):
            pod = self.pod_of(*files)
            pod.is_answered(verdict, *sorted({name for name, _, _ in files}), at=at, put_in=True)
            return pod

        @pytest.mark.parametrize("files", list(permutations([NORTH, SOUTH])), ids=["north first", "south first"])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_takes_it_off_the_list_where_the_sources_said_nothing_since(self, files, engine):
            """takes the allergy off the list, as in the pod it was said in, where the sources said nothing since"""
            assert self.put_in(*files).allergy(engine) == Reads("resolved", False, "ab")

        @pytest.mark.parametrize("files", list(permutations([NORTH, SOUTH, IN_MAY])), ids=["north, south, may", "north, may, south", "south, north, may", "south, may, north", "may, north, south", "may, south, north"])
        @pytest.mark.parametrize("at", [SAID, None], ids=["a known day", "an unknown day"])
        def test_lists_and_asks_where_a_source_said_something_new_since(self, files, at):
            """keeps it listed, and asks, where a source said something new after that day, in any order of the files"""
            assert self.put_in(*files, at=at).allergy() == self.LISTED_AND_ASKED

        @pytest.mark.parametrize("at", [SAID, None], ids=["a known day", "an unknown day"])
        def test_reads_something_new_the_same_on_rdflib(self, at):
            """reads that the same on rdflib too"""
            assert self.put_in(self.NORTH, self.SOUTH, self.IN_MAY, at=at).allergy("rdflib") == self.LISTED_AND_ASKED

        @pytest.mark.parametrize("verdict", ANSWERS, ids=name_of)
        def test_asks_where_no_one_knows_the_day(self, verdict):
            """keeps it listed, and asks, where no one knows the day it was said"""
            assert self.put_in(self.NORTH, self.SOUTH, verdict=verdict, at=None).allergy() == disputed("resolved")

        @pytest.mark.parametrize("files, reads", [
            ((NORTH, SOUTH, ("c", active(MAY, more=SEVERE), "north")), Reads("active", True, "abc", "abc")),
            ((NORTH, SOUTH, ("a", active(more=SEVERE), "north")), Reads(None, True, "ab", "ab")),
            ((NORTH, ("b", over(MAY), "south")), disputed("resolved")),
            ((("a", active(), "north"), SOUTH), disputed("resolved"))],
            ids=["under a new name", "with no date", "the one that is over, first given since", "the active one, with no date"])
        def test_lists_and_asks_where_a_source_may_have_said_it_since(self, files, reads):
            """keeps it listed, and asks, where a source says something new of it on a later day, or on none"""
            reads = replace(reads, status=str(reads.status))
            assert shown(self.put_in(*files), reads) == reads

        CHANGED_IN_APRIL = ("a", active("2026-04-20", changed="2026-04-01", more=SEVERE), "north")
        OVER_ONCE_ACTIVE = (("b", active("2026-02-05"), "south"), SOUTH)

        @pytest.mark.parametrize("files", [*permutations([NORTH, SOUTH, CHANGED_IN_APRIL]), *permutations([NORTH, *OVER_ONCE_ACTIVE])])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_lists_and_asks_where_a_record_was_given_in_two_states(self, files, engine):
            """keeps it listed, and asks, where the files give a record in two states, though both are of an earlier day: no one knows which the person had seen"""
            read = self.put_in(*files).allergy(engine)
            assert (read.listed, read.marked, read.asked) == (True, "ab", "ab")

        @pytest.mark.parametrize("other", [CASCADE.StillPresent, CASCADE.NotSureIfPresent], ids=name_of)
        @pytest.mark.parametrize("unknown_first", [False, True])
        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_lists_and_asks_beside_another_answer_of_an_unknown_day(self, other, unknown_first, engine):
            """keeps it listed, and asks, where the person also gave another answer, on a day no one knows: it may be the newer"""
            pod = self.pod_of(self.NORTH, self.SOUTH)
            answers = [(CASCADE.NoLongerPresent, self.SAID), (other, None)]
            for verdict, at in reversed(answers) if unknown_first else answers:
                pod.is_answered(verdict, "a", "b", at=at, put_in=True)
            assert pod.allergy(engine) == disputed("resolved")
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b")
            assert pod.allergy(engine) == Reads("resolved", False, "ab")

        @pytest.mark.parametrize("after", [("c", over(MAY), "east"), ("c", active(MAY), "north")], ids=["another agrees that it is over", "its hospital repeats itself under a new name"])
        def test_stays_off_the_list_where_a_record_it_does_not_name_says_nothing_new(self, after):
            """stays off the list, as in the first pod, where a record that came after the answer agrees with it or says the same again"""
            pod = self.pod_of(self.NORTH, self.SOUTH, after)
            pod.is_answered(CASCADE.NoLongerPresent, "a", "b", at=self.SAID, put_in=True)
            read = pod.allergy()
            assert (read.listed, read.marked, read.asked) == (False, "abc", "")

        @pytest.mark.parametrize("name", ["a", "c"], ids=["its own name", "a new name"])
        def test_stays_off_the_list_where_a_hospital_only_repeats_itself(self, name):
            """stays off the list where the hospital only says the same again since"""
            pod = self.pod_of(self.NORTH, self.SOUTH)
            repeats(pod, "a", active(self.MAY), None if name == "a" else name)
            pod.is_answered(CASCADE.NoLongerPresent, *sorted({"a", "b", name}), at=self.SAID, put_in=True)
            assert pod.allergy() == Reads("active", False, "".join(sorted({"a", "b", name})))

        @pytest.mark.parametrize("verdict", [CASCADE.StillPresent, CASCADE.NotSureIfPresent], ids=name_of)
        def test_lets_a_later_active_settle_it_after_another_answer(self, verdict):
            """lets a later active settle it, unasked, where the answer put in was another"""
            assert self.put_in(self.NORTH, self.SOUTH, self.IN_MAY, verdict=verdict).allergy() == ACTIVE

        @pytest.mark.parametrize("verdict, reads", [
            (CASCADE.StillPresent, ACTIVE), (CASCADE.NotSureIfPresent, ACTIVE), (CASCADE.NoLongerPresent, Reads("active", False, "ab"))], ids=["still there", "not sure", "over"])
        @pytest.mark.parametrize("at", [SAID, None], ids=["a known day", "an unknown day"])
        def test_asks_no_more_once_they_answer_now(self, verdict, reads, at):
            """asks no more once the person answers in this pod, and does as they say"""
            pod = self.put_in(self.NORTH, self.SOUTH, self.IN_MAY, at=at)
            pod.is_answered(verdict, "a", "b")
            assert pod.allergy() == reads
