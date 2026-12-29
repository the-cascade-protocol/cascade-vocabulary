"""The headings a lab result is shown under, and the map a builder applies to LOINC to give a code its heading."""

import csv
from collections import Counter
from functools import cache

import pytest
from pyshacl import validate
from rdflib import Graph
from rdflib.namespace import RDF, SH, SKOS

from contract import CASCADE, ROOT
from ontologies import shapes, terms

MAP = ROOT / "maps" / "lab-headings.ttl"
CODES = ROOT / "tests" / "lab-headings" / "cascade-workbench-codes.tsv"
LOINC = "http://loinc.org/rdf/"
FIELDS = {CASCADE.whenClass: "class", CASCADE.whenComponent: "component", CASCADE.whenSystem: "system"}
# cascade-workbench's LAB_GROUPS (src/health/clinical/labGroups.ts), in its order.
APP_HEADINGS = ["Cholesterol", "Blood count", "Blood clotting", "Vitamins and iron", "Blood sugar", "Kidney",
                "Salts and minerals", "Liver", "Heart and muscle", "Thyroid", "Lungs", "Urine", "Infections and screening",
                "Other"]
# The lab codes of the boards' fixtures (cascade-workbench harness/boards/clinical-screens.tsx, fake/clinical.ts and
# fake/labsDense.ts) and the heading each is drawn under today.
BOARD_CODES = {"2093-3": "Cholesterol", "13457-7": "Cholesterol", "2085-9": "Cholesterol", "2571-8": "Cholesterol",
               "718-7": "Blood count", "6690-2": "Blood count", "777-3": "Blood count",
               "62292-8": "Vitamins and iron", "2276-4": "Vitamins and iron",
               "20150-9": "Lungs", "19926-5": "Lungs", "3016-3": "Thyroid"}
LOINC_NOTICE = ("This material contains content from LOINC (http://loinc.org). LOINC is copyright © Regenstrief "
                "Institute, Inc. and the Logical Observation Identifiers Names and Codes (LOINC) Committee and is "
                "available at no cost under the license at http://loinc.org/license. LOINC® is a registered United "
                "States trademark of Regenstrief Institute, Inc.")


@cache
def the_map():
    return Graph().parse(MAP, format="turtle")


def rules():
    """Each rule of the map: its step, what it keys on (a code or LOINC Table fields) and the heading it gives."""
    graph = the_map()
    found = []
    for rule in graph.subjects(RDF.type, CASCADE.LabHeadingRule):
        keys = {name: str(value) for predicate, name in FIELDS.items() if (value := graph.value(rule, predicate)) is not None}
        if (code := graph.value(rule, CASCADE.whenCode)) is not None:
            keys["code"] = str(code).removeprefix(LOINC)
        found.append((int(graph.value(rule, CASCADE.headingStep)), keys, graph.value(rule, CASCADE.givesHeading)))
    return found


def heading_of(fields):
    """The heading the map gives a code with these LOINC Table fields: the first step a rule of matches, by every value
    the rule names; none when no rule matches."""
    for step in sorted({step for step, _, _ in rules()}):
        given = {heading for s, keys, heading in rules() if s == step and all(fields.get(k) == v for k, v in keys.items())}
        if given:
            assert len(given) == 1, (fields, given)
            return given.pop()
    return None


def label(heading):
    return str(terms().value(heading, SKOS.prefLabel)) if heading is not None else "Other"


@cache
def app_codes():
    """cascade-workbench's hand-mapped codes, each with its heading and the LOINC 2.83 Table fields the map names."""
    with CODES.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def scheme_headings():
    return set(terms().subjects(SKOS.inScheme, CASCADE.LabResultHeadings))


class TestLabResultHeadings:
    """The headings a lab result is shown under · ontologies/cascade.ttl

    A page groups a person's lab results under plain-word headings. The vocabulary holds them as one SKOS scheme, each
    heading with its label and its place in the order that breaks a tie between two headings.
    """

    class TestGivenTheScheme:
        def test_holds_the_fourteen_headings_the_screens_draw_in_their_order(self):
            """holds the fourteen headings the screens draw, in their order

            The labels of the scheme's headings, read in the order of their `cascade:headingOrder`, are the fourteen of
            cascade-workbench's `LAB_GROUPS`, in its order, ending with Other.
            """
            ordered = sorted(scheme_headings(), key=lambda h: int(terms().value(h, CASCADE.headingOrder)))
            assert [str(terms().value(h, SKOS.prefLabel)) for h in ordered] == APP_HEADINGS

        def test_numbers_its_headings_from_1_with_no_gap(self):
            """numbers its headings from 1, each once

            The `cascade:headingOrder` values of the scheme's headings are 1 to 14, each once.
            """
            orders = sorted(int(terms().value(h, CASCADE.headingOrder)) for h in scheme_headings())
            assert orders == list(range(1, 15))

        def test_names_every_heading_as_a_top_concept(self):
            """names every heading as a top concept

            The scheme's `skos:hasTopConcept` values are its fourteen headings, the concepts `skos:inScheme` it.
            """
            assert len(scheme_headings()) == 14
            assert set(terms().objects(CASCADE.LabResultHeadings, SKOS.hasTopConcept)) == scheme_headings()


class TestLabHeadingsMap:
    """The map a builder applies to give a LOINC code its heading · maps/lab-headings.ttl

    The map keys only on the LOINC Table's CLASS, COMPONENT and SYSTEM, and on a short list of codes. Its rules are tried
    step by step, and the first step one of whose rules matches gives the heading; a code no rule matches has no heading
    and is shown under Other, as a result with no LOINC code is.
    """

    class TestGivenTheMap:
        def test_conforms_to_the_rule_shape(self):
            """conforms to the rule shape

            Every rule of the map is checked against `cascade:LabHeadingRuleShape`: one step, the keys that step takes and
            no other, and one heading of the scheme. The shape gives no message.
            """
            conforms, report, _ = validate(the_map(), shacl_graph=shapes())
            assert conforms, sorted(str(m) for m in report.objects(None, SH.resultMessage))

        def test_holds_at_least_one_rule_at_each_of_its_six_steps(self):
            """holds at least one rule at each of its six steps

            The steps the rules name are 1 to 6, and the map's rule count is between 130 and 300.
            """
            assert {step for step, _, _ in rules()} == set(range(1, 7))
            assert 130 <= len(rules()) <= 300

        def test_keys_no_two_rules_alike(self):
            """keys no two rules alike

            Two rules of one step with the same values for the same keys fail, whatever headings they give, since only
            one of them could ever be read.
            """
            keyed = Counter((step, tuple(sorted(keys.items()))) for step, keys, _ in rules())
            assert [key for key, count in keyed.items() if count > 1] == []

        def test_gives_only_headings_of_the_scheme(self):
            """gives only headings of the scheme

            Each rule's `cascade:givesHeading` is a heading of `cascade:LabResultHeadings`.
            """
            assert {heading for _, _, heading in rules()} - scheme_headings() == set()

    class TestGivenCascadeWorkbenchsHandMappedCodes:
        """given cascade-workbench's hand-mapped codes · tests/lab-headings/cascade-workbench-codes.tsv

        The 94 codes of cascade-workbench's `MAP` (src/health/clinical/labGroups.ts at refactor/492, 218b35a2), each
        with the heading the app gives it and the CLASS, COMPONENT and SYSTEM LOINC 2.83 gives it. A field is written
        only when the map names its value; a value the map does not name is left empty, which matches no rule, as the
        value itself would not. So the file holds no LOINC content beyond the codes and the values the map holds.
        """

        def test_holds_the_ninety_four_codes(self):
            """holds the ninety-four codes, each once"""
            codes = [row["code"] for row in app_codes()]
            assert len(codes) == 94 and len(set(codes)) == 94

        def test_gives_every_code_the_heading_the_app_gives_it(self):
            """gives every code the heading the app gives it

            The map, applied to each code and its fields, gives the heading the file lists for it.
            """
            differ = {row["code"]: (row["heading"], label(heading_of(row)))
                      for row in app_codes() if label(heading_of(row)) != row["heading"]}
            assert differ == {}

        def test_writes_only_values_the_map_names(self):
            """writes only values the map names

            Each CLASS, COMPONENT and SYSTEM the file writes is a value a rule of the map keys that field on.
            """
            named = {name: {keys[name] for _, keys, _ in rules() if name in keys} for name in FIELDS.values()}
            stray = sorted((row["code"], name, row[name]) for row in app_codes() for name in FIELDS.values()
                           if row[name] and row[name] not in named[name])
            assert stray == []

    class TestGivenTheBoardsCodes:
        def test_lands_every_code_under_the_heading_it_is_drawn_under(self):
            """lands every code under the heading it is drawn under today

            The twelve lab codes of the boards' fixtures are each given, by the map, the heading their board draws them
            under.
            """
            by_code = {row["code"]: row for row in app_codes()}
            assert {code: label(heading_of(by_code[code])) for code in BOARD_CODES} == BOARD_CODES

    class TestGivenCodesTheMapDoesNotPlace:
        def test_gives_a_code_with_no_field_the_map_names_no_heading(self):
            """gives a code with no field the map names no heading

            A code whose CLASS, COMPONENT and SYSTEM no rule names, and which no rule names by its code, has no heading,
            and its results are shown under Other.
            """
            assert heading_of({"code": "0-0", "class": "", "component": "", "system": ""}) is None

        @pytest.mark.parametrize("fields, heading", [
            pytest.param({"code": "2692-2", "class": "CHEM", "component": "Glucose"}, "Salts and minerals",
                         id="a code over its component"),
            pytest.param({"class": "CHEM", "component": "Creatinine", "system": "Urine"}, "Kidney",
                         id="a component in a system over the system"),
            pytest.param({"class": "HEM/BC", "component": "Hemoglobin", "system": "Urine"}, "Urine",
                         id="a system over a lab section"),
            pytest.param({"class": "UA", "component": "Glucose", "system": "Ser/Plas"}, "Urine",
                         id="a lab section over a component"),
            pytest.param({"class": "SERO", "component": "Thyroperoxidase Ab", "system": "Ser/Plas"}, "Thyroid",
                         id="a component over a broad class"),
        ])
        def test_takes_the_earlier_step_over_a_later_one(self, fields, heading):
            """takes the earlier step over a later one

            Fields that rules of two neighbouring steps match, each pair of steps once, are given the earlier step's
            heading: an exception by code over a component, a kidney test in urine over urine, urine over the blood
            count's section, urinalysis's section over a component, and a component over serology's broad class.
            """
            assert label(heading_of(fields)) == heading


class TestLoincNotice:
    """The LOINC notice · NOTICE

    The map holds values of the LOINC Table, so the repository carries the notice the LOINC licence (§10.1) asks of a
    product that incorporates LOINC content, word for word.
    """

    class TestGivenTheNotice:
        def test_carries_the_loinc_notice_word_for_word(self):
            """carries the LOINC notice word for word

            The text of `NOTICE`, its lines joined by spaces, holds the notice of the LOINC licence 5.8, §10.1.
            """
            text = " ".join((ROOT / "NOTICE").read_text(encoding="utf-8").split())
            assert LOINC_NOTICE in text
