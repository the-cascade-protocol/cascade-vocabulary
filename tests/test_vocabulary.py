import re
from functools import cache

import pytest
from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH, SKOS, VOID, XSD

import contract
from contract import LAYOUT, QUERIES, ROOT

ONTOLOGIES = sorted(ROOT.glob("ontologies/**/*.ttl"))
SHAPES = [path for path in ONTOLOGIES if path.name.endswith(".shapes.ttl")]
SPEC = "https://github.com/the-cascade-protocol/spec"
CASCADE = "https://ns.cascadeprotocol.org/"
CASCADE_NS = Namespace(CASCADE + "cascade#")
PROV = Namespace("http://www.w3.org/ns/prov#")
PAV = Namespace("http://purl.org/pav/")
SOLID = Namespace("http://www.w3.org/ns/solid/terms#")
OA = Namespace("http://www.w3.org/ns/oa#")
SEMAPV = Namespace("https://w3id.org/semapv/vocab/")
NOT_COPIED = (CASCADE, str(RDF), str(RDFS), str(OWL), str(XSD), str(SH))
BINDS_A_PREFIX = re.compile(r"(?:@prefix|PREFIX)[ \t]+([A-Za-z][\w-]*):[ \t]*<([^<>\s]*)>", re.IGNORECASE)
AN_IRI = re.compile(r"<[^<>\s]*>")
A_PREFIXED_NAME = re.compile(r"(?<![\w:#-])([A-Za-z][\w-]*):([A-Za-z]\w*(?:-\w+)*)\b")
BOUND_IN_CASCADE = dict(
    Graph(bind_namespaces="none").parse(ROOT / "ontologies/cascade.ttl").namespaces())
PARTIAL_DATE = {XSD.gYear, XSD.gYearMonth, XSD.date, XSD.dateTime}
EVERY_LISTED_SYSTEM = object()
RE_MINTED = {
    "notes": "addedNoteText", "resultValue": "resultValueText",
    "resultUnit": "resultUnitText", "doseQuantity": "vaccineDoseQuantity",
    "interpretedDate": "variantInterpretationDate", "snomedCode": "conditionCode", "icd10Code": "conditionCode",
    "cptCode": "procedureCode", "allergen": "allergenName", "writtenDate": "timeAsWritten",
    "variantInterpreted": "subjectVariant", "resultCode": "resultValueCode",
    "routeOfAdministration": "vaccinationRouteText", "administrationSite": "bodySiteText",
    "noteOrDocumentType": "noteOrDocumentTypeCode",
    "noteOrDocumentTypeInOtherSystem": "noteOrDocumentTypeCodeInOtherSystem",
    "dispenseValidityPeriodStart": "dispenseRequestValidityPeriodStart",
    "dispenseValidityPeriodEnd": "dispenseRequestValidityPeriodEnd", "resultRangeLow": "resultValueRangeLow",
    "resultRangeHigh": "resultValueRangeHigh", "lotNumber": "vaccineLotNumber",
}
PIPELINE_PHASES = [
    "Reading what arrived", "Which judgments count", "Which records are the same", "What no entry holds",
    "Joining records into entries", "Medications and notes",
]
HELD_AS_CODE_IRIS = {
    CASCADE_NS.testCodeInOtherSystem: {CASCADE_NS.testCode: (CASCADE_NS.LOINC, CASCADE_NS.SNOMEDCT)},
    CASCADE_NS.medicationCodeInOtherSystem: {CASCADE_NS.rxNormCode: (CASCADE_NS.RxNorm,),
                                             CASCADE_NS.ndcCode: (CASCADE_NS.NDC,)},
    CASCADE_NS.conditionCodeInOtherSystem: {CASCADE_NS.conditionCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureCodeInOtherSystem: {CASCADE_NS.procedureCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.dosageRouteCodeInOtherSystem: {CASCADE_NS.dosageRouteCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageAsNeededReasonCodeInOtherSystem: {CASCADE_NS.dosageAsNeededReasonCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageTimingCodeInOtherSystem: {CASCADE_NS.dosageTimingCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageDoseRateTypeCodeInOtherSystem: {CASCADE_NS.dosageDoseRateTypeCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageSiteCodeInOtherSystem: {CASCADE_NS.dosageSiteCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageMethodCodeInOtherSystem: {CASCADE_NS.dosageMethodCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.dosageAdditionalInstructionCodeInOtherSystem: {CASCADE_NS.dosageAdditionalInstructionCode: (CASCADE_NS.SNOMEDCT,)},
    CASCADE_NS.reportCodeInOtherSystem: {CASCADE_NS.reportCode: (CASCADE_NS.LOINC, CASCADE_NS.SNOMEDCT)},
    CASCADE_NS.noteOrDocumentTypeCodeInOtherSystem: {CASCADE_NS.noteOrDocumentTypeCode: (CASCADE_NS.LOINC,)},
    CASCADE_NS.reasonCodeInOtherSystem: {CASCADE_NS.reasonCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.observationMethodCodeInOtherSystem: {CASCADE_NS.observationMethodCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.bodySiteCodeInOtherSystem: {CASCADE_NS.bodySiteCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.specimenTypeCodeInOtherSystem: {CASCADE_NS.specimenTypeCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.allergenCodeInOtherSystem: {CASCADE_NS.allergenCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.reactionManifestationCodeInOtherSystem: {CASCADE_NS.reactionManifestationCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.referenceRangeTypeCodeInOtherSystem: {CASCADE_NS.referenceRangeTypeCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.referenceRangeAppliesToCodeInOtherSystem: {CASCADE_NS.referenceRangeAppliesToCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.conditionSeverityCodeInOtherSystem: {CASCADE_NS.conditionSeverityCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.conditionTypeCodeInOtherSystem: {CASCADE_NS.conditionTypeCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.stageSummaryCodeInOtherSystem: {CASCADE_NS.stageSummaryCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.stageTypeCodeInOtherSystem: {CASCADE_NS.stageTypeCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.evidenceCodeInOtherSystem: {CASCADE_NS.evidenceCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.reactionSubstanceCodeInOtherSystem: {CASCADE_NS.reactionSubstanceCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.reactionExposureRouteCodeInOtherSystem: {CASCADE_NS.reactionExposureRouteCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.vaccinationRouteCodeInOtherSystem: {CASCADE_NS.vaccinationRouteCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.subpotentReasonCodeInOtherSystem: {CASCADE_NS.subpotentReasonCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.reportOriginCodeInOtherSystem: {CASCADE_NS.reportOriginCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.targetDiseaseCodeInOtherSystem: {CASCADE_NS.targetDiseaseCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureOutcomeCodeInOtherSystem: {CASCADE_NS.procedureOutcomeCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureComplicationCodeInOtherSystem: {CASCADE_NS.procedureComplicationCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureFollowUpCodeInOtherSystem: {CASCADE_NS.procedureFollowUpCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureMethodCodeInOtherSystem: {CASCADE_NS.procedureMethodCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.procedureUsedCodeInOtherSystem: {CASCADE_NS.procedureUsedCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.focalDeviceActionCodeInOtherSystem: {CASCADE_NS.focalDeviceActionCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.maritalStatusCodeInOtherSystem: {CASCADE_NS.maritalStatusCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.tribalAffiliationCodeInOtherSystem: {CASCADE_NS.tribalAffiliationCode: EVERY_LISTED_SYSTEM},
    CASCADE_NS.organizationTypeCodeInOtherSystem: {CASCADE_NS.organizationTypeCode: EVERY_LISTED_SYSTEM},
}


def copied_terms_named_in(text):
    """The terms a pod file names from a vocabulary the pod copies rather than owns: those in a namespace that is not
    cascade's own, RDF, RDFS, OWL, XSD or SHACL, by a prefix the file binds (or cascade.ttl binds, for a file that
    binds none, as a feature or a guide) or by the namespace written out."""
    bound = {**{prefix: str(ns) for prefix, ns in BOUND_IN_CASCADE.items()},
             **{prefix: ns for prefix, ns in BINDS_A_PREFIX.findall(text)}}
    copied = {prefix: ns for prefix, ns in bound.items() if not ns.startswith(NOT_COPIED)}
    named = {URIRef(copied[prefix] + local) for prefix, local in A_PREFIXED_NAME.findall(AN_IRI.sub(" ", text))
             if prefix in copied}
    if copied:
        written_out = re.compile(
            "(" + "|".join(re.escape(ns) for ns in sorted(set(copied.values()), key=len, reverse=True))
            + r")([A-Za-z]\w*)")
        named |= {URIRef(ns + local) for ns, local in written_out.findall(text)}
    return named


DECLARES_A_PREDICATE = (
    RDF.Property,
    OWL.DatatypeProperty,
    OWL.ObjectProperty,
    OWL.AnnotationProperty,
)


def relative(path):
    return path.relative_to(ROOT).as_posix()


def union(paths):
    graph = Graph()
    for path in paths:
        graph.parse(path)
    return graph


@cache
def vocabulary():
    return union(ONTOLOGIES)


@cache
def shape_graphs():
    return union(SHAPES)


@cache
def declared():
    return {s for kind in DECLARES_A_PREDICATE for s in vocabulary().subjects(RDF.type, kind)}


def members(graph, node):
    if isinstance(node, URIRef):
        return {node}
    return set(Collection(graph, graph.value(node, OWL.unionOf)))


def predicates(graph, path):
    if isinstance(path, URIRef):
        return {path}
    inverse = graph.value(path, SH.inversePath)
    if inverse is not None:
        return predicates(graph, inverse)
    return {p for step in Collection(graph, path) for p in predicates(graph, step)}


def shape_paths():
    """Each predicate a shape constrains, through any step of a path."""
    shapes = shape_graphs()
    return {p for path in shapes.objects(None, SH.path) for p in predicates(shapes, path)}


def held_wrongly():
    """Each predicate a shape holds to IRIs that is declared a datatype property, as (predicate, "IRI"), and each held to
    literals that is declared an object property, as (predicate, "literal")."""
    wrong = set()
    shapes = shape_graphs()
    for shape, predicate in shapes.subject_objects(SH.path):
        if not isinstance(predicate, URIRef):
            continue
        node = shapes.value(shape, SH.node)
        kind = shapes.value(shape, SH.nodeKind) or (node is not None and shapes.value(node, SH.nodeKind))
        if kind == SH.IRI and (predicate, RDF.type, OWL.DatatypeProperty) in vocabulary():
            wrong.add((str(predicate), "IRI"))
        if (kind == SH.Literal or shapes.value(shape, SH.datatype) is not None) and (
                predicate, RDF.type, OWL.ObjectProperty) in vocabulary():
            wrong.add((str(predicate), "literal"))
    return wrong


def listed_by_a_shape(path):
    """The members of the `sh:in` list of the one shape that constrains the path."""
    shapes = shape_graphs()
    (shape,) = shapes.subjects(SH.path, path)
    return set(Collection(shapes, shapes.value(shape, SH["in"])))


def classes_read_on(predicate):
    """The classes a property is stated of: those its domain names, else those a shape targets by subjects of it, else
    those the alternatives of such a shape list: the class of the record a version is of, or, of a node, the range of the
    link that reaches it."""
    named = {c for domain in vocabulary().objects(predicate, RDFS.domain) for c in members(vocabulary(), domain)}
    shapes = shape_graphs()
    targeted = {c for s in shapes.subjects(SH.targetSubjectsOf, predicate) for c in shapes.objects(s, SH.targetClass)}
    return named or targeted or {c for s in shapes.subjects(SH.targetSubjectsOf, predicate) for c in listed_holders(shapes, s)}


def listed_holders(shapes, shape):
    """The classes the `sh:or` of a shape lists as holders, by prov:specializationOf or by the inverse of a link."""
    for holder in (each for either in shapes.objects(shape, SH["or"]) for each in Collection(shapes, either)):
        path = shapes.value(holder, SH.path)
        if path == PROV.specializationOf:
            yield from (shapes.value(each, SH["class"]) for either in shapes.objects(holder, SH["or"])
                        for each in Collection(shapes, either))
        elif path is not None and (link := shapes.value(path, SH.inversePath)) is not None:
            yield from vocabulary().objects(link, RDFS.range)


def partial_date_properties():
    return {
        p
        for p, range_ in vocabulary().subject_objects(RDFS.range)
        if isinstance(range_, BNode) and vocabulary().value(range_, OWL.unionOf) is not None
        and set(Collection(vocabulary(), vocabulary().value(range_, OWL.unionOf))) == PARTIAL_DATE
    }


def reaches_every_domain(graph, subject_class, predicate):
    """Whether a subject of the class may carry the predicate: through rdfs:subClassOf the class reaches a member of
    each of the predicate's domains."""
    reached = set(graph.transitive_objects(subject_class, RDFS.subClassOf))
    domains = list(graph.objects(predicate, RDFS.domain))
    return bool(domains) and all(reached & members(graph, domain) for domain in domains)


def crate():
    return contract.crate_entities()


def references(value):
    if isinstance(value, dict):
        return {value["@id"]} if set(value) == {"@id"} else set().union(*map(references, value.values()))
    if isinstance(value, list):
        return set().union(*map(references, value))
    return set()


class TestTermsTheShapesAndOntologyAgreeOn:
    """Terms the shapes and the ontology files agree on · ontologies/cascade.ttl, ontologies/cascade.shapes.ttl

    An ontology file declares a term: its type, and for a property its domain and its range. A shape then says what a
    pod may write with it. The two are written apart, so each thing a shape says of a term is held to what the term's
    declaration says.
    """

    class TestGivenAnyShapesFile:
        @pytest.mark.parametrize("path", SHAPES, ids=relative)
        def test_is_shacl_that_shacl_accepts(self, path):
            """is SHACL that SHACL's own shapes accept

            Validates the shapes file against SHACL's own shapes (its meta-shapes), as pyshacl runs them; a shapes file that
            uses SHACL in a way SHACL does not mean fails, though it still loads.
            """
            result, _, report = validate(Graph(), shacl_graph=Graph().parse(path), meta_shacl=True)
            assert result, report

    class TestGivenAnyPropertyAShapeConstrains:
        def test_is_declared_as_a_property(self):
            """is declared as a property

            Collects every predicate that a shape's `sh:path` names, through any step of a path; one that no ontology file
            declares as a property of any kind fails.
            """
            assert sorted(shape_paths() - declared()) == []

        def test_is_no_datatype_property_where_a_shape_holds_it_to_iris(self):
            """is no datatype property where a shape holds it to IRIs

            A property a shape holds to IRIs, by `sh:nodeKind sh:IRI`, must not be declared an `owl:DatatypeProperty`; each
            one that is fails.
            """
            assert sorted(wrong for wrong in held_wrongly() if wrong[1] == "IRI") == []

        def test_is_no_object_property_where_a_shape_holds_it_to_literals(self):
            """is no object property where a shape holds it to literals

            A property a shape holds to literals, by a datatype or `sh:nodeKind sh:Literal`, must not be declared an
            `owl:ObjectProperty`; each one that is fails.
            """
            assert sorted(wrong for wrong in held_wrongly() if wrong[1] == "literal") == []

        def test_has_in_its_range_every_datatype_a_shape_accepts(self):
            """has in its range every datatype a shape accepts for it

            For each shape on a property, each datatype it accepts, alone or in an `sh:or`, is compared with the property's
            range where that range is made of datatypes; one the range does not hold fails.
            """
            graph, shapes = vocabulary(), shape_graphs()
            outside = set()
            for shape, predicate in shapes.subject_objects(SH.path):
                ranges = [members(graph, r) for r in graph.objects(predicate, RDFS.range)]
                accepted = set(shapes.objects(shape, SH.datatype)) | {
                    datatype
                    for alternatives in shapes.objects(shape, SH["or"])
                    for alternative in Collection(shapes, alternatives)
                    for datatype in shapes.objects(alternative, SH.datatype)
                }
                datatype_ranges = [r for r in ranges if all(str(m).startswith(str(XSD)) for m in r)]
                outside |= {(predicate, d) for d in accepted for r in datatype_ranges if d not in r}
            assert outside == set()

    class TestGivenAnyTermAShapeTargets:
        def test_is_declared_with_a_type(self):
            """is declared with a type

            Collects each class and property that a shape targets with `sh:targetClass`, `sh:targetSubjectsOf` or
            `sh:targetObjectsOf`; one that no ontology file gives a type fails, as the shape would check nothing.
            """
            shapes = shape_graphs()
            targeted = {
                term
                for predicate in (SH.targetClass, SH.targetSubjectsOf, SH.targetObjectsOf)
                for term in shapes.objects(None, predicate)
            }
            assert targeted
            assert {t for t in targeted if (t, RDF.type, None) not in vocabulary()} == set()

    class TestGivenAnyClassATermNames:
        """given any class of the vocabulary that a term names as its domain, its range or its superclass"""

        def test_is_declared_with_a_type(self):
            """is declared with a type

            Collects each class under `cascade#` that any term of the ontology files names as its domain, its range or its
            superclass, a union member included; one with no type of its own fails.
            """
            graph = vocabulary()
            named = {
                member
                for predicate in (RDFS.domain, RDFS.range, RDFS.subClassOf)
                for node in graph.objects(None, predicate)
                for member in members(graph, node)
            }
            undeclared = {c for c in named if str(c).startswith(CASCADE) and (c, RDF.type, None) not in graph}
            assert undeclared == set()

    class TestGivenAnyNamedIndividual:
        """given any named individual of `cascade#`"""

        def test_is_in_a_scheme_in_a_list_a_shape_accepts_or_in_a_class(self):
            """is in a scheme, in an `sh:in` list, or an instance of a class

            Each `owl:NamedIndividual` or `skos:Concept` under `cascade#` is a concept of a scheme, a member of an
            `sh:in` list of the shapes, or typed as a class of `cascade#`, or as the one instance of its class the
            ontology files declare; one that is none of them is a name with no kind, and fails.
            """
            graph = vocabulary()
            listed = {m for lst in shape_graphs().objects(None, SH["in"]) for m in Collection(shape_graphs(), lst)}
            kindless = []
            for individual in {*graph.subjects(RDF.type, OWL.NamedIndividual), *graph.subjects(RDF.type, SKOS.Concept)}:
                if not str(individual).startswith(CASCADE):
                    continue
                classes = set(graph.objects(individual, RDF.type)) - {OWL.NamedIndividual}
                alone = any(set(graph.subjects(RDF.type, c)) == {individual} for c in classes)
                of_ours = any(str(c).startswith(CASCADE) for c in classes)
                if not (alone or of_ours or individual in listed or (individual, SKOS.inScheme, None) in graph):
                    kindless.append(str(individual))
            assert sorted(kindless) == []

    class TestGivenAnyPartialDateProperty:
        """given any property whose range is the four date types together

        The four are `xsd:gYear`, `xsd:gYearMonth`, `xsd:date` and `xsd:dateTime`, a date written to the year, the month,
        the day or the second.
        """

        def test_is_in_the_list_of_properties_whose_date_a_runtime_pads(self):
            """is in the list of properties whose date a runtime pads

            Each property whose range is the union of the four date types is compared with the `sh:in` list of
            `cascade:paddedDateTimeProperty`; one that the list leaves out fails.
            """
            dated = partial_date_properties()
            assert dated and sorted(dated - listed_by_a_shape(CASCADE_NS.paddedDateTimeProperty)) == []

        def test_is_in_the_list_of_properties_a_value_can_be_absent_for(self):
            """is in the list of properties a value can be absent for

            Each property whose range is the union of the four date types is compared with the `sh:in` list of
            `cascade:absentValueProperty`; one that the list leaves out fails, but the two bounds and the events of a structured
            dosage and when a document's author wrote it, which no adapter writes an absent reason for and nothing reads, and a result's date-time value, whose
            absence is its `cascade:resultValueKind`'s, as any other value's is.
            """
            dated = partial_date_properties() - {CASCADE_NS.dosageBoundsPeriodStart, CASCADE_NS.dosageBoundsPeriodEnd,
                                                 CASCADE_NS.dosageEvent, CASCADE_NS.resultValueDateTime,
                                                 URIRef("http://purl.org/pav/authoredOn")}
            assert dated and sorted(dated - listed_by_a_shape(CASCADE_NS.absentValueProperty)) == []

    class TestGivenAnyPropertyAValueCanBeAbsentFor:
        def test_has_a_class_it_is_read_on(self):
            """has a class it is read on, by its domain or by a shape's target

            Each property in the `sh:in` list of `cascade:absentValueProperty` is given the classes its domain names or,
            with no domain, those a shape targets by the property's subjects; one given none fails.
            """
            unread = sorted(str(p) for p in listed_by_a_shape(CASCADE_NS.absentValueProperty) if not classes_read_on(p))
            assert unread == []

    class TestGivenValueAbsentForReason:
        """given `cascade:valueAbsentForReason`"""

        def test_has_for_its_domain_exactly_the_classes_of_those_properties(self):
            """has for its domain exactly the classes of those properties

            The classes that the properties a value can be absent for are read on are compared with the classes in the
            domain of `cascade:valueAbsentForReason`; a class on one side only fails. `prov:Entity` is left out: the two
            ends of a service period are read on a kept document too, which is given no absent value. PROV-O gives
            prov:generatedAtTime to any prov:Entity; the two that may say it is absent are a judgment and a note.
            """
            graph = vocabulary()
            of_those = {c for p in listed_by_a_shape(CASCADE_NS.absentValueProperty) for c in classes_read_on(p)}
            stated = {c for domain in graph.objects(CASCADE_NS.valueAbsentForReason, RDFS.domain)
                      for c in members(graph, domain)}
            said = {CASCADE_NS.Judgment, URIRef("http://www.w3.org/ns/oa#Annotation")}
            assert len(of_those) > 9 and stated == of_those - {PROV.Entity} | said

    class TestGivenAPropertyForACodeInAnotherSystem:
        @pytest.mark.parametrize("path", [
            pytest.param(CASCADE_NS.testCodeInOtherSystem, id="test"),
            pytest.param(CASCADE_NS.medicationCodeInOtherSystem, id="medication"),
            pytest.param(CASCADE_NS.conditionCodeInOtherSystem, id="condition"),
            pytest.param(CASCADE_NS.procedureCodeInOtherSystem, id="procedure"),
            pytest.param(CASCADE_NS.dosageRouteCodeInOtherSystem, id="dosage route"),
            pytest.param(CASCADE_NS.dosageAsNeededReasonCodeInOtherSystem, id="dosage as needed reason"),
            pytest.param(CASCADE_NS.dosageTimingCodeInOtherSystem, id="dosage timing"),
            pytest.param(CASCADE_NS.dosageDoseRateTypeCodeInOtherSystem, id="dosage dose and rate type"),
            pytest.param(CASCADE_NS.dosageSiteCodeInOtherSystem, id="dosage site"),
            pytest.param(CASCADE_NS.dosageMethodCodeInOtherSystem, id="dosage method"),
            pytest.param(CASCADE_NS.dosageAdditionalInstructionCodeInOtherSystem, id="dosage additional instruction"),
            pytest.param(CASCADE_NS.reportCodeInOtherSystem, id="report"),
            pytest.param(CASCADE_NS.noteOrDocumentTypeCodeInOtherSystem, id="note or document type"),
            pytest.param(CASCADE_NS.reasonCodeInOtherSystem, id="reason"),
            pytest.param(CASCADE_NS.observationMethodCodeInOtherSystem, id="observation method"),
            pytest.param(CASCADE_NS.bodySiteCodeInOtherSystem, id="body site"),
            pytest.param(CASCADE_NS.specimenTypeCodeInOtherSystem, id="specimen type"),
            pytest.param(CASCADE_NS.allergenCodeInOtherSystem, id="allergen"),
            pytest.param(CASCADE_NS.reactionManifestationCodeInOtherSystem, id="reaction manifestation"),
            pytest.param(CASCADE_NS.referenceRangeTypeCodeInOtherSystem, id="reference range type"),
            pytest.param(CASCADE_NS.referenceRangeAppliesToCodeInOtherSystem, id="reference range applies to"),
            pytest.param(CASCADE_NS.conditionSeverityCodeInOtherSystem, id="condition severity"),
            pytest.param(CASCADE_NS.conditionTypeCodeInOtherSystem, id="condition type"),
            pytest.param(CASCADE_NS.stageSummaryCodeInOtherSystem, id="stage summary"),
            pytest.param(CASCADE_NS.stageTypeCodeInOtherSystem, id="stage type"),
            pytest.param(CASCADE_NS.evidenceCodeInOtherSystem, id="evidence"),
            pytest.param(CASCADE_NS.reactionSubstanceCodeInOtherSystem, id="reaction substance"),
            pytest.param(CASCADE_NS.reactionExposureRouteCodeInOtherSystem, id="exposure route"),
            pytest.param(CASCADE_NS.vaccinationRouteCodeInOtherSystem, id="vaccination route"),
            pytest.param(CASCADE_NS.subpotentReasonCodeInOtherSystem, id="subpotent reason"),
            pytest.param(CASCADE_NS.reportOriginCodeInOtherSystem, id="report origin"),
            pytest.param(CASCADE_NS.targetDiseaseCodeInOtherSystem, id="target disease"),
            pytest.param(CASCADE_NS.procedureOutcomeCodeInOtherSystem, id="procedure outcome"),
            pytest.param(CASCADE_NS.procedureComplicationCodeInOtherSystem, id="procedure complication"),
            pytest.param(CASCADE_NS.procedureFollowUpCodeInOtherSystem, id="procedure follow-up"),
            pytest.param(CASCADE_NS.procedureMethodCodeInOtherSystem, id="procedure method"),
            pytest.param(CASCADE_NS.procedureUsedCodeInOtherSystem, id="procedure used item"),
            pytest.param(CASCADE_NS.focalDeviceActionCodeInOtherSystem, id="focal device action"),
            pytest.param(CASCADE_NS.maritalStatusCodeInOtherSystem, id="marital status"),
            pytest.param(CASCADE_NS.tribalAffiliationCodeInOtherSystem, id="tribal affiliation"),
            pytest.param(CASCADE_NS.organizationTypeCodeInOtherSystem, id="organization type"),
        ])
        def test_refuses_exactly_the_system_uris_its_kind_holds(self, path):
            """refuses exactly the system URIs its kind already holds as code IRIs

            The case is a kind of record's property for a code in another system. The datatypes it refuses, the system URIs
            a shape rules out with `sh:not`, are compared with the system URIs of the code systems that kind's own code
            properties hold as code IRIs; a system refused that the kind holds, or held and not refused, fails.
            """
            shapes = shape_graphs()
            refused = {
                datatype
                for shape in shapes.subjects(SH.path, path)
                for negated in shapes.objects(shape, SH["not"])
                if isinstance(negated, BNode) or negated == CASCADE_NS.LiteralTypedByAListedSystemUriShape
                for alternatives in shapes.objects(negated, SH["or"])
                for alternative in Collection(shapes, alternatives)
                for datatype in shapes.objects(alternative, SH.datatype)
            }
            listed = set(vocabulary().subjects(RDF.type, CASCADE_NS.CodeSystem))
            expected = {URIRef(vocabulary().value(system, CASCADE_NS.codingSystemUri))
                        for systems in HELD_AS_CODE_IRIS[path].values()
                        for system in (listed if systems is EVERY_LISTED_SYSTEM else systems)}
            assert refused == expected

    class TestGivenAPropertyForACodeInAnyListedSystem:
        """given a property for a code in any listed system"""

        @pytest.mark.parametrize("property", [
            pytest.param(CASCADE_NS.conditionCode, id="condition"),
            pytest.param(CASCADE_NS.procedureCode, id="procedure"),
            pytest.param(CASCADE_NS.reasonCode, id="reason"),
            pytest.param(CASCADE_NS.observationMethodCode, id="observation method"),
            pytest.param(CASCADE_NS.bodySiteCode, id="body site"),
            pytest.param(CASCADE_NS.specimenTypeCode, id="specimen type"),
            pytest.param(CASCADE_NS.referenceRangeAppliesToCode, id="reference range applies to"),
            pytest.param(CASCADE_NS.conditionSeverityCode, id="condition severity"),
            pytest.param(CASCADE_NS.conditionTypeCode, id="condition type"),
            pytest.param(CASCADE_NS.stageSummaryCode, id="stage summary"),
            pytest.param(CASCADE_NS.stageTypeCode, id="stage type"),
            pytest.param(CASCADE_NS.evidenceCode, id="evidence"),
            pytest.param(CASCADE_NS.reactionSubstanceCode, id="reaction substance"),
            pytest.param(CASCADE_NS.reactionExposureRouteCode, id="exposure route"),
            pytest.param(CASCADE_NS.vaccinationRouteCode, id="vaccination route"),
            pytest.param(CASCADE_NS.subpotentReasonCode, id="subpotent reason"),
            pytest.param(CASCADE_NS.reportOriginCode, id="report origin"),
            pytest.param(CASCADE_NS.targetDiseaseCode, id="target disease"),
            pytest.param(CASCADE_NS.procedureOutcomeCode, id="procedure outcome"),
            pytest.param(CASCADE_NS.procedureComplicationCode, id="procedure complication"),
            pytest.param(CASCADE_NS.procedureFollowUpCode, id="procedure follow-up"),
            pytest.param(CASCADE_NS.procedureMethodCode, id="procedure method"),
            pytest.param(CASCADE_NS.procedureUsedCode, id="procedure used item"),
            pytest.param(CASCADE_NS.focalDeviceActionCode, id="focal device action"),
            pytest.param(CASCADE_NS.maritalStatusCode, id="marital status"),
            pytest.param(CASCADE_NS.tribalAffiliationCode, id="tribal affiliation"),
            pytest.param(CASCADE_NS.organizationTypeCode, id="organization type"),
        ])
        def test_takes_the_code_iri_of_every_system_the_vocabulary_lists_a_stem_for(self, property):
            """takes the code IRI of every system the vocabulary lists a stem for

            The case is a kind's code property, which its shape holds to `cascade:CodeInAListedSystemShape`. The stems
            that shape's pattern allows are compared with the `void:uriSpace` of every `cascade:CodeSystem`; a system
            listed and not allowed, or allowed and not listed, fails, and the property must be declared with its kind
            as its domain. A shape that forbids the property (`sh:maxCount 0`, as `cascade:NoneKnownShape` forbids a
            condition code) holds it to nothing.
            """
            graph, shapes = vocabulary(), shape_graphs()
            held_to = {shapes.value(shape, SH.node) for shape in shapes.subjects(SH.path, property)
                       if shapes.value(shape, SH.maxCount) != Literal(0)}
            assert held_to == {CASCADE_NS.CodeInAListedSystemShape}
            pattern = str(shapes.value(CASCADE_NS.CodeInAListedSystemShape, SH.pattern))
            allowed = set(re.fullmatch(r"\^\((.*)\)\.\+\$", pattern).group(1).replace("\\.", ".").split("|"))
            assert allowed == {str(graph.value(system, VOID.uriSpace))
                               for system in graph.subjects(RDF.type, CASCADE_NS.CodeSystem)}
            assert (property, RDFS.domain, None) in graph

    class TestGivenAReMintedTerm:
        """given a term of the one re-mint"""

        @pytest.mark.parametrize("old, new", [
            pytest.param(old, new, id=old) for old, new in RE_MINTED.items()])
        def test_is_declared_under_its_new_name_and_not_its_old(self, old, new):
            """is declared under its new name and not its old

            The case is a term of the one re-mint. Its new name must be declared in the ontology, and its old name
            must not be, as a term or as an alias.
            """
            graph = vocabulary()
            assert (CASCADE_NS[new], RDF.type, None) in graph and (CASCADE_NS[old], None, None) not in graph

    class TestGivenATermMovedOntoANode:
        """given a term that moved from a version onto a node of it"""

        @pytest.mark.parametrize("term, node", [
            *((term, "ReferenceRange") for term in ("referenceRangeText", "referenceRangeLow", "referenceRangeHigh")),
            *((term, "DispenseRequest") for term in (
                "dispenseRequestQuantity", "numberOfRepeatsAllowed", "expectedSupplyDuration",
                "dispenseRequestValidityPeriodStart", "dispenseRequestValidityPeriodEnd"))])
        def test_is_read_on_the_node_and_no_more_on_the_version(self, term, node):
            """is read on the node and no more on the version

            The case is a term of a lab result's reference range or of a prescription's dispense request, which a version
            once stated itself. It is declared with the node's class as its domain, never the record's.
            """
            domains = set(vocabulary().objects(CASCADE_NS[term], RDFS.domain))
            assert domains == {CASCADE_NS[node]}

    class TestGivenATermAnObservationComponentReuses:
        """given a term an observation's component reuses

        FHIR R4's Observation.component is "separate code value pairs that share the same attributes": each has its own
        code, value, data absent reason, interpretation and reference ranges, and nothing else.
        """

        @pytest.mark.parametrize("term", [
            "testName", "testCode", "testCodeInOtherSystem", "resultValueKind", "resultValueText", "resultUnitText",
            "resultQuantity", "resultRatioNumerator", "resultRatioDenominator", "resultValueRangeLow",
            "resultValueRangeHigh", "resultValueCode", "resultValueBoolean", "resultValueDateTime", "resultValueTimeOfDay",
            "resultValuePeriodStart", "resultValuePeriodEnd", "sampledData", "resultInterpretationCode",
            "resultInterpretationText", "referenceRange", "valueAbsentForReason"])
        def test_is_declared_of_a_lab_result_an_observation_and_a_component(self, term):
            """is declared of a lab result, an observation and a component

            Its domain holds `cascade:LaboratoryTestResult`, `cascade:Observation` and `cascade:ObservationComponent`:
            the value kinds, the interpretation and the ranges a lab result's alone once were are an observation's and a
            component's too, so a vital sign's coded value or its range is a term's and not refused for its class.
            """
            graph = vocabulary()
            domains = {c for domain in graph.objects(CASCADE_NS[term], RDFS.domain) for c in members(graph, domain)}
            assert {CASCADE_NS.LaboratoryTestResult, CASCADE_NS.Observation, CASCADE_NS.ObservationComponent} <= domains

        @pytest.mark.parametrize("term", ["resultClinicallyRelevantTime", "resultClinicallyRelevantEndTime"])
        def test_is_never_a_time_of_a_component_of_its_own(self, term):
            """is never a time of the component's own

            The case is a time of an observation: a component shares its observation's (FHIR: "Component observations
            share the same attributes in the Observation resource as the primary observation"), so the term's domain
            does not hold `cascade:ObservationComponent`.
            """
            graph = vocabulary()
            domains = {c for domain in graph.objects(CASCADE_NS[term], RDFS.domain) for c in members(graph, domain)}
            assert CASCADE_NS.Observation in domains and CASCADE_NS.ObservationComponent not in domains

        def test_links_its_component_node_class_named_by_the_nested_node_rule(self):
            """is reached by `cascade:component`, whose range is a node class named by the nested node rule

            `cascade:component` links a lab result's or an observation's version to a `cascade:ObservationComponent`,
            and the class's comment names `cascade:NestedNodeNamingRule`, the word a runtime reads to tell a node class
            a person states (cascade-vocabulary#846 will replace that).
            """
            graph = vocabulary()
            domains = {c for domain in graph.objects(CASCADE_NS.component, RDFS.domain) for c in members(graph, domain)}
            assert (set(graph.objects(CASCADE_NS.component, RDFS.range)), domains) == (
                {CASCADE_NS.ObservationComponent}, {CASCADE_NS.LaboratoryTestResult, CASCADE_NS.Observation})
            assert "NestedNodeNamingRule" in str(graph.value(CASCADE_NS.ObservationComponent, RDFS.comment))

    class TestGivenANodeClassOfARecordsVersion:
        @pytest.mark.parametrize("link, node, stated_by", [
            pytest.param("sampledData", "SampledData", {"LaboratoryTestResult", "Observation", "ObservationComponent"}, id="sampled data"),
            pytest.param("media", "ReportMedia", {"DiagnosticReport"}, id="a report's media"),
            pytest.param("stage", "ConditionStage", {"ProblemOrDiagnosis"}, id="a condition's stage"),
            pytest.param("evidence", "ConditionEvidence", {"ProblemOrDiagnosis"}, id="a condition's evidence"),
            pytest.param("protocolApplied", "VaccinationProtocol", {"Vaccination"}, id="a vaccination's protocol"),
            pytest.param("vaccinationReaction", "VaccinationReaction", {"Vaccination"}, id="a vaccination's reaction"),
            pytest.param("focalDevice", "FocalDevice", {"MedicalProcedure"}, id="a procedure's focal device"),
            pytest.param("ingredient", "Ingredient", {"PrescribedOrReportedMedication", "MedicationDispense"}, id="a product's ingredient"),
            pytest.param("batch", "Batch", {"PrescribedOrReportedMedication", "MedicationDispense"}, id="a product's batch"),
            pytest.param("requestedSubstitution", "RequestedSubstitution", {"PrescribedOrReportedMedication"}, id="a requested substitution"),
            pytest.param("dispensedSubstitution", "DispensedSubstitution", {"MedicationDispense"}, id="a dispensed substitution"),
            pytest.param("initialFill", "InitialFill", {"DispenseRequest"}, id="a first fill"),
            pytest.param("familyMemberCondition", "FamilyMemberCondition", {"FamilyMemberHistory"}, id="a relative's condition"),
            pytest.param("name", "PersonName", {"PatientProfile", "ContactParty"}, id="a person's name"),
            pytest.param("performer", "HealthcareParticipant", {"MedicalProcedure", "Vaccination", "MedicationDispense", "PrescribedOrReportedMedication"}, id="who performed an act"),
            pytest.param("resultPerformer", "HealthcareParticipant", {"LaboratoryTestResult", "Observation", "GeneticVariantFinding", "VariantInterpretation"}, id="who is responsible for a result"),
            pytest.param("reportIssuer", "HealthcareParticipant", {"DiagnosticReport"}, id="who issued a report"),
            pytest.param("resultsInterpreter", "HealthcareParticipant", {"DiagnosticReport"}, id="who interpreted a report's results"),
            pytest.param("requester", "HealthcareParticipant", {"PrescribedOrReportedMedication", "DispenseRequest"}, id="who made a request"),
            pytest.param("intendedPerformer", "HealthcareParticipant", {"PrescribedOrReportedMedication"}, id="who is meant to perform a treatment"),
            pytest.param("intendedDispenser", "HealthcareParticipant", {"DispenseRequest"}, id="who is meant to dispense"),
            pytest.param("recorder", "HealthcareParticipant", {"ProblemOrDiagnosis", "AllergyOrIntolerance", "MedicalProcedure", "PrescribedOrReportedMedication"}, id="who recorded a record"),
            pytest.param("asserter", "HealthcareParticipant", {"ProblemOrDiagnosis", "MedicalProcedure"}, id="who made a statement"),
            pytest.param("informationSource", "HealthcareParticipant", {"AllergyOrIntolerance", "ProblemOrDiagnosis", "Vaccination", "MedicalProcedure", "PrescribedOrReportedMedication", "MedicationDispense", "LaboratoryTestResult", "Observation", "GeneticVariantFinding", "VariantInterpretation", "DiagnosticReport", "ClinicalNoteOrDocument", "HealthcareEncounter"}, id="who gave the information"),
            pytest.param("author", "HealthcareParticipant", {"ClinicalNoteOrDocument", "LaboratoryTestResult", "Observation", "Vaccination", "PrescribedOrReportedMedication", "MedicationDispense", "DiagnosticReport", "HealthcareEncounter"}, id="who authored an entry"),
            pytest.param("authenticator", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="who attested a document"),
            pytest.param("custodian", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="who keeps a document"),
            pytest.param("legalAuthenticator", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="who is legally responsible for a document"),
            pytest.param("dataEnterer", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="who entered a document"),
            pytest.param("intendedRecipient", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="whom a document is for"),
            pytest.param("documentedServicePerformer", "HealthcareParticipant", {"ClinicalNoteOrDocument"}, id="who performed a documented service"),
            pytest.param("medicationReceiver", "HealthcareParticipant", {"MedicationDispense"}, id="who picked a medication up"),
            pytest.param("substitutionResponsibleParty", "HealthcareParticipant", {"DispensedSubstitution"}, id="who is responsible for a substitution"),
            pytest.param("manufacturer", "HealthcareParticipant", {"Vaccination", "PrescribedOrReportedMedication", "MedicationDispense"}, id="who made a product"),
            pytest.param("generalPractitioner", "HealthcareParticipant", {"PatientProfile"}, id="a patient's care provider"),
            pytest.param("encounterParticipant", "HealthcareParticipant", {"HealthcareEncounter"}, id="who took part in a visit"),
            pytest.param("address", "Address", {"PatientProfile", "Organization", "RelatedPerson", "ContactParty"}, id="an address"),
            pytest.param("contactPoint", "ContactPoint", {"PatientProfile", "Organization", "RelatedPerson", "ContactParty"}, id="a contact point"),
            pytest.param("communication", "Communication", {"PatientProfile"}, id="a patient's language"),
            pytest.param("race", "Race", {"PatientProfile"}, id="a patient's race"),
            pytest.param("ethnicity", "Ethnicity", {"PatientProfile"}, id="a patient's ethnicity"),
            pytest.param("tribalAffiliation", "TribalAffiliation", {"PatientProfile"}, id="a patient's tribal affiliation"),
            pytest.param("contactParty", "ContactParty", {"PatientProfile"}, id="a patient's contact party")])
        def test_is_the_range_of_its_link_and_named_by_the_nested_node_rule(self, link, node, stated_by):
            """is the range of its link, which the kinds that state it have, and is named by the nested node rule

            The class's comment names `cascade:NestedNodeNamingRule`, the word a runtime reads to tell a node class.
            """
            graph = vocabulary()
            domains = {c for domain in graph.objects(CASCADE_NS[link], RDFS.domain) for c in members(graph, domain)}
            assert (set(graph.objects(CASCADE_NS[link], RDFS.range)), domains) == (
                {CASCADE_NS[node]}, {CASCADE_NS[name] for name in stated_by})
            assert "NestedNodeNamingRule" in str(graph.value(CASCADE_NS[node], RDFS.comment))

    class TestGivenAPatientElementUsCoreAsksFor:
        @pytest.mark.parametrize("element, terms", [
            pytest.param(element, terms, id=element) for element, terms in {
                "identifier": ["dct:identifier"],
                "name.family": ["foaf:familyName"], "name.given": ["foaf:givenName", "cascade:otherGivenNames"],
                "name.suffix": ["cascade:nameSuffix"], "name.use": ["cascade:nameUse"],
                "name.period": ["cascade:namePeriodStart", "cascade:namePeriodEnd"],
                "telecom.system": ["cascade:contactPointSystem"], "telecom.value": ["cascade:contactPointValue"],
                "telecom.use": ["cascade:contactPointUse"], "gender": ["cascade:administrativeGender"],
                "birthDate": ["cascade:dateOfBirth"], "deceased": ["cascade:deceased", "cascade:dateOfDeath"],
                "address.line": ["vcard:street-address"], "address.city": ["vcard:locality"],
                "address.state": ["vcard:region"], "address.postalCode": ["vcard:postal-code"],
                "address.use": ["cascade:addressUse"],
                "address.period": ["cascade:addressPeriodStart", "cascade:addressPeriodEnd"],
                "communication.language": ["dct:language"], "race": ["cascade:raceCode", "cascade:raceText"],
                "ethnicity": ["cascade:ethnicityCode", "cascade:ethnicityText"],
                "tribalAffiliation": ["cascade:tribalAffiliationCode", "cascade:tribalAffiliationCodeInOtherSystem",
                                      "cascade:tribalAffiliationText", "cascade:tribalEnrolled"],
                "birthsex": ["cascade:birthSex"], "sex": ["cascade:sex"],
                "genderIdentity": ["cascade:genderIdentity", "cascade:genderIdentityText"]}.items()])
        def test_has_a_term_the_ontology_declares_and_a_shape_holds_to_a_form(self, element, terms):
            """has a term the ontology declares and a shape holds to a form

            The case is an element of US Core 6.1's patient profile, one it marks must support or lists for USCDI. Each of
            its terms is a datatype or an object property of an ontology file, and the path of a property shape.
            """
            graph, shapes = vocabulary(), shape_graphs()
            named = [URIRef(BOUND_IN_CASCADE.get(term.split(":")[0], "unbound:") + term.split(":")[1]) for term in terms]
            assert [term for term in named if not {OWL.DatatypeProperty, OWL.ObjectProperty} & set(graph.objects(term, RDF.type))
                    or (None, SH.path, term) not in shapes] == []

    class TestGivenResultValueKinds:
        """given `cascade:ResultValueKinds`"""

        def test_is_the_list_both_shapes_of_a_value_take(self):
            """is the list both shapes of a value take

            The concepts in the scheme, its top concepts and the `sh:in` list of each shape that holds a version's or a
            component's `cascade:resultValueKind` are the same ten.
            """
            graph, shapes = vocabulary(), shape_graphs()
            concepts = set(graph.subjects(SKOS.inScheme, CASCADE_NS.ResultValueKinds))
            lists = [set(Collection(shapes, taken)) for shape in shapes.subjects(SH["in"], None)
                     if CASCADE_NS.QuantityResultValue in Collection(shapes, taken := shapes.value(shape, SH["in"]))]
            assert (len(concepts), set(graph.objects(CASCADE_NS.ResultValueKinds, SKOS.hasTopConcept)), lists) == (
                10, concepts, [concepts] * 2)

    class TestGivenARemovedTerm:
        """given a term the vocabulary removed, with no alias"""

        @pytest.mark.parametrize("old", ["allergySeverity", "vaccineDoseQuantityText", "dosageInstructionText", "vaccinationBodySiteText",
                                         "organizationAddress"])
        def test_is_declared_no_more(self, old):
            """is declared no more

            The case is a term removed for good: `cascade:allergySeverity`, which held one severity for a whole allergy,
            is two terms now, a reaction's own (`cascade:reactionSeverity`) and the one stated of the allergy
            (`cascade:severityStatedForAllergy`); `cascade:vaccineDoseQuantityText`, a dose as one string, is the quantity
            node `cascade:vaccineDoseQuantity`; `cascade:dosageInstructionText`, the text of a medication's first
            dosage, is the `cascade:dosageText` of each dosage, which the adapter used to summarise at import;
            `cascade:vaccinationBodySiteText` is `cascade:bodySiteText`, as every other kind's site is; `cascade:organizationAddress`, an address as
            one string, is the node `cascade:address`. No statement of the
            ontology says anything of the old name, as an alias or otherwise. A record kind's shape is not closed, so a shape case cannot show its absence.
            """
            assert (CASCADE_NS[old], None, None) not in vocabulary()
            assert (None, None, CASCADE_NS[old]) not in vocabulary()

    class TestGivenAnyTermInCascade:
        def test_says_what_it_is_in_a_comment(self):
            """says what it is in a comment

            Collects each class and property in `cascade#` the ontology files declare (more than two hundred); one with
            no `rdfs:comment` fails.
            """
            graph = vocabulary()
            ours = {s for kind in (OWL.Class, *DECLARES_A_PREDICATE) for s in graph.subjects(RDF.type, kind)
                    if str(s).startswith(str(CASCADE_NS))}
            assert len(ours) > 200
            assert sorted(s for s in ours if (s, RDFS.comment, None) not in graph) == []

        def test_is_labelled_in_lower_case_but_for_proper_nouns_and_acronyms(self):
            """is labelled in lower case but for proper nouns and acronyms

            Splits the `rdfs:label` of each term in `cascade#` into words; a word with a capital that is not one of the
            listed proper nouns and acronyms fails, so a label in Title Case is named.
            """
            graph = vocabulary()
            proper = {"ACMG", "ACMG/AMP", "AI", "Bridge", "C-CDA", "Cascade", "ClinVar", "CPT", "CVX", "DNA", "FHIR",
                      "HGNC", "HGVS", "HL7", "ICD-10-CM", "ICD-9-CM", "ID", "IRI", "LOINC", "MED-RT", "MeSH", "NDC",
                      "RxNorm", "UCUM", "UNII", "URI", "URL"}
            names = ("SNOMED CT", "HL7 v3 NullFlavor", "HL7 v3 ObservationInterpretation")
            def capitalised(label):
                for name in names:
                    label = label.replace(name, "")
                return [w for w in (w.strip("(),") for w in label.split())
                        if w != w.lower() and w not in proper and not re.fullmatch(r"R\d+", w)]
            labelled = {s: str(label) for s, label in graph.subject_objects(RDFS.label)
                        if str(s).startswith(str(CASCADE_NS)) and s != URIRef(CASCADE_NS)}
            assert len(labelled) > 200
            assert sorted(f"{s}: {w}" for s, label in labelled.items() for w in capitalised(label)) == []


class TestCodeClassTerms:
    """The terms of the table of a code's class · ontologies/cascade.ttl

    The kind `cascade:CodeClasses` and its column `cascade:codeClass` say which class a code's publisher puts it in.
    """

    class TestGivenATermOfTheTable:
        @pytest.mark.parametrize("term", ["CodeClasses", "codeClass"])
        def test_has_a_label_a_comment_and_a_reference(self, term):
            """has a label, a comment and a reference

            The term is read for its `rdfs:label`, its `rdfs:comment` and its `rdfs:seeAlso`; each must be there.
            """
            graph = vocabulary()
            assert [p for p in (RDFS.label, RDFS.comment, RDFS.seeAlso) if (CASCADE_NS[term], p, None) not in graph] == []


class TestCopiedTerms:
    """Terms copied from another vocabulary · ontologies/*.ttl

    Where PROV, PAV or another published vocabulary has a term, the vocabulary uses it and copies its declaration, with
    where it was copied from and its licence. A file here may name such a term only once it is so declared. A term in
    `cascade#` is copied from nothing: it is first declared here, and says what it is itself.
    """

    class TestGivenAnyTermInCascade:
        """given any term in `cascade#` that an ontology file declares"""

        def test_cites_nothing_in_the_earlier_cascade_specification(self):
            """cites nothing in the earlier Cascade specification

            In each ontology and shapes file, each triple whose object is an IRI beginning
            https://github.com/the-cascade-protocol/spec, with or without a path, whatever its predicate, fails.
            """
            assert sorted(f"{relative(path)}: {subject} {predicate}" for path in ONTOLOGIES
                          for subject, predicate, cited in Graph().parse(path)
                          if isinstance(cited, URIRef) and str(cited).startswith(SPEC)) == []

    class TestGivenAnyTermOutsideCascade:
        """given any term outside `cascade#` that an ontology file declares"""

        def test_carries_its_source_and_its_licence(self):
            """carries its source and its licence

            Collects each IRI the ontology files state something of, other than those in `cascade#` and the ontologies
            themselves (more than fifty); one with no `dct:source` or no `dct:license` fails.
            """
            graph = vocabulary()
            ontologies = set(graph.subjects(RDF.type, OWL.Ontology))
            copied = {s for s in graph.subjects() if isinstance(s, URIRef)
                      and not str(s).startswith(str(CASCADE_NS)) and s not in ontologies}
            assert len(copied) > 50
            assert sorted(s for s in copied if not all((s, p, None) in graph for p in (DCTERMS.source, DCTERMS.license))) == []

    class TestGivenAnyTermAFileNames:
        """given any term a query, a shape, a feature or a kit names from a namespace the vocabulary copies"""

        def test_is_declared_with_a_type_a_source_and_a_licence(self):
            """is declared with a type, a source and a licence

            Scans every query, shapes file and file under `runtime/` and `conformance/` for terms of a copied namespace,
            named by a prefix the file binds, by any step of a path, or by its IRI written out. The scan must still find
            eight known terms, then each term found must have a type, a source and a licence in the ontology files.
            """
            graph = vocabulary()
            pod_files = sorted(QUERIES.rglob("*.rq")) + SHAPES + sorted(
                path for folder in ("runtime", "conformance") for path in (ROOT / folder).rglob("*") if path.is_file())
            named = set().union(*(copied_terms_named_in(path.read_text(encoding="utf-8")) for path in pod_files))
            assert {PROV.wasInformedBy, PAV.retrievedOn, OA.XPathSelector, SEMAPV.ManualMappingCuration, SOLID.forClass,
                    URIRef("http://www.w3.org/ns/pim/space#storage"), URIRef("http://xmlns.com/foaf/0.1/name"),
                    URIRef("http://www.w3.org/2004/02/skos/core#broadMatch")} <= named
            assert sorted(term for term in named if not all(
                (term, predicate, None) in graph for predicate in (RDF.type, DCTERMS.source, DCTERMS.license))) == []


class TestProv:
    """PROV as a pod's records use it · ontologies/cascade.ttl, runtime/pod-layout.ttl

    A pod says who made a thing, and from what, in PROV's terms, and PROV gives each property a domain. A class a pod
    writes such a property on must reach that domain through its superclasses, or a reasoner reads the pod wrongly.
    """

    class TestGivenAnyClassWhoseRecordsAPlacementHolds:
        def test_is_a_prov_entity_through_its_superclasses(self):
            """is a `prov:Entity` through its superclasses

            Collects the class of each placement of the layout that holds records (more than ten); one from which
            `rdfs:subClassOf` does not lead to `prov:Entity` fails.
            """
            layout = Graph().parse(LAYOUT)
            records = {layout.value(placement, SOLID.forClass)
                       for placement in layout.subjects(CASCADE_NS.holdsRecords, Literal(True))}
            assert len(records) > 10
            assert sorted(c for c in records
                          if PROV.Entity not in set(vocabulary().transitive_objects(c, RDFS.subClassOf))) == []

    class TestGivenAClassTheVocabularyDeclares:
        @pytest.mark.parametrize("name", ["Judgment", "ReferenceSeries", "WriteAuditRecord"])
        def test_is_a_prov_entity_through_its_own_subclass_statements(self, name):
            """is a `prov:Entity` through the vocabulary's own subclass statements

            From the class, `rdfs:subClassOf` statements in the ontology files alone lead to `prov:Entity`; this holds for a
            judgment and for a reference series, which a pod's records of them rely on, and for a write's audit record,
            which is no act (N14), so no read of acts lists it.
            """
            assert PROV.Entity in set(vocabulary().transitive_objects(CASCADE_NS[name], RDFS.subClassOf))

    class TestGivenAClassAPodWritesAPropertyOn:
        @pytest.mark.parametrize("subject_class, predicate", [
            pytest.param(PROV.Association, PROV.hadRole, id="an association's role"),
            pytest.param(PROV.Association, PROV.agent, id="an association's agent"),
            pytest.param(PROV.Association, CASCADE_NS.basis, id="how an association's agent knows what it asserted"),
            pytest.param(CASCADE_NS.FindingForReview, PROV.wasDerivedFrom, id="what a finding for review is derived from"),
        ])
        def test_reaches_every_domain_of_that_property(self, subject_class, predicate):
            """reaches every domain of that property

            From the class, `rdfs:subClassOf` leads to a member of each domain that the ontology files give the property;
            a class that misses one would be read wrongly by a reasoner.
            """
            assert reaches_every_domain(vocabulary(), subject_class, predicate)

    class TestGivenTheRuntimeAgent:
        def test_is_a_software_agent_apart_from_the_matcher(self):
            """is a `prov:SoftwareAgent`, and not the matcher

            `cascade:CascadeRuntime` is declared with the type `prov:SoftwareAgent`, a label and a comment, and is not
            `cascade:CascadeMatcher`: `pav:retrievedBy` is a sub-property of `prov:wasAttributedTo`, so a live pull's
            document that named the matcher would be attributed to the maker of judgments.
            """
            graph = vocabulary()
            assert (CASCADE_NS.CascadeRuntime, RDF.type, PROV.SoftwareAgent) in graph
            assert (CASCADE_NS.CascadeRuntime, RDFS.label, None) in graph
            assert CASCADE_NS.CascadeRuntime != CASCADE_NS.CascadeMatcher
            assert (CASCADE_NS.CascadeMatcher, RDF.type, PROV.SoftwareAgent) in graph

    class TestGivenProvsAttribution:
        """given PROV's attribution"""

        @pytest.mark.parametrize("term", [
            pytest.param(PROV.Attribution, id="prov:Attribution"),
            pytest.param(PROV.qualifiedAttribution, id="prov:qualifiedAttribution"),
        ])
        def test_is_declared_by_no_ontology_file(self, term):
            """is declared by no ontology file

            No statement in the ontology files has the term as its subject, so a pod has no declaration of it to rely on.
            """
            assert (term, None, None) not in vocabulary()

        def test_reaches_no_domain_of_had_role(self):
            """does not reach every domain of `prov:hadRole`, so a role on one would be out of place

            On a copy of the ontology files, `prov:Attribution` is made a subclass of `prov:AgentInfluence`; it still does
            not reach every domain of `prov:hadRole`, so `prov:hadRole` is not written on an attribution.
            """
            graph = Graph() + vocabulary()
            graph.add((PROV.Attribution, RDFS.subClassOf, PROV.AgentInfluence))
            assert not reaches_every_domain(graph, PROV.Attribution, PROV.hadRole)


class TestRootCrate:
    """The root crate · ro-crate-metadata.json

    The root crate has an entry for a file a tool finds by its role, such as a derivation's position, and for a file
    copied from elsewhere, with its source and licence. No other file is listed.
    """

    class TestGivenTheRootCrate:
        def test_names_every_file_by_an_id_a_json_ld_reader_keeps(self):
            """names every file by an id a JSON-LD reader keeps

            The crate is read as JSON-LD, each `@id` as written and none re-encoded. The files the crate describes are
            exactly the files that have an `encodingFormat` in what the reader gives. An `@id` that is not an IRI, such
            as a path with a space, is dropped by the reader and fails.
            """
            graph = contract.crate_graph()
            read = {contract.crate_path(file) for file in graph.subjects(URIRef("https://schema.org/encodingFormat"))}
            described = {path for path, entity in crate().items() if "encodingFormat" in entity}
            assert read == described

        def test_describes_with_is_based_on_or_citation_only_files_that_exist(self):
            """describes with `isBasedOn` or `citation` only files that exist

            Each item of the crate that has `isBasedOn` or `citation` is named by the path of a file; one other than the
            crate's own root whose file is not there fails.
            """
            described = [path for path, entity in crate().items() if "isBasedOn" in entity or "citation" in entity]
            assert described and [path for path in described if path != "./" and not (ROOT / path).is_file()] == []

        def test_puts_every_positioned_step_in_exactly_one_pipeline_section_in_order(self):
            """puts every positioned step in exactly one of the six pipeline sections, in order

            The crate's `HowToSection` entities are read in the order of their `position`; their steps together are
            compared with the files that have a `position`. A step in no section or in two, a section out of its
            name, or a step listed before one of an earlier position fails.
            """
            entities = crate()
            positioned = {path: entity["position"] for path, entity in entities.items() if entity.get("@type") == "File" and "position" in entity}
            sections = sorted((e for e in entities.values() if e.get("@type") == "HowToSection"),
                              key=lambda e: e["position"])
            listed = [step["@id"] for section in sections for step in section["itemListElement"]]
            assert [section["name"] for section in sections] == PIPELINE_PHASES
            assert sorted(listed) == sorted(positioned)
            assert [positioned[path] for path in listed] == sorted(positioned.values())

        def test_reaches_every_item_from_its_metadata_descriptor(self):
            """reaches every item from its metadata descriptor

            Following each `@id` reference from the descriptor `ro-crate-metadata.json`, every item of the crate is
            reached; an item nothing refers to fails.
            """
            entities, reached, todo = crate(), set(), ["ro-crate-metadata.json"]
            while todo:
                found = todo.pop()
                if found in entities and found not in reached:
                    reached.add(found)
                    todo.extend(references(entities[found]))
            assert sorted(set(entities) - reached) == []
