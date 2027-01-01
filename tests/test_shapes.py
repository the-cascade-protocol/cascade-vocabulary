import json
from functools import cache
from urllib.parse import quote

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, SH, SKOS

from contract import CASCADE, ROOT
from engines import literals_as_written
from manifests import MF, path
from naming_vectors import VECTORS, vectors

SHT = Namespace("http://www.w3.org/ns/shacl-test#")
CASES = ROOT / "tests" / "shape-cases"


@cache
def parsed(file):
    """A file's graph with its literals as written, so `"1"^^xsd:boolean` stays that and is not read as true."""
    with literals_as_written():
        return Graph().parse(file, format="turtle")


@cache
def shapes():
    graph = Graph()
    for file in sorted(ROOT.glob("ontologies/*.shapes.ttl")):
        graph += parsed(file)
    return graph


@cache
def ontology():
    graph = Graph()
    for file in sorted(ROOT.glob("ontologies/*.ttl")):
        if not file.name.endswith(".shapes.ttl"):
            graph += parsed(file)
    return graph


def path_of(graph, node):
    if node is None or isinstance(node, URIRef):
        return node
    inverse = graph.value(node, SH.inversePath)
    if inverse is not None:
        return ("^", path_of(graph, inverse))
    return tuple(path_of(graph, step) for step in Collection(graph, node))


@cache
def cases():
    """Each case's file, by its name, with the (node shape, path) of each result its manifest says it reports."""
    manifest = parsed(CASES / "manifest.ttl")
    found = {}
    for entry in manifest.subjects(RDF.type, SHT.Validate):
        result = manifest.value(entry, MF.result)
        found[str(entry).rpartition("#")[2]] = (
            path(manifest.value(manifest.value(entry, MF.action), SHT.dataGraph)),
            frozenset((shape, path_of(manifest, manifest.value(r, SH.resultPath)))
                      for r in manifest.objects(result, SH.result) for shape in manifest.objects(r, SH.sourceShape)))
    return found


@cache
def severity_pins():
    """The severities a manifest pins for a result, by case, then by (node shape, path); a result pinning none is any."""
    manifest = parsed(CASES / "manifest.ttl")
    return {str(entry).rpartition("#")[2]: {
                (shape, path_of(manifest, manifest.value(r, SH.resultPath))): set(manifest.objects(r, SH.resultSeverity))
                for r in manifest.objects(manifest.value(entry, MF.result), SH.result)
                for shape in manifest.objects(r, SH.sourceShape) if (r, SH.resultSeverity, None) in manifest}
            for entry in manifest.subjects(RDF.type, SHT.Validate)}


def node_shape(shape):
    return shape if (shape, RDF.type, SH.NodeShape) in shapes() else shapes().value(None, SH.property, shape)


@cache
def validated():
    """One validation of every case: each file's own nodes are its alone, as its IRIs are relative to it. A node a file only
    names, and one it links to as a value, is its too where no file describes it."""
    data, owner, named = Graph(), {}, {}
    for name, (file, _) in cases().items():
        data += parsed(file)
        owner |= {node: name for node in parsed(file).subjects()}
        named |= {node: name for node in parsed(file).objects()}
    owner = named | owner
    _, report, _ = validate(data, shacl_graph=shapes())
    found, severity = {name: set() for name in cases()}, {name: {} for name in cases()}
    for result in report.objects(None, SH.result):
        name = owner[report.value(result, SH.focusNode)]
        key = (node_shape(report.value(result, SH.sourceShape)), path_of(report, report.value(result, SH.resultPath)))
        found[name].add(key)
        severity[name].setdefault(key, set()).add(report.value(result, SH.resultSeverity))
    return found, severity


def reported():
    """What validating every case reports, by case: the (node shape, path) of each result."""
    return validated()[0]


def severities():
    """The severities each case's results carry, by case, then by (node shape, path)."""
    return validated()[1]


def name_shape_select():
    [constraint] = shapes().objects(CASCADE.ServerRecordNameShape, SH.sparql)
    return str(shapes().value(constraint, SH.select))


def server_vectors():
    return [vector for vector in vectors() if vector.rule == "RecordFromServerNamingRule" and "%" not in vector.inputs[0]]


def records(pairs):
    graph = Graph()
    for name, vector in pairs:
        graph.add((URIRef(name), CASCADE.sourceUrl, URIRef("/".join(vector.inputs))))
    return graph


def servers(pairs):
    graph = Graph()
    for name, vector in pairs:
        graph.add((URIRef(name), RDF.type, CASCADE.Server))
        graph.add((URIRef(name), CASCADE.serverBaseUrl, Literal(vector.inputs[0])))
    return graph


def selectable_codes(concepts):
    """Each code of the concepts and of theirs, at every depth, but one HL7 marks notSelectable or abstract (a heading, not a
    code a coding may carry), percent-encoded as XPath's fn:encode-for-uri does, every character but letters, digits and - _ . ~"""
    for concept in concepts:
        if not any(p["code"] in ("notSelectable", "abstract") and p.get("valueBoolean") for p in concept.get("property", [])):
            yield quote(concept["code"], safe="")
        yield from selectable_codes(concept.get("concept", []))


HL7_CODE_SYSTEM_ROWS = [
    (CASCADE.DataAbsentReasonCodeShape, CASCADE.DataAbsentReason, "CodeSystem-data-absent-reason.json"),
    (CASCADE.NullFlavorCodeShape, CASCADE.NullFlavor, "CodeSystem-v3-NullFlavor.json"),
    (CASCADE.ObservationInterpretationCodeShape, CASCADE.ObservationInterpretation,
     "CodeSystem-v3-ObservationInterpretation.json"),
    (CASCADE.ReferenceRangeMeaningCodeShape, CASCADE.ReferenceRangeMeaning, "CodeSystem-referencerange-meaning.json"),
]
HL7_IDS = ["DataAbsentReason", "NullFlavor", "ObservationInterpretation", "ReferenceRangeMeaning"]
HL7_CODE_SYSTEMS = pytest.mark.parametrize("shape, system, file", HL7_CODE_SYSTEM_ROWS, ids=HL7_IDS)
HL7_SYSTEM_FILES = pytest.mark.parametrize("system, file", [row[1:] for row in HL7_CODE_SYSTEM_ROWS], ids=HL7_IDS)


class TestShapesThatFindAWrongPod:
    """Shapes that find a wrong pod · ontologies/*.shapes.ttl, tests/shape-cases/

    The shapes say what a record, a judgment or a file of a pod must state. A shape case is a small file, valid or broken
    in one way, and the manifest beside the cases lists what validating each reports: which shape, and at which property.
    """

    class TestGivenAShapeCase:
        @pytest.mark.parametrize("name", sorted(cases()))
        def test_reports_exactly_the_results_the_manifest_lists_for_it(self, name):
            """reports exactly the results the manifest lists for it

            For each shape case, the (shape, property) pairs that validating it reports are compared with the pairs its
            manifest entry lists, and the severity the manifest pins for a pair is compared with the severity reported.
            """
            expected, found = cases()[name][1], reported()[name]
            assert found == expected, {"expected": sorted(map(str, expected)), "reported": sorted(map(str, found))}
            unpinned = {str(key): sorted(map(str, severity)) for key, severity in severity_pins()[name].items()
                        if severities()[name].get(key) != severity}
            assert unpinned == {}


class TestNameShapes:
    """Shapes that check a name against the address it comes from · cascade:ServerRecordNameShape, cascade:ServerNameShape

    A record pulled from a server, and the server itself, are named from an address by a naming rule, which is a SPARQL
    query. Each shape embeds its rule's query, so validating a pod finds a name that the rule does not give.
    """

    class TestGivenARecordWithASourceAddress:
        """given a record with a source address

        A record pulled from a server keeps the address it was fetched from, as `cascade:sourceUrl`, and its name is the
        one `RecordFromServerNamingRule` gives for that address.
        """

        def test_embeds_the_query_of_its_naming_rule_after_binding_its_inputs(self):
            """embeds the query of `RecordFromServerNamingRule` after binding its inputs"""
            rule = (VECTORS / "RecordFromServerNamingRule.rq").read_text(encoding="utf-8")
            body = rule.split(" WHERE {\n", 1)[1].rsplit("\n}", 1)[0]
            select = name_shape_select()
            assert body in select
            assert select.index("AS ?input3") < select.index(body)

        def test_accepts_each_server_vectors_name_for_its_address_and_no_other_name(self):
            """accepts each server vector's name for its address, and no other vector's name for it

            A record at each vector's address, named as the vector says, passes the shape; the same records with the names
            rotated one place along all fail it.
            """
            found = server_vectors()
            assert len(found) >= 2
            conforms, _, _ = validate(records((vector.expected, vector) for vector in found), shacl_graph=shapes())
            assert conforms
            swapped = records(zip([vector.expected for vector in found[1:] + found[:1]], found))
            _, report, _ = validate(swapped, shacl_graph=shapes())
            assert {str(node) for node in report.objects(None, SH.focusNode)} == {vector.expected for vector in found}

        def test_leaves_alone_an_address_that_holds_a_delete_character(self):
            """leaves alone an address that holds a delete character

            A record whose `cascade:sourceUrl` holds the control character U+007F is validated against the shapes, and
            conforms: the name shape does not report it.
            """
            pod = Graph()
            pod.add((URIRef("urn:uuid:11111111-1111-8111-8111-111111111106"), CASCADE.sourceUrl,
                     URIRef("https://fhir.example/r4\x7f/Observation/obs-9")))
            conforms, _, _ = validate(pod, shacl_graph=shapes())
            assert conforms

    class TestGivenAServer:
        def test_embeds_the_query_of_its_naming_rule(self):
            """embeds the query of `ServerNamingRule`"""
            [constraint] = shapes().objects(CASCADE.ServerNameShape, SH.sparql)
            body = (VECTORS / "ServerNamingRule.rq").read_text(encoding="utf-8").split(" WHERE {\n", 1)[1].rsplit("\n}", 1)[0]
            assert body in str(shapes().value(constraint, SH.select))

        def test_accepts_each_server_vectors_name_for_its_base_address_and_no_other_name(self):
            """accepts each server vector's name for its base address, and no other vector's name for it

            A server at each vector's base address, named as the vector says, passes the shape; the same servers with the
            names rotated one place along all fail it.
            """
            found = [vector for vector in vectors() if vector.rule == "ServerNamingRule"]
            assert len(found) >= 2
            conforms, _, _ = validate(servers((vector.expected, vector) for vector in found), shacl_graph=shapes())
            assert conforms
            _, report, _ = validate(servers(zip([vector.expected for vector in found[1:] + found[:1]], found)),
                                    shacl_graph=shapes())
            assert {str(node) for node in report.objects(None, SH.focusNode)} == {vector.expected for vector in found}


class TestHl7CodeShapes:
    """Shapes that list the codes of an HL7 code system · cascade:DataAbsentReasonCodeShape, cascade:NullFlavorCodeShape,
    cascade:ObservationInterpretationCodeShape, cascade:ReferenceRangeMeaningCodeShape

    Four shapes list the codes a coding may carry from a code system that HL7 publishes. The list is HL7's own, read from
    the copy under `tests/terminology/hl7-terminology/`.
    """

    class TestGivenOneOfTheThreeCodeSystems:
        @HL7_SYSTEM_FILES
        def test_is_declared_with_the_url_that_hl7_publishes_it_under(self, system, file):
            """is declared with the URL that HL7 publishes it under

            The `url` in HL7's published code system file is compared with the `cascade:codingSystemUri` the ontology
            gives the matching code system.
            """
            published = json.loads((ROOT / "tests" / "terminology" / "hl7-terminology" / file).read_text(encoding="utf-8"))
            assert published["url"] == str(ontology().value(system, CASCADE.codingSystemUri))

        @HL7_CODE_SYSTEMS
        def test_lists_exactly_the_codes_hl7_lets_a_coding_carry(self, shape, system, file):
            """lists exactly the codes HL7 lets a coding carry, percent-encoded, in HL7's order

            The shape's `sh:in` list, prefix included, equals HL7's codes with that prefix, in order: every code at every
            depth but one HL7 marks `notSelectable` or `abstract` (a heading, not a code a coding may carry), each percent-encoded as
            XPath's fn:encode-for-uri does, every character but letters, digits and - _ . ~
            """
            published = json.loads((ROOT / "tests" / "terminology" / "hl7-terminology" / file).read_text(encoding="utf-8"))
            stem = str(ontology().value(system, URIRef("http://rdfs.org/ns/void#uriSpace")))
            listed = [str(code) for code in Collection(shapes(), shapes().value(shape, SH["in"]))]
            assert listed == [stem + code for code in selectable_codes(published["concept"])]


def hl7_hierarchy(file):
    """Each code of an HL7 code system's copy under tests/terminology/hl7-terminology/, at every depth, with its display
    and its parents: the code it is nested under and each its `subsumedBy` property names."""
    found = {}

    def walk(concepts, parent):
        for concept in concepts:
            parents = {p["valueCode"] for p in concept.get("property", []) if p["code"] == "subsumedBy"}
            found[concept["code"]] = (concept["display"], parents | ({parent} if parent else set()))
            walk(concept.get("concept", []), concept["code"])

    walk(json.loads((ROOT / "tests" / "terminology" / "hl7-terminology" / file).read_text(encoding="utf-8"))["concept"],
         None)
    return found


def stated(concepts, name):
    """Each concept's display, notation and parents as the ontology states them, by its notation, `name` naming each."""
    graph = ontology()
    return {str(graph.value(c, SKOS.notation)): (str(graph.value(c, SKOS.prefLabel)),
                                                 {name(graph, parent) for parent in graph.objects(c, SKOS.broader)})
            for c in concepts}


def shape_list(shape, path):
    [values] = [shapes().value(p, SH["in"]) for p in shapes().objects(shape, SH.property)
                if shapes().value(p, SH.path) == path and shapes().value(p, SH["in"]) is not None]
    return [str(value) for value in Collection(shapes(), values)]


CONDITION_STATUSES = [
    (CASCADE.ConditionClinicalStatuses, CASCADE.clinicalStatus, "CodeSystem-condition-clinical.json"),
    (CASCADE.ConditionVerificationStatuses, CASCADE.verificationStatus, "CodeSystem-condition-ver-status.json"),
]


class TestHl7Hierarchies:
    """The meanings of the HL7 codes a shape lists · cascade:ObservationInterpretation, cascade:DataAbsentReason,
    cascade:NullFlavor, cascade:ConditionClinicalStatuses,
    cascade:ConditionVerificationStatuses, cascade:ResultFlagMeanings, cascade:ConditionStatusGroups,
    cascade:NegativeStatements

    A code a shape lists is a concept with HL7's display and HL7's own parents, copied from the code system under
    `tests/terminology/hl7-terminology/`, so a reader groups codes by HL7's hierarchy and names no code itself. A group a
    reader filters or labels by is a concept whose word is its `skos:notation` and whose codes are those it matches and
    the ones under them.
    """

    class TestGivenObservationInterpretation:
        def test_states_each_code_with_hl7s_display_and_hl7s_parents(self):
            """states each code, a heading included, with HL7's display and HL7's parents

            Each code of HL7's v3-ObservationInterpretation, the `notSelectable` headings that the shape leaves out
            included, is a `skos:Concept` in the scheme `cascade:ObservationInterpretation` at its IRI in Cascade's code
            space, its `skos:notation` the code, its `skos:prefLabel` HL7's display and its `skos:broader` the concepts
            of HL7's parents of it, and no other concept is in the scheme.
            """
            stem = str(ontology().value(CASCADE.ObservationInterpretation, URIRef("http://rdfs.org/ns/void#uriSpace")))
            concepts = set(ontology().subjects(SKOS.inScheme, CASCADE.ObservationInterpretation))
            published = hl7_hierarchy("CodeSystem-v3-ObservationInterpretation.json")
            assert sorted(str(c) for c in concepts) == sorted(stem + quote(code, safe="") for code in published)
            assert stated(concepts, lambda graph, parent: str(graph.value(parent, SKOS.notation))) == published

    class TestGivenAReasonForHavingNoValue:
        @pytest.mark.parametrize("scheme, file", [row[1:] for row in HL7_CODE_SYSTEM_ROWS[:2]], ids=HL7_IDS[:2])
        def test_states_each_code_with_hl7s_display_and_hl7s_parents(self, scheme, file):
            """states each code with HL7's display and HL7's parents

            Each code of HL7's data-absent-reason and v3-NullFlavor is a `skos:Concept` of the scheme at its IRI in
            Cascade's code space, its `skos:notation` the code, its `skos:prefLabel` HL7's display and its `skos:broader`
            HL7's parents of it, and no other concept is in the scheme: a reader shows the display where a source gave its
            reason by the code alone.
            """
            stem = str(ontology().value(scheme, URIRef("http://rdfs.org/ns/void#uriSpace")))
            concepts = set(ontology().subjects(SKOS.inScheme, scheme))
            published = hl7_hierarchy(file)
            assert sorted(str(c) for c in concepts) == sorted(stem + quote(code, safe="") for code in published)
            assert stated(concepts, lambda graph, parent: str(graph.value(parent, SKOS.notation))) == published

    class TestGivenACondition:
        @pytest.mark.parametrize("scheme, path, file", CONDITION_STATUSES, ids=["clinical status", "verification status"])
        def test_states_each_status_the_shape_lists_with_hl7s_display_and_hl7s_parents(self, scheme, path, file):
            """states each status the shape lists with HL7's display and HL7's parents

            Each code the condition's shape lists for the status is a `skos:Concept` of the scheme whose `skos:notation`
            is the code, its `skos:prefLabel` HL7's display and its `skos:broader` HL7's parents of it, and no other
            concept is in the scheme.
            """
            listed = shape_list(CASCADE.ProblemOrDiagnosisShape, path)
            published = hl7_hierarchy(file)
            concepts = set(ontology().subjects(SKOS.inScheme, scheme))
            assert stated(concepts, lambda graph, parent: str(graph.value(parent, SKOS.notation))) == {
                code: published[code] for code in listed}

    class TestGivenTheGroups:
        def test_names_each_flag_meaning_by_the_normality_code_it_matches(self):
            """names each flag meaning by the normality code it matches

            Each concept of `cascade:ResultFlagMeanings` matches exactly one code of HL7's normality hierarchy, by
            `skos:exactMatch`, and its word is that code's display in lower case, a space a hyphen: normal, abnormal,
            low, high, critical-abnormal, critical-low, critical-high.
            """
            graph = ontology()
            meanings = {str(graph.value(c, SKOS.notation)): [str(graph.value(m, SKOS.notation))
                                                              for m in graph.objects(c, SKOS.exactMatch)]
                        for c in graph.subjects(SKOS.inScheme, CASCADE.ResultFlagMeanings)}
            published = hl7_hierarchy("CodeSystem-v3-ObservationInterpretation.json")
            assert meanings == {"normal": ["N"], "abnormal": ["A"], "low": ["L"], "high": ["H"],
                                "critical-abnormal": ["AA"], "critical-low": ["LL"], "critical-high": ["HH"]}
            assert {word: published[code][0].lower().replace(" ", "-") for word, [code] in meanings.items()} == {
                word: word for word in meanings}

        def test_means_critical_abnormal_by_AA_alone_and_critical_low_by_LL(self):
            """means critical-abnormal by AA alone and critical-low by LL

            A flag means the word of the nearest code at or above it that a meaning matches: AA means
            critical-abnormal, LL critical-low, H high, and the meaning critical-low is under both low and
            critical-abnormal, as HL7 puts LL under L and AA.
            """
            graph = ontology()
            base = "https://ns.cascadeprotocol.org/codes/observationinterpretation/"
            matched = {str(o): str(graph.value(c, SKOS.notation))
                       for c in graph.subjects(SKOS.inScheme, CASCADE.ResultFlagMeanings)
                       for o in graph.objects(c, SKOS.exactMatch)}

            def meaning(code):
                level = [URIRef(base + code)]
                while level:
                    hit = sorted(matched[str(c)] for c in level if str(c) in matched)
                    if hit:
                        return hit
                    level = [p for c in level for p in graph.objects(c, SKOS.broader)]
            parents = {str(graph.value(c, SKOS.notation)): sorted(str(graph.value(p, SKOS.notation))
                                                                  for p in graph.objects(c, SKOS.broader))
                       for c in graph.subjects(SKOS.inScheme, CASCADE.ResultFlagMeanings)}
            assert ([meaning(code) for code in ("AA", "LL", "HH", "H", "A")],
                    parents["critical-abnormal"], parents["critical-low"], parents["critical-high"]) == (
                [["critical-abnormal"], ["critical-low"], ["critical-high"], ["high"], ["abnormal"]],
                ["abnormal"], ["critical-abnormal", "low"], ["critical-abnormal", "high"])

        def test_groups_a_conditions_statuses_as_current_past_says_no_and_unstated(self):
            """groups a condition's statuses as current, past, says-no and unstated

            `cascade:ConditionStatusGroups` holds four groups: current matches the clinical status active, past
            inactive, each by `skos:exactMatch`, says-no the verification statuses refuted and entered-in-error and the
            statement stated-absent, by `skos:narrowMatch`, and unstated matches no status and is the one group whose `cascade:takesTheRest` is
            true, so it takes an entry that states no status or one whose status no other group takes (unknown).
            """
            graph = ontology()
            groups = {str(graph.value(c, SKOS.notation)): {
                str(predicate).rsplit("#", 1)[1]: sorted(str(graph.value(m, SKOS.notation))
                                                         if isinstance(m, URIRef) else m.toPython()
                                                         for m in graph.objects(c, predicate))
                for predicate in (SKOS.exactMatch, SKOS.narrowMatch, CASCADE.takesTheRest) if (c, predicate, None) in graph}
                for c in graph.subjects(SKOS.inScheme, CASCADE.ConditionStatusGroups)}
            assert groups == {"current": {"exactMatch": ["active"]}, "past": {"exactMatch": ["inactive"]},
                              "says-no": {"narrowMatch": ["entered-in-error", "refuted", "stated-absent"]},
                              "unstated": {"takesTheRest": [True]}}

        def test_holds_each_status_that_can_say_no_to_its_codes_as_a_violation(self):
            """holds each status that can say no to its codes, as a violation

            A status outside the codes of a property that can make a version say "no" would leave the version read as a
            positive one, so every `sh:in` list of a verification status, a workflow status or a note's content status
            that holds a negative value is a violation, never a warning: the list itself and, where it is reached by
            `sh:node`, the property shape that reaches it.
            """
            graph = shapes()
            paths = [CASCADE.verificationStatus, CASCADE.workflowStatus, CASCADE.noteOrDocumentContentStatus]
            says_no = {Literal(v) for v in ("refuted", "entered-in-error", "not-done", "not-taken", "cancelled", "declined")}
            lists = {shape for path in paths for shape in graph.subjects(SH.path, path)
                     if (head := graph.value(shape, SH["in"])) is not None and says_no & set(Collection(graph, head))}
            reached_by = {outer for shape in lists for node in graph.subjects(SH.property, shape)
                          for outer in graph.subjects(SH.node, node)}
            assert lists
            assert {str(graph.value(s, SH.message) or graph.value(s, SH.path)) for s in lists | reached_by
                    if graph.value(s, SH.severity, default=SH.Violation) != SH.Violation} == set()

        def test_lists_each_statement_that_says_no_with_the_kinds_it_is_of(self):
            """lists each statement that says no, with the kinds it is of

            `cascade:NegativeStatements` holds one concept for each statement that makes a version say "no": its
            `cascade:negativeProperty` and, but for none known, which any value states, its `cascade:negativeValue`. A
            verification status refuted or entered-in-error; a workflow status entered-in-error, not-done or
            not-taken; `cascade:doNotPerform` true; `cascade:planned` true; `cascade:statedAbsent` true; and any
            `cascade:noneKnownCode`: each of every kind, naming no `cascade:appliesToClass`. A workflow status cancelled
            is one of the kinds whose status codes define it as not done, declined of a medication dispense and a
            content status entered-in-error of a note, and a family history status
            entered-in-error of a family history. A value is the RDF literal itself, so `"1"^^xsd:boolean` is not
            `true`. Each property it names is one a shape holds a version to.
            """
            graph = ontology()
            listed = {(str(graph.value(c, CASCADE.negativeProperty)).rsplit("#", 1)[1],
                       graph.value(c, CASCADE.negativeValue)):
                      sorted(str(k).rsplit("#", 1)[1] for k in graph.objects(c, CASCADE.appliesToClass))
                      for c in graph.subjects(SKOS.inScheme, CASCADE.NegativeStatements)}
            held = set(shapes().objects(None, SH.path))
            every = [("verificationStatus", Literal("refuted")), ("verificationStatus", Literal("entered-in-error")),
                     ("workflowStatus", Literal("entered-in-error")), ("workflowStatus", Literal("not-done")),
                     ("workflowStatus", Literal("not-taken")), ("doNotPerform", Literal(True)),
                     ("planned", Literal(True)), ("statedAbsent", Literal(True)), ("noneKnownCode", None)]
            assert (listed, {p for p, _ in listed if CASCADE[p] not in held}) == (
                {**{statement: [] for statement in every},
                 ("workflowStatus", Literal("cancelled")): [
                     "DiagnosticReport", "GeneticVariantFinding", "HealthcareEncounter", "LaboratoryTestResult", "MedicationDispense",
                     "Observation", "PrescribedOrReportedMedication", "VariantInterpretation"],
                 ("workflowStatus", Literal("declined")): ["MedicationDispense"],
                 ("noteOrDocumentContentStatus", Literal("entered-in-error")): ["ClinicalNoteOrDocument"],
                 ("familyHistoryStatus", Literal("entered-in-error")): ["FamilyMemberHistory"]}, set())
