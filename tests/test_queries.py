import re
from functools import lru_cache

import pytest
from pyparsing import ParseException, ParseResults
from rdflib import RDF, Graph, Literal, URIRef, Variable
from rdflib.paths import Path as PropertyPath
from rdflib.plugins.sparql.parserutils import CompValue

import contract
from contract import ROOT
from engines import ENGINES, marked_groups, opened, parse_once, prepared, warm
from ontologies import terms

CASCADE = "https://ns.cascadeprotocol.org/cascade#"
URI_SPACE = URIRef("http://rdfs.org/ns/void#uriSpace")


def every_query():
    return sorted(p.relative_to(contract.QUERIES).as_posix() for p in contract.QUERIES.rglob("*.rq"))


def parse_every_query():
    texts = [contract.query(relative) for relative in every_query()]
    warm(texts + [opened(text, marked_groups(text), [BOUND_RECORD]) for text in texts if marked_groups(text)])


def nodes(tree):
    if isinstance(tree, CompValue):
        yield tree
        for value in tree.values():
            yield from nodes(value)
    elif isinstance(tree, (list, tuple, ParseResults)):
        for value in tree:
            yield from nodes(value)


def joins_a_stem_to_a_literal_without_encoding(text, stems):
    """Whether a CONCAT of the query has a stem for an argument and an argument that is not ENCODE_FOR_URI."""
    for node in nodes(prepared(text).algebra):
        if node.name == "Builtin_CONCAT":
            arguments = list(node["arg"])
            if any(isinstance(a, Literal) and str(a) in stems for a in arguments):
                if any(not isinstance(a, Literal) and getattr(a, "name", None) != "Builtin_ENCODE_FOR_URI"
                       for a in arguments):
                    return True
    return False


def without_filters(tree):
    if isinstance(tree, CompValue):
        if tree.name == "Filter":
            return
        yield tree
        for value in tree.values():
            yield from without_filters(value)
    elif isinstance(tree, (list, tuple, ParseResults)):
        for value in tree:
            yield from without_filters(value)


LIST_PLUMBING = {RDF.nil, RDF.first, RDF.rest}


def constant_objects_in_optionals(tree):
    """The IRIs that are the object of a triple pattern in an OPTIONAL that has a pattern before it in its group."""
    found = []
    for group in nodes(tree):
        if group.name != "GroupGraphPatternSub":
            continue
        parts = list(group.get("part") or [])
        for index, part in enumerate(parts):
            if part.name == "OptionalGraphPattern" and any(p.name != "Filter" for p in parts[:index]):
                for node in without_filters(part["graph"]):
                    if node.name == "TriplesBlock":
                        for triples in node["triples"]:
                            for obj in list(triples)[2::3]:
                                if isinstance(obj, URIRef) and obj not in LIST_PLUMBING:
                                    found.append(f"<{obj}>")
                                elif getattr(obj, "name", None) == "pname":
                                    found.append(f"{obj['prefix']}:{obj['localname']}")
    return sorted(set(found))


def leaves(tree):
    if isinstance(tree, (CompValue, dict)):
        for value in tree.values():
            yield from leaves(value)
    elif isinstance(tree, (list, tuple, ParseResults)):
        for value in tree:
            yield from leaves(value)
    else:
        yield tree


def binds_record_outermost(tree):
    """Whether a triple pattern of the query's outermost group, outside any sub-select, MINUS, OPTIONAL or UNION, holds
    ?record: then a VALUES block opening that group binds it as an initial binding does (M4a)."""
    [query] = [node for node in nodes(tree) if node.name == "SelectQuery"]
    blocks = [part for part in query["where"].get("part") or [] if part.name == "TriplesBlock"]
    return Variable("record") in set(leaves(blocks))


BOUND_RECORD = URIRef("urn:cascade:bound-record")


def keeps_every_row_of_a_record(subselect):
    """Whether a sub-select gives each record's rows whatever other records it is given: it cuts no rows off with
    LIMIT, OFFSET or HAVING, and groups, if it groups or aggregates at all, by ?record."""
    if "limitoffset" in subselect or "having" in subselect:
        return False
    grouped = "groupby" in subselect
    aggregated = any(node.name.startswith("Aggregate_") for node in nodes(subselect.get("projection")))
    return not (grouped or aggregated) or Variable("record") in set(leaves(subselect.get("groupby")))


def marked_groups_bind_record(text):
    """Whether every `# bound: ?record` line marks a group, and each group marked is inside a sub-select that keeps
    every row of a record and holds ?record in a triple pattern of its own, outside any nested pattern, so the VALUES
    block opening it binds ?record there as the one opening the outermost group does (M4a)."""
    marks = len(re.findall(r"^\s*#\s*bound:", text, re.MULTILINE))
    if marks != len(marked_groups(text)):
        return False
    try:
        tree = parse_once(opened(text, marked_groups(text), [BOUND_RECORD]))
    except ParseException:
        return False
    groups = []

    def walk(node, subselect):
        if isinstance(node, CompValue):
            parts = (node.get("part") or []) if node.name == "GroupGraphPatternSub" else []
            if any(part.name == "InlineData" and BOUND_RECORD in set(leaves(part)) for part in parts):
                blocks = [part for part in parts if part.name == "TriplesBlock"]
                groups.append(subselect is not None and keeps_every_row_of_a_record(subselect)
                              and Variable("record") in set(leaves(blocks)))
            for value in node.values():
                walk(value, node if node.name == "SubSelect" else subselect)
        elif isinstance(node, (list, tuple, ParseResults)):
            for value in node:
                walk(value, subselect)

    walk(tree, None)
    return len(groups) == marks and all(groups)


ENTRY_PLACEHOLDER = 'CONCAT("urn:cascade:entry:", SHA256(MIN(STR('


def iris(tree):
    if isinstance(tree, URIRef):
        yield tree
    elif isinstance(tree, PropertyPath):
        yield from iris(vars(tree))
    elif isinstance(tree, dict):
        for value in tree.values():
            yield from iris(value)
    elif isinstance(tree, (list, tuple, set, frozenset, ParseResults)):
        for value in tree:
            yield from iris(value)


@lru_cache(maxsize=None)
def reads(relative):
    return set(iris(prepared(contract.query(relative)).algebra["p"]))


@lru_cache(maxsize=None)
def writes(relative):
    template = prepared(contract.query(relative)).algebra["template"]
    return {o if p == RDF.type else p for s, p, o in template}


@lru_cache(maxsize=None)
def parsed(relative):
    return parse_once(contract.query(relative))


def declared(relative):
    prolog, _ = parsed(relative)
    return [(declaration["prefix"], str(declaration["iri"])) for declaration in prolog]


RECORDS = "derivations/records.rq"


def kinds_of_record():
    """Each row of the table in the derivation that says what a record is."""
    return [row for node in nodes(prepared(contract.query(RECORDS)).algebra) if node.name == "values"
            for row in node["res"] if Variable("kind") in row]


def record_types():
    """Each type the derivation that says what a record is lists, by its word there."""
    return {row[Variable("type")]: str(row[Variable("kind")]) for row in kinds_of_record()}


def kinds_named_out_of_place(relative, text):
    """The record types the query names though it is not about that one kind: only the derivation that lists them, and
    a query whose name holds the kind's word, in the singular or the plural, may name its kind."""
    if relative == RECORDS:
        return set()
    kinds = record_types()

    def singular(name):
        return "-" + "-".join(word.removesuffix("s") for word in re.findall(r"[a-z0-9]+", name.lower())) + "-"

    named = set(iris(prepared(text).algebra)) & set(kinds)
    return {kind for kind in named if singular(kinds[kind]) not in singular(relative.rsplit("/", 1)[-1].removesuffix(".rq"))}


def short(term):
    return None if term is None else str(term).rsplit("#", 1)[-1].removeprefix("urn:x:")


def reasons():
    """The concepts of cascade:LeftOutReasons that the derivations that leave records out name."""
    graph = Graph().parse(ROOT / "ontologies" / "cascade.ttl")
    declared = set(graph.subjects(URIRef("http://www.w3.org/2004/02/skos/core#inScheme"), URIRef(CASCADE + "LeftOutReasons")))
    named = {iri for relative in every_query() if relative.startswith("derivations/excluded-")
             for iri in iris(prepared(contract.query(relative)).algebra)}
    return frozenset(named & declared)


PARSED_TREES = pytest.mark.xdist_group("test_queries/parsed")


class TestQueryForm:
    """The form every query is written in · queries/**/*.rq

    Every query the vocabulary carries is one SPARQL file that a runtime runs as it is written. Each is written in the
    same form, so a runtime's engine, a reader and a tool that edits a query's text all find the same thing in every file.

    @rule naming N13
    @rule matcher M4a
    """

    class TestGivenASubSelectAfterAPattern:
        def test_counts_its_own_rows_whatever_comes_before_it_the_same_on_both_engines(self):
            """counts its own rows whatever comes before it, the same rows on both engines

            Given `:a :p 1. :b :p 2. :a :q 10, 20. :b :q 30.`, a pattern binding `?s` followed by a sub-select that
            counts `?s :q ?v` and does not project `?s` gives a count of 3 on each of the two rows, on Oxigraph and on
            rdflib.
            """
            p, q = URIRef("urn:x:p"), URIRef("urn:x:q")
            a, b = URIRef("urn:x:a"), URIRef("urn:x:b")
            triples = [(a, p, Literal(1)), (b, p, Literal(2)), (a, q, Literal(10)), (a, q, Literal(20)), (b, q, Literal(30))]
            query = "SELECT ?s ?n WHERE { ?s <urn:x:p> ?x { SELECT (COUNT(*) AS ?n) WHERE { ?s <urn:x:q> ?v } } }"
            rows = {}
            for name, engine in ENGINES.items():
                store = engine()
                store.add(triples)
                rows[name] = sorted((str(row["s"]), int(row["n"])) for row in store.select(query))
            assert rows == {name: [("urn:x:a", 3), ("urn:x:b", 3)] for name in ENGINES}

    class TestGivenAnyQuery:
        @PARSED_TREES
        def test_holds_no_constant_iri_object_in_an_optional_that_follows_a_pattern(self):
            """holds no constant IRI as the object of a pattern in an OPTIONAL that follows a pattern

            Oxigraph plans a pattern whose object is a constant IRI first, so an OPTIONAL holding one is run again for
            every row on its left and each row scans every triple of the pod with that object: rows times matches. The
            constant is written as a variable and a FILTER inside the same OPTIONAL checks it (`?r cascade:p ?v
            FILTER (?v = cascade:X)`). A constant inside a FILTER's EXISTS is checked against a bound row, and an
            OPTIONAL that opens its group has no row on its left, so neither is refused.
            """
            offenders = {relative: found for relative in every_query()
                         if (found := constant_objects_in_optionals(parsed(relative)))}
            assert offenders == {}

        def test_names_a_view_entry_only_by_n13s_placeholder(self):
            """names a view entry only by N13's placeholder

            Counts `CONCAT("urn:cascade:entry:"` in each query's text against the count of the full placeholder,
            `CONCAT("urn:cascade:entry:", SHA256(MIN(STR(`; a query that builds an entry IRI any other way fails.
            """
            offenders = []
            for relative in every_query():
                text = contract.query(relative)
                if text.count('CONCAT("urn:cascade:entry:"') != text.count(ENTRY_PLACEHOLDER):
                    offenders.append(relative)
            assert offenders == []

        def test_passes_every_value_it_adds_to_a_stem_through_encode_for_uri(self):
            """passes every value it adds after a code system's stem through `ENCODE_FOR_URI`

            A code's IRI is its code system's stem and the code, percent-encoded as `ENCODE_FOR_URI` does. A query
            that makes a `CONCAT` of a stem and a value not passed through it fails, so no query writes a code that has a
            reserved character under another IRI than every other query does.
            """
            stems = {str(space) for space in terms().objects(None, URI_SPACE)}
            offenders = sorted(relative for relative in every_query()
                               if joins_a_stem_to_a_literal_without_encoding(contract.query(relative), stems))
            assert offenders == []


class TestDerivationOrder:
    """The order a runtime runs the derivations and a lens in · queries/derivations/, queries/lenses/, ro-crate-metadata.json

    A derivation is a query whose answer a runtime adds to a pod's derived state before any view or question reads it. The
    root crate gives each one its position, and a lens runs last among them at one position.
    """

    class TestGivenTheRootCrate:
        """given the root crate

        `ro-crate-metadata.json` lists each derivation and lens with the position at which a runtime runs it. A position is
        a whole number; derivations run in the order of their positions.
        """

        def test_gives_every_derivation_and_lens_a_position(self):
            """gives every derivation and lens a position

            The positions in the root crate name exactly the derivations and lenses the vocabulary carries: none
            missing, none extra.
            """
            positions = contract.positions()
            derivations = list(contract.named("derivations").values())
            lenses = list(contract.named("lenses").values())
            assert sorted(positions) == sorted(derivations + lenses)

        def test_gives_every_lens_the_same_position(self):
            """gives every lens the same position

            The lenses' positions in the root crate are one value, as a lens runs last among the derivations, in place
            of the others.
            """
            positions = contract.positions()
            assert len({positions[lens] for lens in contract.named("lenses").values()}) == 1

        def test_numbers_the_positions_from_1_with_no_gap(self):
            """numbers the positions from 1 with no gap

            The derivations' positions, with one lens's, sorted, equal 1 to their count.
            """
            positions = contract.positions()
            derivations = list(contract.named("derivations").values())
            lenses = list(contract.named("lenses").values())
            steps = sorted(positions[step] for step in derivations + lenses[:1])
            assert steps == list(range(1, len(steps) + 1))

    class TestGivenALens:
        @pytest.mark.parametrize("lens", sorted(contract.named("lenses")))
        def test_reads_in_no_derivation_a_term_a_later_one_writes(self, lens):
            """reads, in no derivation, a term a later one writes

            Takes the derivations a lens runs, in order; one that reads a term (a class or a property) which a later
            derivation writes fails, so the order never needs a second pass.
            """
            steps = contract.derivations(lens)
            found = {(step, later, str(term)) for i, step in enumerate(steps) for later in steps[i + 1:]
                     for term in reads(step) & writes(later)}
            assert found == set()

        @pytest.mark.parametrize("lens", sorted(contract.named("lenses")))
        def test_writes_counts_under_lens_and_nothing_else(self, lens):
            """writes `cascade:countsUnderLens` and nothing else"""
            assert writes(contract.named("lenses")[lens]) == {URIRef(CASCADE + "countsUnderLens")}


class TestKindsOfRecord:
    """Kinds of record in the queries · queries/derivations/records.rq

    `derivations/records.rq` lists each kind of record with its word. Every other query says `cascade:Record`, so a kind
    added later reaches it with no edit.
    """

    class TestGivenTheRecordsDerivation:
        """given `derivations/records.rq`"""

        def test_gives_each_kind_of_record_a_word_no_other_has(self):
            """gives each kind of record a word no other has

            The words in the table of `derivations/records.rq`, one per kind, are compared with the same list as a set:
            a word given to two kinds fails.
            """
            words = [str(row[Variable("kind")]) for row in kinds_of_record()]
            assert sorted(words) == sorted(set(words))

    class TestGivenAnyQuery:
        def test_names_a_record_type_only_when_it_is_about_that_one_kind(self):
            """names a record type only when it is about that one kind

            Every query's algebra is searched for the record types the records derivation lists; a type named outside
            that derivation and a query whose name holds the kind's word fails.
            """
            offenders = {relative: sorted(map(str, kinds)) for relative in every_query()
                         if (kinds := kinds_named_out_of_place(relative, contract.query(relative)))}
            assert offenders == {}

    class TestGivenTheReasonsARecordIsInNoView:
        def test_names_each_reason_in_one_derivation_and_in_no_other_query(self):
            """names each reason in one derivation and in no other query

            For each declared reason, every query that names it, derivation or not, is listed; the test pins the one
            derivation file each reason is named in, such as `derivations/excluded-at-source.rq` for both
            `EnteredInErrorAtSource` and `RefutedAtSource`.
            """
            declared = reasons()
            named = {short(reason): [] for reason in declared}
            for relative in every_query():
                for reason in declared & set(iris(prepared(contract.query(relative)).algebra)):
                    named[short(reason)].append(relative)
            assert named == {
                "EnteredInErrorAtSource": ["derivations/excluded-at-source.rq"],
                "RefutedAtSource": ["derivations/excluded-at-source.rq"],
                "JudgedErroneous": ["derivations/excluded-by-judgment.rq"],
                "ImportJudgedErroneous": ["derivations/excluded-with-their-activity.rq"],
                "PatientProfileNotClaimed": ["derivations/excluded-for-their-patient.rq"],
                "PatientProfileJudgedNotAbout": ["derivations/excluded-for-their-patient.rq"],
                "PatientProfileJudgedBothAboutAndNotAbout": ["derivations/excluded-for-their-patient.rq"],
                "NoPatient": ["derivations/excluded-for-their-patient.rq"],
            }


class TestMatcherComparisons:
    """Matcher comparisons a runtime binds to records · queries/matcher/, runtime/rule-list/

    A comparison is a query the matcher runs with `?record` bound to the records it compares. A runtime whose engine takes
    no initial binding writes a `VALUES ?record` block after the query's first brace and after each group marked
    `# bound: ?record`, so every comparison is written to take that block.

    @rule matcher M4a
    @rule matcher M7
    """

    class TestGivenAnyComparison:
        @PARSED_TREES
        def test_binds_record_in_a_triple_pattern_of_its_outermost_group(self):
            """binds `?record` in a triple pattern of its outermost group

            In each comparison under `matcher/`, `?record` is in a triple pattern directly in the outermost group, not
            inside a sub-select, MINUS, OPTIONAL or UNION, so a VALUES block opening that group binds it.
            """
            offenders = sorted(relative for relative in contract.named("matcher").values()
                               if not binds_record_outermost(parsed(relative)))
            assert offenders == []

        def test_opens_its_outermost_group_with_the_querys_first_brace(self):
            """writes its outermost group, the WHERE group, at the query's first brace, with no brace before it

            Over every comparison under `matcher/`: the text is split at its `WHERE {`, and a comparison with none, or
            with a brace before it, fails.
            """
            offenders = []
            for relative in contract.named("matcher").values():
                head, where, _ = contract.query(relative).partition("\nWHERE {")
                if not where or "{" in head:
                    offenders.append(relative)
            assert sorted(offenders) == []

        def test_marks_only_a_group_inside_a_sub_select_that_keeps_every_row_of_a_record(self):
            """marks only a group inside a sub-select that keeps every row of a record and binds `?record` in a triple
            pattern of its own

            In each comparison, every `# bound: ?record` line marks a group; with a VALUES block opened there, that
            group sits in a sub-select that cuts off no row (no LIMIT, OFFSET or HAVING; grouped, if at all, by
            `?record`) and holds `?record` in a triple pattern of its own.
            """
            offenders = sorted(relative for relative in contract.named("matcher").values()
                               if not marked_groups_bind_record(contract.query(relative)))
            assert offenders == []
