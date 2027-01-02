"""What a record says of one strength or product of a medicine beside the records of another, in every order of import: a
list that says one is not taken, and a request that one, or the ingredient itself, not be taken."""

from itertools import permutations

import pytest
from rdflib import OWL, RDF, RDFS, Literal, Namespace, URIRef

from contract import CASCADE, PROV, query
from test_entry_disagreements import name_of
from test_medicines_not_settled import JUNE, LATER, NOT_TAKEN, STOPPED, Medicines, order, report
from test_newest_document import EVERYDAY

RXNORM, OBO = Namespace("https://ns.cascadeprotocol.org/codes/rxnorm/"), Namespace("http://purl.obolibrary.org/obo/")
NDC = Namespace("https://ns.cascadeprotocol.org/codes/ndc/")
# RxNav's term types: IN, PIN and MIN, and SCD and SBD, of NLM's RxNorm.
IBUPROFEN, FAMOTIDINE, HYDROCODONE, HYDROCODONE_BITARTRATE = (RXNORM[code] for code in ("5640", "4278", "5489", "142439"))
IBUPROFEN_200, IBUPROFEN_100, MOTRIN_200 = (RXNORM[code] for code in ("310965", "310963", "201126"))
COMBINED, WITH_FAMOTIDINE, HYDROCODONE_COMBINED, WITH_HYDROCODONE = (RXNORM[code] for code in ("1100065", "1100066", "214627", "858770"))
# Atorvastatin, the 20 mg tablet, that of the brand Lipitor, and the brand name (BN).
ATORVASTATIN, ATORVASTATIN_20, LIPITOR_20, LIPITOR = (RXNORM[code] for code in ("83367", "617310", "617318", "153165"))
UNLISTED_ONE, UNLISTED_OTHER, UNLISTED_SHARED = (RXNORM[code] for code in ("9000001", "9000002", "9000003"))
INGREDIENT, PRECISE, COMBINES = OBO.RO_0002248, CASCADE.hasPreciseIngredient, CASCADE.combinesIngredient
TABLE = [(IBUPROFEN, INGREDIENT, IBUPROFEN), (FAMOTIDINE, INGREDIENT, FAMOTIDINE), (HYDROCODONE, INGREDIENT, HYDROCODONE),
         (HYDROCODONE_BITARTRATE, INGREDIENT, HYDROCODONE), (COMBINED, INGREDIENT, COMBINED), (COMBINED, COMBINES, IBUPROFEN),
         (COMBINED, COMBINES, FAMOTIDINE), (IBUPROFEN_200, INGREDIENT, IBUPROFEN), (IBUPROFEN_100, INGREDIENT, IBUPROFEN),
         (MOTRIN_200, INGREDIENT, IBUPROFEN), (WITH_FAMOTIDINE, INGREDIENT, COMBINED), (HYDROCODONE_COMBINED, INGREDIENT, HYDROCODONE_COMBINED),
         (WITH_HYDROCODONE, INGREDIENT, HYDROCODONE_COMBINED), (WITH_HYDROCODONE, PRECISE, HYDROCODONE_BITARTRATE),
         (ATORVASTATIN, INGREDIENT, ATORVASTATIN), (ATORVASTATIN_20, INGREDIENT, ATORVASTATIN), (LIPITOR_20, INGREDIENT, ATORVASTATIN),
         (LIPITOR, INGREDIENT, ATORVASTATIN)]
DNT = "do-not-take"


class Pharmacy(Medicines):
    """A pod whose app holds a product ingredients table, or holds none."""
    def __init__(self, table=TABLE):
        super().__init__()
        series, self.rows = URIRef("urn:x:ingredients"), []
        for version in ("urn:x:ingredients-1", "urn:x:ingredients-2") if table else ():
            self.add((series, RDF.type, CASCADE.ReferenceSeries), (series, RDFS.label, Literal("Product ingredients")),
                     (series, CASCADE.tableKind, CASCADE.ProductIngredients), (URIRef(version), PROV.specializationOf, series))
        if table:
            self.add((URIRef("urn:x:ingredients-2"), PROV.wasRevisionOf, URIRef("urn:x:ingredients-1")))
        for at, (source, relation, target) in enumerate(table or ()):
            row = URIRef(f"urn:x:row-{at}")
            self.rows += [(row, RDF.type, OWL.Axiom), (row, OWL.annotatedSource, source), (row, OWL.annotatedProperty, relation),
                          (row, OWL.annotatedTarget, target)]

    def derived(self, engine, pipeline):
        store = super().derived(engine, [])
        if self.rows:
            store.add(self.rows, "urn:x:ingredients-2", alone=True)
            # An older version, which is not read, maps one code more.
            old = URIRef("urn:x:old-row")
            store.add([(old, OWL.annotatedSource, UNLISTED_ONE), (old, OWL.annotatedProperty, INGREDIENT), (old, OWL.annotatedTarget, IBUPROFEN)],
                      "urn:x:ingredients-1", alone=True)
        for relative in pipeline:
            store.add(store.construct(query(relative)))
        return store

    def records_as(self, name, each, *codes):
        version = self.says(name, each)
        self.triples -= {triple for triple in self.triples if triple[0] == version and triple[1] == CASCADE.rxNormCode}
        self.add(*((version, CASCADE.ndcCode if str(code).startswith(str(NDC)) else CASCADE.rxNormCode, code) for code in codes))

    def marks(self, engine="oxigraph"):
        """Of the record `taken`'s entry, its words, each with the records on the other side; and what the review names."""
        store = self.derived(engine, EVERYDAY)
        entry = next(o for s, p, o in store.triples() if p == CASCADE.inEntry and name_of(s) == "taken")
        words, asked = {}, {}
        for row in store.select(query("reads/disagreements.rq")):
            if row["entry"] == entry:
                words.setdefault(str(row["disagreement"]), set()).add(name_of(row["other"]))
        for row in store.select(query("reads/review.rq")):
            asked.setdefault(str(row["kind"]), set()).add(name_of(row["named"]))
        return words, {kind: names for kind, names in asked.items() if kind in (DNT, NOT_TAKEN, STOPPED)}


NO = order("active", more=(("doNotPerform", True),))
LIST = report("not-taken", LATER)
TAKEN = order("active")


def told(said, taken, other, table=TABLE, turned=False):
    pod = Pharmacy(table)
    each = [("taken", TAKEN, taken), ("other", said, other)]
    for name, one, codes in reversed(each) if turned else each:
        pod.records_as(name, one, *codes)
    return pod


# The codes of the medicine that is taken, those of the other record, and what a list that says it is not taken and a request
# not to take it each put beside the first; the same with no table, where it differs.
PAIRS = {
    "two strengths, each with the ingredient's code too": ((IBUPROFEN, IBUPROFEN_200), (IBUPROFEN, IBUPROFEN_100), (None, DNT), (NOT_TAKEN, DNT)),
    "a generic and a brand, each with the ingredient's code too": ((IBUPROFEN, IBUPROFEN_200), (IBUPROFEN, MOTRIN_200), (None, DNT), (NOT_TAKEN, DNT)),
    "two products, each with the code of a precise form too": ((HYDROCODONE_BITARTRATE, WITH_HYDROCODONE), (HYDROCODONE_BITARTRATE, UNLISTED_ONE), (None, DNT), (NOT_TAKEN, DNT)),
    "one product, with its brand's tablet beside and with the brand's name": ((ATORVASTATIN_20, LIPITOR_20), (ATORVASTATIN_20, LIPITOR), (NOT_TAKEN, DNT), None),
    "one product, with its brand's tablet beside and with the ingredient": ((ATORVASTATIN_20, LIPITOR_20), (ATORVASTATIN_20, ATORVASTATIN), (NOT_TAKEN, DNT), None),
    "two strengths by their product codes": ((IBUPROFEN_200,), (IBUPROFEN_100,), (None, None), None),
    "one product": ((IBUPROFEN_200,), (IBUPROFEN_200,), (NOT_TAKEN, DNT), None),
    "one product, one record with the ingredient's code too": ((IBUPROFEN_200,), (IBUPROFEN, IBUPROFEN_200), (NOT_TAKEN, DNT), None),
    "one NDC, with other codes beside": ((NDC["00093-7146-56"], IBUPROFEN_200), (NDC["00093-7146-56"], MOTRIN_200), (NOT_TAKEN, DNT), None),
    "the other record of the ingredient, which both state": ((IBUPROFEN, IBUPROFEN_200), (IBUPROFEN,), (NOT_TAKEN, DNT), None),
    "the other record of the ingredient, which the first does not state": ((IBUPROFEN_200,), (IBUPROFEN,), (None, DNT), (None, None)),
    "the other record of the ingredient, the first of a brand": ((MOTRIN_200,), (IBUPROFEN,), (None, DNT), (None, None)),
    "the other record of the ingredient, the first of a combination": ((WITH_FAMOTIDINE,), (IBUPROFEN,), (None, DNT), (None, None)),
    "the other record of the ingredient, the first of a combination by its precise form": ((WITH_HYDROCODONE,), (HYDROCODONE,), (None, DNT), (None, None)),
    "the other record of a precise form, the first of a product of it": ((WITH_HYDROCODONE,), (HYDROCODONE_BITARTRATE,), (None, DNT), (None, None)),
    "the other record of a combination, the first of one of its ingredients": ((IBUPROFEN_200,), (WITH_FAMOTIDINE,), (None, None), None),
    "the other record of the combination itself, the first of one of its ingredients": ((IBUPROFEN_200,), (COMBINED,), (None, None), None),
    "the other record of a package, by its NDC, and the ingredient": ((IBUPROFEN_200,), (IBUPROFEN, NDC["00904-5309-60"]), (None, None), None),
    "two codes of a level not known, and one shared": ((UNLISTED_ONE, UNLISTED_SHARED), (UNLISTED_OTHER, UNLISTED_SHARED), (NOT_TAKEN, DNT), None),
    "another ingredient": ((IBUPROFEN_200,), (FAMOTIDINE,), (None, None), None),
    "a code that only an older version of the table maps": ((UNLISTED_ONE,), (IBUPROFEN,), (None, None), None),
}
CASES = [pytest.param(taken, other, table, says, turned, id=f"{name}{'' if table else ', no table'}{', turned' if turned else ''}")
         for name, (taken, other, held, without) in PAIRS.items()
         for table, says in ((TABLE, held), (None, without or held)) for turned in (False, True)]


class TestWhatIsSaidOfAnotherStrengthOrProduct:
    """What a record says of another strength or product · queries/derivations/not-taken-beside-in-use.rq,
    do-not-take-disagreements.rq, medication-codes-by-ingredient.rq

    @rule currency C6h
    """

    class TestGivenAMedicineInUseAndAnotherRecord:
        """given a medicine in use and a record of another document, imported in either order"""

        @pytest.mark.parametrize("taken, other, table, says, turned", CASES)
        def test_says_what_a_list_says_of_the_product_it_names(self, taken, other, table, says, turned):
            """says that a list has it as not taken, and asks, but where all the two share is an ingredient"""
            assert told(LIST, taken, other, table, turned).marks() == (
                ({NOT_TAKEN: {"other"}}, {NOT_TAKEN: {"taken", "other"}}) if says[0] else ({}, {}))

        @pytest.mark.parametrize("taken, other, table, says, turned", CASES[::2])
        def test_says_that_it_was_stopped_of_the_same_products(self, taken, other, table, says, turned):
            """says that a prescription in an entry of its own was stopped, and asks, of the products that a list is of"""
            assert told(order("stopped", LATER), taken, other, table, turned).marks() == (
                ({STOPPED: {"other"}}, {STOPPED: {"taken", "other"}}) if says[0] else ({}, {}))

        @pytest.mark.parametrize("taken, other, table, says, turned", CASES)
        def test_says_a_do_not_take_of_a_shared_code_or_of_the_ingredient(self, taken, other, table, says, turned):
            """says "do not take" where the two share a code or the request is of the ingredient, and asks that it be seen"""
            words = {says[1]: {"other"}} if says[1] else {}
            assert told(NO, taken, other, table, turned).marks() == (words, {DNT: {"taken", "other"}} if says[1] == DNT else {})

        @pytest.mark.parametrize("name", ["two strengths, each with the ingredient's code too",
                                          "the other record of the ingredient, the first of a combination"])
        def test_says_the_same_on_rdflib(self, name):
            """says the same on rdflib too"""
            taken, other, (listed, asked), _ = PAIRS[name]
            assert told(LIST, taken, other).marks("rdflib")[0] == ({listed: {"other"}} if listed else {})
            assert told(NO, taken, other).marks("rdflib")[0] == {asked: {"other"}}

        def test_says_nothing_of_an_ingredient_once_the_request_was_stopped(self):
            """says nothing of a request not to take the ingredient that no longer stands"""
            stopped = order("stopped", more=(("doNotPerform", True),))
            assert told(stopped, (IBUPROFEN_200,), (IBUPROFEN,)).marks() == ({}, {})

    class TestGivenListsOfTwoStrengths:
        """given two strengths that are taken and a list that says one of them is not"""

        @pytest.mark.parametrize("order_of", list(permutations(range(3))), ids=str)
        def test_asks_of_the_one_strength_alone(self, order_of):
            """asks of the one strength alone, naming no record of the other"""
            pod = Pharmacy()
            each = [("taken", TAKEN, (IBUPROFEN, IBUPROFEN_200)), ("weaker", TAKEN, (IBUPROFEN, IBUPROFEN_100)),
                    ("other", LIST, (IBUPROFEN, IBUPROFEN_100))]
            for at in order_of:
                name, one, codes = each[at]
                pod.records_as(name, one, *codes)
            assert pod.marks() == ({}, {NOT_TAKEN: {"weaker", "other"}})

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_takes_no_other_strength_for_a_renewal(self, engine):
            """says that the one strength was stopped, also where a prescription of the other was written since"""
            pod = Pharmacy()
            pod.records_as("taken", TAKEN, IBUPROFEN, IBUPROFEN_200)
            pod.records_as("other", order("stopped", "2026-06-20"), IBUPROFEN, IBUPROFEN_200)
            pod.records_as("weaker", order("active", LATER), IBUPROFEN, IBUPROFEN_100)
            assert pod.marks(engine) == ({STOPPED: {"other"}}, {STOPPED: {"taken", "other"}})
