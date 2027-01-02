"""What the entry of a lab result says of a flag its source gave in words, in every order its documents can be imported in:
the words of the value it shows, as the source wrote them, and that another record has words."""

import re
from itertools import permutations

import pytest
from rdflib import URIRef
from rdflib.namespace import SKOS

from contract import CASCADE, query
from ontologies import terms
from test_newest_document import EVERYDAY
from test_results_that_differ import CRITICAL, FLAG, NEW, OLD, UNSHOWN, VALUES, Case, Gives, Result, number, shows, told, words

UNSAID = "flag-words-not-shown"
CRITICALLY = ("Critical high",)


def in_words(of, made, *said, **more):
    """A record with no value, and a flag in words."""
    return Result(of, made, Gives(said=said, **more))


def entry(older, newer, shown=(), flags=(), certain=False, **said):
    """Two documents, the words and the flags the entry of them shows, and each word of its disagreements with the other record."""
    return Case((older, newer), flags, said, certain), tuple(shown)


CASES = {
    "a number, and an older dangerous one with words": entry(
        number("north", OLD, "7.1", said=CRITICALLY), number("south", NEW, "4.1"), **{VALUES: "north", UNSAID: "north"}),
    "a dangerous number with words, and an older one": entry(
        number("north", OLD, "4.1"), number("south", NEW, "7.1", said=CRITICALLY), CRITICALLY, **{VALUES: "north"}),
    "one number, the older with words": entry(
        number("north", OLD, "7.1", said=CRITICALLY), number("south", NEW, "7.10"), CRITICALLY),
    "one number, each with words of its own": entry(
        number("north", OLD, "7.1", said=CRITICALLY), number("south", NEW, "7.1", said=("Call the clinic",)),
        ("Call the clinic", "Critical high")),
    "two numbers with the same words": entry(
        number("north", OLD, "7.1", said=("See note",)), number("south", NEW, "4.1", said=("See note",)), ("See note",),
        **{VALUES: "north"}),
    "a number, and a waiting record with words": entry(
        in_words("north", OLD, *CRITICALLY), number("south", NEW, "4.1"), **{UNSAID: "north"}),
    "two records with no number, each with words": entry(
        in_words("north", OLD, "Low"), in_words("south", NEW, *CRITICALLY), ("Critical high", "Low")),
    "two answers in words, the older with words for its flag": entry(
        Result("north", OLD, Gives(words="Detected", said=("Act now",))), words("south", NEW, "Not seen"), **{UNSAID: "north"}),
    "an older number that was called off, with words": entry(
        number("north", OLD, "7.1", status="cancelled", said=CRITICALLY), number("south", NEW, "4.1"), **{UNSAID: "north"}),
    "a number with words, and a newer record that the test was called off": entry(
        number("north", OLD, "7.1", said=CRITICALLY), Result("south", NEW, status="cancelled"), **{UNSAID: "north"}),
    "a newer number that was called off, with words, which is not shown": entry(
        number("north", OLD, "4.1"), number("south", NEW, "7.1", status="cancelled", said=CRITICALLY), **{UNSAID: "south"}),
    "an older record that the number was not observed, with words": entry(
        Result("north", OLD, Gives("7.1", said=CRITICALLY), absent=True), number("south", NEW, "4.1"), **{"says-no": "north"}),
    "a corrected result of the same identifier, the older with words": entry(
        number("north", OLD, "7.1", said=CRITICALLY), number("south", NEW, "4.1", status="corrected"), certain=True),
    # Words that only repeat the name of a code beside them say no more than it.
    "a code with its own name, beside another number": entry(
        number("north", OLD, "7.1", "HH", said=(" critical  HIGH",)), number("south", NEW, "4.1", "N", said=("Normal",)), flags=("N",),
        **{VALUES: "north", CRITICAL: "north"}),
    "a code with words that say more": entry(
        number("north", OLD, "4.1", "N", said=("Normal",)), number("south", NEW, "7.1", "H", said=("H", "High, call the clinic")),
        ("High, call the clinic",), ("H",), **{VALUES: "north"}),
    "a code for normal with words that are not its name": entry(
        number("north", OLD, "7.1", "N", said=CRITICALLY), number("south", NEW, "7.1"), CRITICALLY, ("N",)),
    "a flag and words of a record whose answer no rule compares": entry(
        Result("north", OLD, Gives(words="Detected", flags=("A",), said=("Act now",))), words("south", NEW, "Not seen"),
        **{UNSHOWN: "north", UNSAID: "north"}),
}


def shown(pod, engine="oxigraph"):
    """The words the one entry shows, and what `shows` gives of it."""
    triples = pod.derived(engine, EVERYDAY).triples()
    return tuple(sorted(str(o) for _, p, o in triples if p == CASCADE.showsFlagWords)), shows(pod, engine)


class TestTheWordsOfAFlag:
    """The words of a flag · queries/derivations/flag-words.rq, queries/derivations/results-beside-the-one-shown.rq

    @rule currency C6i
    """

    class TestGivenTheResultsOfTwoClinicsJoined:
        """given the results of two clinics, joined and imported in any order"""

        @pytest.mark.parametrize("case, words, order", [
            pytest.param(case, words, order, id=f"{name}, order {at}") for name, (case, words) in CASES.items()
            for at, order in enumerate(permutations(case.documents), 1)])
        def test_shows_the_words_of_the_value_it_shows_and_says_that_another_record_has_words(self, case, words, order):
            """shows the words of the value it shows, and says that another record has words

            A laboratory that writes "Critical high" beside a 7.1, with no code, has warned of it. Its words are shown with
            the 7.1. Beside a 4.1 the entry says that another record has words, and never what they mean.
            """
            assert shown(told(case, order)) == (words, case.said)

        @pytest.mark.parametrize("case, words", CASES.values(), ids=CASES)
        def test_says_the_same_on_rdflib(self, case, words):
            """says the same on rdflib too"""
            assert shown(told(case, case.documents), "rdflib") == (words, case.said)

    class TestGivenOneRecord:
        """given one record"""

        @pytest.mark.parametrize("engine", ["oxigraph", "rdflib"])
        def test_shows_its_words_as_written_and_no_flag(self, engine):
            """shows its words as written, and no flag

            Words are never read as a code, so nothing says critical but the laboratory.
            """
            alone = number("north", OLD, "7.1", said=CRITICALLY)
            assert shown(told(Case(()), (alone,)), engine) == (CRITICALLY, ((), {}, ()))

    def test_leaves_out_the_names_hl7_gives_the_codes(self):
        """leaves out the names HL7 gives the codes

        Each code the query names stands with its name and with itself, as HL7 publishes them, in small letters.
        """
        rows = set(re.findall(r"\(<" + re.escape(FLAG) + r'([^>]+)> "([^"]+)"\)', query("derivations/flag-words.rq")))
        assert rows == {(code, name) for code in ("N", "A", "AA", "H", "HH", "L", "LL")
                        for name in (code.lower(), str(terms().value(URIRef(FLAG + code), SKOS.prefLabel)).lower())}
