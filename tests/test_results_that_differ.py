"""What the entry of a lab result says when its records give different values, in every order their documents can be
imported in: whose flags it shows, and the words that say another record gives another value."""

from dataclasses import dataclass
from itertools import permutations

import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import XSD

from contract import CASCADE, PROV, query
from test_entry_disagreements import Clinics, Said, name_of, record
from test_newest_document import CURRENT_VERSION, EVERYDAY, PERSON

FLAG = "https://ns.cascadeprotocol.org/codes/observationinterpretation/"
SYSTOLIC, DIASTOLIC, POTASSIUM = (URIRef(f"http://loinc.org/rdf/{code}") for code in ("8480-6", "8462-4", "2823-3"))
VALUES, UNITS, CRITICAL, UNSHOWN = ("different-result-values", "different-result-units", "critical-value-not-shown", "flag-not-shown")
OLD, NEW = "2026-10-01", "2026-11-01"


@dataclass(frozen=True)
class Gives:
    """One value, as a result or a component of one states it: a number in a unit, words, a boolean or a coded answer."""
    number: str | None = None
    unit: str | None = "mmol/L"
    flags: tuple = ()
    words: str | None = None
    comparator: str | None = None
    answer: str | None = None
    yes: bool | None = None
    code: URIRef | None = None

    def triples(self, subject):
        for flag in self.flags:
            yield subject, CASCADE.resultInterpretationCode, URIRef(FLAG + flag)
        if self.code is not None:
            yield subject, CASCADE.testCode, self.code
        kind = ("Quantity" if self.number is not None else "Text" if self.words is not None else
                "Coded" if self.answer is not None else "Boolean" if self.yes is not None else None)
        if kind is not None:
            yield subject, CASCADE.resultValueKind, CASCADE[f"{kind}ResultValue"]
        if self.words is not None:
            yield subject, CASCADE.resultValueText, Literal(self.words)
        if self.yes is not None:
            yield subject, CASCADE.resultValueBoolean, Literal(self.yes)
        if self.answer is not None:
            yield subject, CASCADE.resultValueCode, URIRef(self.answer)
        if self.number is not None:
            node = URIRef(f"{subject}-quantity")
            yield subject, CASCADE.resultQuantity, node
            yield node, CASCADE.writtenValue, Literal(self.number)
            yield node, CASCADE.decimalValue, Literal(self.number, datatype=XSD.decimal, normalize=False)
            if self.unit is not None:
                yield node, CASCADE.ucumUnit, Literal(self.unit)
            if self.comparator is not None:
                yield node, CASCADE.quantityComparator, Literal(self.comparator)


@dataclass(frozen=True)
class Result:
    of: str
    made: str
    gives: Gives = Gives()
    status: str | None = "final"
    parts: tuple = ()
    absent: bool = False
    reason: bool = False  # gives a reason in words for having no value, and no code


def number(of, made, value, *flags, unit="mmol/L", status="final", **more):
    return Result(of, made, Gives(value, unit, flags, **more), status)


def words(of, made, value, *flags):
    return Result(of, made, Gives(words=value, flags=flags))


def pressure(of, made, systolic, diastolic=None, *flags):
    """A blood pressure as FHIR sends one: no value of its own, and a flag on its systolic."""
    return Result(of, made, parts=(Gives(systolic, "mm[Hg]", flags, code=SYSTOLIC),
                                   *([] if diastolic is None else [Gives(diastolic, "mm[Hg]", code=DIASTOLIC)])))


@dataclass(frozen=True)
class Case:
    """The documents, the records whose flags the entry of them shows, and each word with the other record it is said of.
    `certain` joins them by the one business identifier and code of one organization (R18), and `matched` has the matcher
    say so and not a person."""
    documents: tuple
    flags: tuple = ()
    words: dict = None
    certain: bool = False
    matched: bool = False


def either(name, older, newer, **expected):
    """A case of two documents."""
    return {name: Case((older, newer), **expected)}


CASES = {
    # The five of cascade-runtime-js#1564.
    **either("a waiting record and a critical one", number("north", OLD, "7.1", "HH"), Result("south", NEW, status="registered"),
             flags=("north",)),
    **either("a waiting record with a flag of its own", number("north", OLD, "7.1"), Result("south", NEW, Gives(flags=("HH",)), "registered"),
             flags=("south",)),
    **either("a dangerous number beside an older one flagged normal", number("north", OLD, "4.1", "N"), number("south", NEW, "7.1"),
             words={VALUES: "north"}),
    **either("an ordinary number beside an older one flagged critical", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("an ordinary number flagged normal beside an older one flagged critical", number("north", OLD, "7.1", "HH"),
             number("south", NEW, "4.1", "N"), flags=("south",), words={VALUES: "north", CRITICAL: "north"}),
    # One value.
    **either("one number written 7.1 and 7.10, in mmol/L and mmol/l", number("north", OLD, "7.1", "H"), number("south", NEW, "7.10", unit="mmol/l"),
             flags=("north",)),
    **either("one number, each with a flag", number("north", OLD, "7.1", "H"), number("south", NEW, "7.1", "N"), flags=("north", "south")),
    **either("one answer in words, in two cases", words("north", OLD, "POSITIVE", "A"), words("south", NEW, "Positive "), flags=("north",)),
    **either("one coded answer", Result("north", OLD, Gives(answer="http://snomed.info/id/1", flags=("A",))),
             Result("south", NEW, Gives(answer="http://snomed.info/id/1")), flags=("north",)),
    # Two values.
    **either("one number in two units", number("north", OLD, "190", "HH", unit="mg/dL"), number("south", NEW, "10.5"),
             words={UNITS: "north", CRITICAL: "north"}),
    **either("a number and the same with a comparator", number("north", OLD, "7.1", "H", comparator=">"), number("south", NEW, "7.1"),
             words={VALUES: "north"}),
    **either("a number and words", words("north", OLD, "critical", "LL"), number("south", NEW, "4.1"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("two coded answers of one code system", Result("north", OLD, Gives(answer="http://snomed.info/id/1", flags=("A",))),
             Result("south", NEW, Gives(answer="http://snomed.info/id/2")), words={VALUES: "north"}),
    # What no rule compares.
    **either("two answers in words", words("north", OLD, "Detected", "A"), words("south", NEW, "Not seen"), words={UNSHOWN: "north"}),
    **either("two answers in words, the older flagged critical", words("north", OLD, "Detected", "AA"), words("south", NEW, "Not seen"),
             words={CRITICAL: "north"}),
    **either("two answers in words, the older flagged normal", words("north", OLD, "Not seen", "N"), words("south", NEW, "Detected")),
    **either("two answers in words, each flagged abnormal", words("north", OLD, "Detected", "A"), words("south", NEW, "Seen", "A"),
             flags=("south",)),
    # One says that it corrects the other.
    **either("a corrected result of the same identifier", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1", status="corrected"),
             certain=True),
    **either("a corrected result with no number, of the same identifier", number("north", OLD, "7.1", "HH"),
             Result("south", NEW, status="corrected"), certain=True),
    **either("a corrected result only joined", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1", status="corrected"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("an older corrected result of the same identifier, flagged critical", number("north", OLD, "7.1", "HH", status="corrected"),
             number("south", NEW, "4.1", "N"), certain=True, flags=("south",), words={VALUES: "north", CRITICAL: "north"}),
    **either("two corrected results of the same identifier", number("north", OLD, "7.1", "HH", status="corrected"),
             number("south", NEW, "4.1", status="amended"), certain=True, words={VALUES: "north", CRITICAL: "north"}),
    # No number is shown.
    **either("a newer record that the test was called off", number("north", OLD, "7.1", "HH"), Result("south", NEW, status="cancelled"),
             words={CRITICAL: "north"}),
    **either("a newer corrected record with no number, only joined", number("north", OLD, "5.9", "H"), Result("south", NEW, status="amended"),
             words={UNSHOWN: "north"}),
    **either("an older record that the number was not observed", Result("north", OLD, Gives("7.1", flags=("HH",)), absent=True),
             number("south", NEW, "4.1"), words={"says-no": "north"}),
    **either("an older number that was called off", number("north", OLD, "7.1", "HH", status="cancelled"), number("south", NEW, "4.1")),
    # A reason in words alone hides no number (C6g).
    **{f"a newer final record with a reason in words alone, joined by {by}": Case(
        (number("north", OLD, "7.1", "HH"), Result("south", NEW, reason=True)), ("north",), matched=matched)
       for by, matched in (("a person", False), ("the matcher", True))},
    # Blood pressures.
    **either("one blood pressure", pressure("north", OLD, "120", "80"), pressure("south", NEW, "120.0", "80")),
    **either("two blood pressures, the older flagged critical", pressure("north", OLD, "210", "80", "HH"), pressure("south", NEW, "120", "80"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("a blood pressure and its systolic alone", pressure("north", OLD, "120", "80", "H"), pressure("south", NEW, "120"),
             words={UNSHOWN: "north"}),
    "a flag on the whole of an older blood pressure": Case(
        (Result("north", OLD, Gives(flags=("N",)), parts=pressure("", "", "120", "80").parts), pressure("south", NEW, "210", "80")),
        words={VALUES: "north"}),
    "three records, two of one number": Case(
        (number("north", OLD, "7.1", "HH"), number("east", "2026-10-15", "4.10", "N"), number("south", NEW, "4.1")),
        flags=("east",), words={VALUES: "north", CRITICAL: "north"}),
}
ORDERS = [pytest.param(case, order, id=f"{name}, order {at}") for name, case in CASES.items()
          for at, order in enumerate(permutations(case.documents), 1)]


def told(case, documents):
    pod = Clinics(CASCADE.LaboratoryTestResult)
    for each in documents:
        said = Said(each.of, each.made, each.status, None, (("statedAbsent", True),) if each.absent else ())
        pod.brought(said)
        version = URIRef(f"urn:x:version:{said.words.replace(' ', '-')}")
        pod.add(*each.gives.triples(version))
        if each.reason:
            pod.add((version, CASCADE.valueAbsentForReason, URIRef(f"{version}-absent")),
                    (URIRef(f"{version}-absent"), CASCADE.absentValueProperty, CASCADE.resultValueKind))
        for at, part in enumerate(each.parts):
            node = URIRef(f"{version}-part-{at}")
            pod.add((version, CASCADE.component, node), *part.triples(node))
    names = [record(each.of) for each in case.documents]
    judgment = pod.judged(CASCADE.Same, *names)
    if case.matched:
        rules, row, assertion = (URIRef(f"urn:x:{name}") for name in ("rule-list-version", "rule-row", "assertion"))
        pod.triples.remove((judgment, PROV.wasAttributedTo, PERSON))
        pod.add((judgment, PROV.wasAttributedTo, CASCADE.CascadeMatcher), (judgment, CASCADE.matcherRule, CASCADE.SameBusinessIdentifierAndTestCodeWithinOneOrganizationRule),
                (URIRef("urn:x:rule-list"), CURRENT_VERSION, rules), (row, CASCADE.rowOfRuleListVersion, rules),
                (row, CASCADE.matcherRule, CASCADE.SameBusinessIdentifierAndTestCodeWithinOneOrganizationRule), (row, CASCADE.queryHash, Literal("hash")),
                (assertion, CASCADE.assertedUnderRuleListVersion, rules), (assertion, CASCADE.assertedJudgment, judgment))
    if case.certain or case.matched:
        pod.add((judgment, CASCADE.justification, CASCADE.SameBusinessIdentifierAndTestCodeWithinOneOrganization))
    return pod


def shows(pod, engine="oxigraph"):
    """The records whose flags the one entry shows, and each of its words with the records it is said of, the one the
    entry shows left out."""
    store = pod.derived(engine, EVERYDAY)
    triples = list(store.triples())
    flags = tuple(sorted(name_of(o) for _, p, o in triples if p == CASCADE.flagsFrom))
    listed = {}
    for row in store.select(query("reads/disagreements.rq")):
        listed.setdefault(str(row["disagreement"]), set()).add(name_of(row["other"]))
    return flags, listed


class TestWhatTheEntryOfAResultSaysOfItsRecords:
    """What the entry of a result says of its records · queries/derivations/results-beside-the-one-shown.rq,
    queries/reads/disagreements.rq

    @rule currency C6i
    """

    class TestGivenTheResultsOfSeveralClinicsJoined:
        """given the results of several clinics, joined and imported in any order"""

        @pytest.mark.parametrize("case, order", ORDERS)
        def test_shows_the_flags_of_the_value_it_shows_and_says_that_another_is_given(self, case, order):
            """shows the flags of the value it shows, and says that another is given

            A flag is an assessment of its own record's value, so a 7.1 never reads as normal by the flag of a 4.1, and a
            critical flag of a number that is not shown is said by a word.
            """
            assert shows(told(case, order)) == (case.flags, {word: {other} for word, other in (case.words or {}).items()})

        @pytest.mark.parametrize("case", CASES.values(), ids=CASES)
        def test_says_the_same_on_rdflib(self, case):
            """says the same on rdflib too"""
            assert shows(told(case, case.documents), "rdflib") == (
                case.flags, {word: {other} for word, other in (case.words or {}).items()})

    class TestGivenOneRecord:
        """given one record"""

        def test_shows_its_flags_and_no_word(self):
            """shows its flags, and no word"""
            alone = Case((number("north", OLD, "7.1", "HH"),), ("north",))
            pod = told(Case(()), alone.documents)
            assert shows(pod) == (("north",), {})
