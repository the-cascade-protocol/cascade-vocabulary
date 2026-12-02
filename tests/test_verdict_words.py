import pytest
from rdflib import URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, SH

from contract import CASCADE, query
from engines import ENGINES
from ontologies import shapes, terms

PROV = "http://www.w3.org/ns/prov#"


def verdicts():
    """Every value of the verdict property's `sh:in` in the judgment shape."""
    graph = shapes()
    shape = next(graph.subjects(SH.targetClass, CASCADE.Judgment))
    for property_shape in graph.objects(shape, SH.property):
        if graph.value(property_shape, SH.path) == CASCADE.verdict:
            return list(Collection(graph, graph.value(property_shape, SH["in"])))
    raise LookupError("the judgment shape has no verdict property")


def capitalised(text):
    return text[:1].upper() + text[1:]


def label_of_a_judgment_with(engine, verdict, number):
    """The first part of the label labels.rq gives a judgment that gives the verdict, alone in a pod."""
    judgment, act, said, someone = (URIRef(f"urn:x:{name}{number}") for name in ("judgment", "act", "said", "someone"))
    store = ENGINES[engine]()
    store.add({(judgment, RDF.type, CASCADE.Judgment), (judgment, CASCADE.verdict, verdict),
               (judgment, URIRef(PROV + "wasAttributedTo"), someone), (judgment, URIRef(PROV + "wasGeneratedBy"), act),
               (act, URIRef(PROV + "qualifiedAssociation"), said), (said, URIRef(PROV + "agent"), someone),
               (said, URIRef(PROV + "hadRole"), CASCADE.PatientRole)})
    labels = {s: str(o) for s, p, o in store.construct(query("labels.rq")) if p == RDFS.label}
    return labels[judgment].split(" · ")[0]


class TestVerdictsInLabels:
    """A verdict reads as words in a label · queries/labels.rq, ontologies/cascade.shapes.ttl

    A label names a judgment by its verdict, and a retraction by the verdict it took back. A verdict is read as the
    words its ontology label says, the first capitalised, so no label shows a class name.
    """

    class TestGivenEachValueOfTheVerdictsOfAJudgment:
        """given each value of `sh:in` on `cascade:verdict` in the judgment shape"""

        @pytest.mark.parametrize("engine", sorted(ENGINES))
        def test_is_labelled_by_the_capitalised_label_of_the_verdict(self, engine):
            """is labelled by the capitalised `rdfs:label` of the verdict, the words, not its class name

            One judgment gives each verdict, alone in a pod. The label's first part is compared with the ontology's
            label of the verdict, its first letter a capital: "Supports link", not "SupportsLink".
            """
            found = {verdict: label_of_a_judgment_with(engine, verdict, number) for number, verdict in enumerate(verdicts())}
            wanted = {verdict: capitalised(str(terms().value(verdict, RDFS.label))) for verdict in verdicts()}
            assert found == wanted
