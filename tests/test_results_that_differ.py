"""What the entry of a lab result says when its records give different values, in every order their documents can be
imported in: whose flags it shows, and the words that say another record gives another value."""

import re
from dataclasses import dataclass
from itertools import permutations

import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import SKOS, XSD

from contract import CASCADE, PROV, query
from ontologies import terms
from test_allergies_called_over import Allergy
from test_allergies_called_over import told as allergy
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
    said: tuple = ()  # the words the source gave for a flag

    def triples(self, subject):
        for text in self.said:
            yield subject, CASCADE.resultInterpretationText, Literal(text)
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
    """The documents, the codes of the flags the entry of them shows, each word with the other record it is said of, and each
    flag the entry shows of a component, with the component's LOINC code and number.
    `certain` joins them by the one business identifier and code of one organization (R18), and `matched` has the matcher
    say so and not a person."""
    documents: tuple
    flags: tuple = ()
    words: dict = None
    certain: bool = False
    matched: bool = False
    parts: tuple = ()

    @property
    def said(self):
        return self.flags, {word: {other} for word, other in (self.words or {}).items()}, self.parts


def either(name, older, newer, **expected):
    """A case of two documents."""
    return {name: Case((older, newer), **expected)}


CASES = {
    # The five of cascade-runtime-js#1564.
    **either("a waiting record and a critical one", number("north", OLD, "7.1", "HH"), Result("south", NEW, status="registered"),
             flags=("HH",)),
    **either("a waiting record with a flag of its own", number("north", OLD, "7.1"), Result("south", NEW, Gives(flags=("HH",)), "registered"),
             flags=("HH",)),
    **either("a dangerous number beside an older one flagged normal", number("north", OLD, "4.1", "N"), number("south", NEW, "7.1"),
             words={VALUES: "north"}),
    **either("an ordinary number beside an older one flagged critical", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("an ordinary number flagged normal beside an older one flagged critical", number("north", OLD, "7.1", "HH"),
             number("south", NEW, "4.1", "N"), flags=("N",), words={VALUES: "north", CRITICAL: "north"}),
    # One value.
    **either("one number written 7.1 and 7.10, in mmol/L and mmol/l", number("north", OLD, "7.1", "H"), number("south", NEW, "7.10", unit="mmol/l"),
             flags=("H",)),
    **either("one number, each with a flag", number("north", OLD, "7.1", "H"), number("south", NEW, "7.1", "N"), flags=("H", "N")),
    **either("one answer in words, in two cases", words("north", OLD, "POSITIVE", "A"), words("south", NEW, "Positive "), flags=("A",)),
    **either("one coded answer", Result("north", OLD, Gives(answer="http://snomed.info/id/1", flags=("A",))),
             Result("south", NEW, Gives(answer="http://snomed.info/id/1")), flags=("A",)),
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
             flags=("A",)),
    # One says that it corrects the other.
    **either("a corrected result of the same identifier", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1", status="corrected"),
             certain=True),
    **either("a corrected result with no number, of the same identifier", number("north", OLD, "7.1", "HH"),
             Result("south", NEW, status="corrected"), certain=True),
    **either("a corrected result only joined", number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1", status="corrected"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("an older corrected result of the same identifier, flagged critical", number("north", OLD, "7.1", "HH", status="corrected"),
             number("south", NEW, "4.1", "N"), certain=True, flags=("N",), words={VALUES: "north", CRITICAL: "north"}),
    **either("two corrected results of the same identifier", number("north", OLD, "7.1", "HH", status="corrected"),
             number("south", NEW, "4.1", status="amended"), certain=True, words={VALUES: "north", CRITICAL: "north"}),
    # No number is shown.
    **either("a newer record that the test was called off", number("north", OLD, "7.1", "HH"), Result("south", NEW, status="cancelled"),
             words={CRITICAL: "north"}),
    **either("a newer corrected record with no number, only joined", number("north", OLD, "5.9", "H"), Result("south", NEW, status="amended"),
             words={UNSHOWN: "north"}),
    **either("an older record that the number was not observed", Result("north", OLD, Gives("7.1", flags=("HH",)), absent=True),
             number("south", NEW, "4.1"), words={"says-no": "north"}),
    # One was called off: it holds a number, and its critical flag is said.
    **either("an older number that was called off", number("north", OLD, "7.1", "HH", status="cancelled"), number("south", NEW, "4.1"),
             words={CRITICAL: "north"}),
    **either("an older number that was called off, flagged high", number("north", OLD, "7.1", "H", status="cancelled"), number("south", NEW, "4.1")),
    **either("an older number that was called off, and a waiting record", number("north", OLD, "7.1", "HH", status="cancelled"),
             Result("south", NEW, status="registered"), words={CRITICAL: "north"}),
    **either("a newer number that was called off, which hides the older and is not shown", number("north", OLD, "4.1"),
             number("south", NEW, "7.1", "HH", status="cancelled"), words={CRITICAL: "south"}),
    # A record with no number, and a flag, beside another's number.
    **{f"a number, and a record with none that is {status} and flagged normal": Case(
        (number("south", NEW, "7.1"), Result("north", OLD, Gives(flags=("N",)), status)))
       for status in ("final", "registered", "cancelled", "corrected")},
    **either("a critical number, and a waiting record flagged normal", number("north", OLD, "7.1", "HH"),
             Result("south", NEW, Gives(flags=("N",)), "registered"), flags=("HH",)),
    **either("a number, and a record with none that is flagged normal and high", number("south", NEW, "7.1"),
             Result("north", OLD, Gives(flags=("N", "H"))), flags=("H",)),
    **either("a number, and a record with none that was called off and is flagged critical", number("south", NEW, "4.1"),
             Result("north", OLD, Gives(flags=("HH",)), "cancelled"), flags=("HH",)),
    **either("a number, and a record with none whose flag is not one of how normal it is", number("south", NEW, "7.1"),
             Result("north", OLD, Gives(flags=("POS",))), words={UNSHOWN: "north"}),
    **either("a blood pressure, and a record with none that is flagged normal", pressure("south", NEW, "210", "80"),
             Result("north", OLD, Gives(flags=("N",)))),
    **either("no number is shown, and the record that says so is flagged normal", number("north", OLD, "7.1", "HH"),
             Result("south", NEW, Gives(flags=("N",)), "amended"), flags=("N",), words={CRITICAL: "north"}),
    # A reason in words alone hides no number (C6g).
    **{f"a newer final record with a reason in words alone, joined by {by}": Case(
        (number("north", OLD, "7.1", "HH"), Result("south", NEW, reason=True)), ("HH",), matched=matched)
       for by, matched in (("a person", False), ("the matcher", True))},
    # Blood pressures.
    **either("one blood pressure", pressure("north", OLD, "120", "80"), pressure("south", NEW, "120.0", "80")),
    **either("two blood pressures, the older flagged critical", pressure("north", OLD, "210", "80", "HH"), pressure("south", NEW, "120", "80"),
             words={VALUES: "north", CRITICAL: "north"}),
    **either("one blood pressure, the older flagged critical", pressure("north", OLD, "210", "80", "HH"), pressure("south", NEW, "210.0", "80"),
             parts=(("8480-6", "210", "HH"),)),
    **either("one blood pressure, each flagged", pressure("north", OLD, "210", "80", "H"), pressure("south", NEW, "210", "80", "HH"),
             parts=(("8480-6", "210", "H"), ("8480-6", "210", "HH"))),
    **either("two blood pressures, each flagged", pressure("north", OLD, "210", "80", "HH"), pressure("south", NEW, "160", "80", "H"),
             words={VALUES: "north", CRITICAL: "north"}, parts=(("8480-6", "160", "H"),)),
    **either("a critical blood pressure, and a waiting record", pressure("north", OLD, "210", "80", "HH"), Result("south", NEW, status="registered"),
             parts=(("8480-6", "210", "HH"),)),
    **either("a blood pressure, and a record whose systolic has a flag and no number",
             Result("north", OLD, parts=(Gives(flags=("HH", "N"), code=SYSTOLIC),)), pressure("south", NEW, "120", "80"),
             parts=(("8480-6", None, "HH"),)),
    **either("a critical blood pressure after which the test was called off", pressure("north", OLD, "210", "80", "HH"),
             Result("south", NEW, status="cancelled"), words={CRITICAL: "north"}),
    **either("a blood pressure and its systolic alone", pressure("north", OLD, "120", "80", "H"), pressure("south", NEW, "120"),
             words={UNSHOWN: "north"}),
    "a flag on the whole of an older blood pressure": Case(
        (Result("north", OLD, Gives(flags=("N",)), parts=pressure("", "", "120", "80").parts), pressure("south", NEW, "210", "80")),
        words={VALUES: "north"}),
    "three records, two of one number": Case(
        (number("north", OLD, "7.1", "HH"), number("east", "2026-10-15", "4.10", "N"), number("south", NEW, "4.1")),
        flags=("N",), words={VALUES: "north", CRITICAL: "north"}),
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
    """The codes of the flags the one entry shows, each of its words with the records it is said of, the one the entry shows
    left out, and each flag it shows of a component, with the component's code and number."""
    store = pod.derived(engine, EVERYDAY)
    triples = list(store.triples())
    flags = tuple(sorted(str(o).removeprefix(FLAG) for _, p, o in triples if p == CASCADE.showsFlag))
    listed = {}
    for row in store.select(query("reads/disagreements.rq")):
        listed.setdefault(str(row["disagreement"]), set()).add(name_of(row["other"]))
    of = {}
    for s, p, o in triples:
        of.setdefault((s, p), []).append(o)
    number_of = lambda part: next((str(number) for node in of.get((part, CASCADE.resultQuantity), ())
                                   for number in of[node, CASCADE.writtenValue]), None)
    parts = {(str(code).rpartition("/")[2], number_of(part), str(flag).removeprefix(FLAG))
             for _, p, part in triples if p == CASCADE.showsFlaggedComponent
             for code in of[part, CASCADE.testCode] for flag in of[part, CASCADE.resultInterpretationCode]
             if str(flag) != FLAG + "N"}
    return flags, listed, tuple(sorted(parts, key=str))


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
            assert shows(told(case, order)) == case.said

        @pytest.mark.parametrize("case", CASES.values(), ids=CASES)
        def test_says_the_same_on_rdflib(self, case):
            """says the same on rdflib too"""
            assert shows(told(case, case.documents), "rdflib") == case.said

    class TestGivenOneRecord:
        """given one record"""

        def test_shows_its_flags_and_no_word(self):
            """shows its flags, and no word"""
            alone = Case((number("north", OLD, "7.1", "HH"),), ("HH",))
            pod = told(Case(()), alone.documents)
            assert shows(pod) == (("HH",), {}, ())

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        @pytest.mark.parametrize("systolic, diastolic, parts", [
            pytest.param(("HH",), (), (("8480-6", "210", "HH"),), id="the systolic critical"),
            pytest.param(("HH",), ("N",), (("8480-6", "210", "HH"),), id="the systolic critical and the diastolic normal"),
            pytest.param(("H",), ("POS",), (("8462-4", "80", "POS"), ("8480-6", "210", "H")), id="each with a flag"),
            pytest.param(("N",), ("N",), (), id="both normal"),
            pytest.param((), (), (), id="neither flagged"),
        ])
        @pytest.mark.parametrize("status", ["final", "cancelled"])
        def test_shows_which_part_of_a_blood_pressure_is_flagged(self, status, systolic, diastolic, parts, engine):
            """shows which part of a blood pressure is flagged, and never as a flag of the whole

            A 210 over 80 whose source flagged the 210 critical says so of the 210 (cascade:showsFlaggedComponent). A
            part flagged normal is not said, and POS, which the hierarchy does not place, is.
            """
            alone = Result("north", OLD, status=status, parts=(Gives("210", "mm[Hg]", systolic, code=SYSTOLIC), Gives("80", "mm[Hg]", diastolic, code=DIASTOLIC)))
            assert shows(told(Case(()), (alone,)), engine) == ((), {}, parts)

    class TestGivenAnAllergyAndAResult:
        """given an allergy one record calls over and another active, and a result whose records differ"""

        @staticmethod
        def stating(words, *flags):
            return (("resultValueKind", CASCADE.TextResultValue), ("resultValueText", words),
                    *(("resultInterpretationCode", URIRef(FLAG + flag)) for flag in flags))

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_says_of_the_allergy_no_word_of_a_result(self, engine):
            """says of the allergy no word of a result, whatever its records state"""
            pod = allergy(Allergy("active", OLD, more=self.stating("7.1", "HH")), Allergy("resolved", NEW, more=self.stating("4.1")))
            assert shows(pod, engine)[1].keys() == {"still-active"}

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_says_of_the_result_no_word_of_an_allergy(self, engine):
            """says of the result no word of an allergy, whatever its records state"""
            documents = (number("north", OLD, "7.1", "HH"), number("south", NEW, "4.1"))
            pod = told(Case(documents), documents)
            for of, made, status in (("north", OLD, "active"), ("south", NEW, "resolved")):
                pod.add((URIRef(f"urn:x:version:{of}-{made}"), CASCADE.clinicalStatus, Literal(status)))
            assert shows(pod, engine)[1].keys() == {VALUES, CRITICAL}


class TestTheCodesTheRuleNames:
    """The codes the rule names · queries/derivations/results-beside-the-one-shown.rq, cascade:ResultFlagMeanings"""

    def test_are_those_under_abnormal_and_under_critical_abnormal(self):
        """are those the vocabulary's hierarchy has at or under A, and at or under AA

        So each flag whose meaning is other than normal is one, and N, the one code that means normal, is none.
        """
        scheme = terms()

        def under(code):
            return {str(each).removeprefix(FLAG) for each in scheme.transitive_subjects(SKOS.broader, URIRef(FLAG + code))}

        lists = [set(re.findall(r"<" + re.escape(FLAG) + r"([^>]+)>", each))
                 for each in re.findall(r" IN \(([^()]*)\)", query("derivations/results-beside-the-one-shown.rq")) if FLAG in each]
        matched = {str(scheme.value(each, SKOS.exactMatch)).removeprefix(FLAG): str(scheme.value(each, SKOS.notation))
                   for each in scheme.subjects(SKOS.inScheme, CASCADE.ResultFlagMeanings)}
        assert {frozenset(each) for each in lists} == {frozenset(under("AA")), frozenset(under("A"))}
        assert set(matched) - under("A") == {"N"}
        assert under("N") == {"N"}
