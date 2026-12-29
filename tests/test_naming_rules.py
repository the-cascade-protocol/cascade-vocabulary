import base64
import json
import re

import pytest
from pyoxigraph import BlankNode, CanonicalizationAlgorithm, Dataset, NamedNode, RdfFormat, Store, Triple, Variable
from pyoxigraph import Literal as OxigraphLiteral
from pyoxigraph import parse, serialize

import naming
from contract import ROOT
from naming_vectors import VECTORS, base_urls, flattened, named_node_problems, refused_base_urls, v8_query, vectors

NO_QUERY = {"VersionNamingRule", "RevisionNamingRule", "FindingNamingRule", "TableVersionNamingRule",
            "DocumentNamingRule", "MatcherJudgmentNamingRule", "SnapshotNamingRule", "NestedNodeNamingRule"}
REFUSED = dict(refused_base_urls())
PADDED = "https://ns.cascadeprotocol.org/cascade#paddedDateTime"
NODE_VECTORS = [v for v in vectors() if v.rule == "NestedNodeNamingRule"]
CONTENT_VECTORS = [v for v in vectors() if v.input is not None and v.rule != "NestedNodeNamingRule"]
NAME_SHAPES = [r"urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-8[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
               r"ni:///sha-256;[A-Za-z0-9_-]{43}", r"[a-z/-]+\.ttl#[0-9a-f]{64}"]


def reference_name(vector):
    if vector.rule == "DocumentNamingRule":
        return naming.document_name(vector.input.read_bytes())
    if vector.rule == "NestedNodeNamingRule":
        return naming.version_name(naming.named_nodes(naming.content(vector.input.read_text(encoding="utf-8"))))
    if vector.input is not None:
        return naming.content_name(naming.content(vector.input.read_text(encoding="utf-8")))
    return naming.named(vector.rule, list(vector.inputs))


def sparql_sha256(text):
    [solution] = Store().query("SELECT ?text (SHA256(?text) AS ?hash) {}", substitutions={
        Variable("text"): OxigraphLiteral(text)})
    return solution["hash"].value


def ni_from_hex(hexed):
    return "ni:///sha-256;" + base64.urlsafe_b64encode(bytes.fromhex(hexed)).decode().rstrip("=")


class TestNamingVectors:
    """Naming vectors every runtime and adapter reproduces · tests/vectors/naming/

    A naming vector is a worked example of one naming rule: its inputs and the name they give. The runtime and the
    adapters each run these vectors, so every name here is worked out more than one way: by the reference
    implementation, and apart from it by the rule's own query or by Oxigraph's canonical form and SHA-256.

    @rule naming N3
    @rule naming N5
    """

    class TestGivenTheFolderOfVectors:
        """given the folder that holds every naming rule's worked examples, read as a whole"""

        def test_holds_a_vector_of_every_naming_rule(self):
            """holds a vector of every naming rule

            The rules the reference implementation names are compared with the rules the vectors are of, so a rule added
            to the reference implementation with no vector fails.
            """
            assert {vector.rule for vector in vectors()} == set(naming.RULES)

        def test_holds_a_query_for_every_rule_but_the_eight_that_sparql_cannot_compute(self):
            """holds a query for every rule but the eight that SPARQL cannot compute

            The rules that have a vector with a query are compared with the rules the reference implementation names
            less the eight that SPARQL cannot compute, and the `.rq` files in the folder are compared with those rules,
            so a query that no vector uses fails too.
            """
            with_query = {vector.rule for vector in vectors() if vector.query is not None}
            assert with_query == set(naming.RULES) - NO_QUERY
            assert {file.stem for file in VECTORS.glob("*.rq")} == with_query

        def test_gives_every_vector_of_a_rule_that_has_a_query_that_query(self):
            """gives every vector of a rule that has a query that query

            A rule that has a query is found from the vectors; each of its vectors must name that query, and a vector of
            such a rule that names none is listed.
            """
            with_query = {vector.rule for vector in vectors() if vector.query is not None}
            assert [vector.name for vector in vectors() if vector.rule in with_query and vector.query is None] == []

    class TestGivenANamingVector:
        @pytest.mark.parametrize("vector", vectors(), ids=str)
        def test_is_the_name_the_reference_implementation_gives_its_inputs(self, vector):
            """is the name the reference implementation gives its inputs

            The reference implementation is given the vector's inputs, or the file or document it names, and the name
            it gives is compared with the name the vector holds.
            """
            assert reference_name(vector) == vector.expected

    class TestGivenAnyNamingVector:
        def test_has_a_name_that_is_a_hash_in_one_of_three_forms_which_shows_none_of_its_inputs(self):
            """has a name that is a hash in one of three forms, which shows none of its inputs

            Each vector's name is compared with the three forms a name may take: a `urn:uuid:` of the version 8 kind, an
            `ni:` name of a SHA-256, or a file name with a SHA-256 after the `#`. A name that is none of them could show
            what it was made from, such as a patient's id or a hospital's address, and fails.
            """
            assert [v.expected for v in vectors()
                    if not any(re.fullmatch(shape, v.expected) for shape in NAME_SHAPES)] == []

    class TestGivenAVectorOfARuleThatHasAQuery:
        @pytest.mark.parametrize("vector", [v for v in vectors() if v.query is not None], ids=str)
        def test_is_the_one_name_its_rules_query_gives_on_oxigraph(self, vector):
            """is the one name its rule's query gives on Oxigraph

            The rule's published query is run on Oxigraph with the vector's inputs, and the one name it gives is compared
            with the name the vector holds.
            """
            substitutions = {Variable(f"input{n}"): OxigraphLiteral(value) for n, value in enumerate(vector.inputs, 1)}
            solutions = Store().query(vector.query.read_text(encoding="utf-8"), substitutions=substitutions)
            assert [solution["name"].value for solution in solutions] == [vector.expected]

    class TestGivenAVectorOfARuleOverLists:
        @pytest.mark.parametrize("vector", [v for v in vectors() if v.query is None and v.input is None], ids=str)
        def test_is_the_name_one_query_gives_over_its_inputs_each_list_flattened(self, vector):
            """is the name one query gives over its inputs, each list flattened to its count and its sorted members

            These rules have no query of their own, as their inputs are lists. Each list is flattened to its count and
            its sorted members, one query computes the name from the flattened inputs on Oxigraph, and the name it gives
            is compared with the name the vector holds.
            """
            inputs = flattened(vector.inputs)
            substitutions = {Variable(f"input{n}"): OxigraphLiteral(value) for n, value in enumerate(inputs, 1)}
            solutions = Store().query(v8_query(vector.rule, len(inputs)), substitutions=substitutions)
            assert [solution["name"].value for solution in solutions] == [vector.expected]

    class TestGivenAContentVector:
        @pytest.mark.parametrize("vector", CONTENT_VECTORS, ids=str)
        def test_is_the_sha_256_name_of_its_canonical_form_as_oxigraph_works_out_both(self, vector):
            """is the SHA-256 name of its canonical form, as Oxigraph works out both

            Oxigraph writes the vector's file in canonical form, RDFC-1.0, and that is compared with the canonical file
            the vector holds; a document is taken as its bytes. The SHA-256 of the text, which Oxigraph works out
            too, is written as an `ni:` name and compared with the name the vector holds.
            """
            if vector.rule == "DocumentNamingRule":
                text = vector.input.read_bytes().decode("utf-8")
            else:
                dataset = Dataset(parse(vector.input.read_bytes(), format=RdfFormat.N_TRIPLES))
                dataset.canonicalize(CanonicalizationAlgorithm.RDFC_1_0)
                text = "".join(sorted(
                    serialize(dataset, format=RdfFormat.N_QUADS).decode("utf-8").splitlines(keepends=True)))
                assert text == vector.canonical.read_text(encoding="utf-8")
            assert ni_from_hex(sparql_sha256(text)) == vector.expected

    class TestGivenANestedNodeVector:
        """given a vector of `cascade:NestedNodeNamingRule`

        Its input is a version whose nodes are blank nodes, as an adapter gives them to the converter; its canonical
        content is the same version with each node named, and its name is the version's, as `VersionNamingRule` makes it.
        """

        @pytest.mark.parametrize("vector", NODE_VECTORS, ids=str)
        def test_is_the_version_the_reference_implementation_names_and_whose_every_node_is_named_as_the_rule_says(
                self, vector):
            """is the version the reference implementation names, and every node of it is named as the rule says

            The reference implementation names the nodes of the input, and the canonical N-Quads it writes are compared
            with the canonical file the vector holds. Apart from it, Oxigraph's SHA-256 of that file is compared with the
            vector's name, and each node's name in the file is worked out again from the file's own lines: its link, its
            parent's name, and the SHA-256 of the lines at and below it, the node written `urn:cascade:this-node`.
            """
            named = vector.canonical.read_text(encoding="utf-8")
            assert naming.canonical_nquads(
                naming.named_nodes(naming.content(vector.input.read_text(encoding="utf-8")))) == named
            assert ni_from_hex(sparql_sha256(named)) == vector.expected
            assert named_node_problems(named, sparql_sha256) == []

        def test_names_a_reordered_pair_of_dosages_as_one_version(self):
            """names a reordered pair of dosages as one version

            Two vectors list the same two different dosages in the other order, under other keys and in other lines. They
            hold one name and one canonical file, and each dosage keeps the name it has in the other.
            """
            by_name = {vector.name: vector for vector in NODE_VECTORS}
            one, other = by_name["node-reordered-pair-in-order"], by_name["node-reordered-pair-reversed"]
            assert one.input.read_text(encoding="utf-8") != other.input.read_text(encoding="utf-8")
            assert one.expected == other.expected and one.canonical == other.canonical
            assert len(re.findall(r"#structuredDosage> <", one.canonical.read_text(encoding="utf-8"))) == 2

        def test_states_no_rdf_type_for_a_node(self):
            """states no rdf:type for a node

            A node's class follows from the range of the link that reaches it, and no writer states it: so no node vector
            states an `rdf:type` of a node, in its input or in its canonical file, and a node's hash holds none.
            """
            typed = [vector.name for vector in NODE_VECTORS
                     for text in (vector.input.read_text(encoding="utf-8"), vector.canonical.read_text(encoding="utf-8"))
                     if "22-rdf-syntax-ns#type>" in text]
            assert NODE_VECTORS and typed == []

        def test_names_two_identical_siblings_as_one_node(self):
            """names two identical siblings as one node

            A vector lists one dosage twice, each with its own key. Its input holds two dosage nodes, and its name, its
            canonical file and its one `cascade:structuredDosage` line are those of the vector with the dosage once.
            """
            by_name = {vector.name: vector for vector in NODE_VECTORS}
            twice, once = by_name["node-identical-siblings"], by_name["node-one-dosage"]
            assert twice.input.read_text(encoding="utf-8").count("#structuredDosage> _:") == 2
            assert twice.expected == once.expected and twice.canonical == once.canonical
            assert once.canonical.read_text(encoding="utf-8").count("#structuredDosage> <") == 1

        def test_names_equal_children_of_two_parents_apart(self):
            """names equal children of two parents apart

            Two dosages that differ each hold a dose quantity of 1 tablet. The two quantities end in one hash, and their
            names differ, as each holds its parent's.
            """
            by_name = {vector.name: vector for vector in NODE_VECTORS}
            text = by_name["node-equal-children-under-two-parents"].canonical.read_text(encoding="utf-8")
            quantities = set(re.findall(r"<(urn:cascade:this-version#structured-dosage-[A-Za-z0-9_-]{16}"
                                        r"-dosage-dose-quantity-[A-Za-z0-9_-]{16})>", text))
            assert len(quantities) == 2 and len({name[-16:] for name in quantities}) == 1

        def test_names_a_padded_time_under_a_dosage_by_its_parent_and_its_property(self):
            """names a padded time under a dosage by its parent's name, `-padded-` and its property, with no hash"""
            by_name = {vector.name: vector for vector in NODE_VECTORS}
            text = by_name["node-padded-time-under-a-dosage"].canonical.read_text(encoding="utf-8")
            [dosage] = set(re.findall(r"<(urn:cascade:this-version#structured-dosage-[A-Za-z0-9_-]{16})> <[^>]*#paddedDateTime>",
                                      text))
            assert f"<{dosage}> <https://ns.cascadeprotocol.org/cascade#paddedDateTime> <{dosage}-padded-dosageBoundsPeriodStart> ." in text

        def test_names_a_node_three_levels_down_by_every_step_above_it(self):
            """names a node three levels down by every step above it

            A dosage, a range under it and a bound under the range are named dosage, dosage and range, dosage, range and
            bound, each with its own hash.
            """
            by_name = {vector.name: vector for vector in NODE_VECTORS}
            text = by_name["node-three-levels-down"].canonical.read_text(encoding="utf-8")
            assert re.search(r"<urn:cascade:this-version#structured-dosage-[A-Za-z0-9_-]{16}-dose-range-[A-Za-z0-9_-]{16}"
                             r"-range-low-bound-[A-Za-z0-9_-]{16}> ", text)

    class TestGivenAnyContentVectorThatIsNotADocument:
        def test_has_the_canonical_n_quads_the_reference_implementation_gives_its_input(self):
            """has the canonical N-Quads the reference implementation gives its input

            The reference implementation reads each vector's file and writes it in canonical form, and that is compared
            with the canonical file the vector holds. A name is a hash of this text, so a difference here is a
            different name for what should be one thing.
            """
            files = [v for v in CONTENT_VECTORS if v.rule != "DocumentNamingRule"]
            assert files and {v.name for v in files if naming.canonical_nquads(
                naming.content(v.input.read_text(encoding="utf-8"))) != v.canonical.read_text(encoding="utf-8")} == set()

    class TestGivenAnInputThatHoldsABar:
        def test_has_another_name_than_the_same_text_split_at_the_bar(self):
            """has another name than the same text split at the bar

            Two vectors of one rule have inputs that read alike once written with a bar between them, one with the bar inside an input and
            the other with the text split at it. The names of the two are compared, and must differ, or the separator is
            not escaped and two things have one name.
            """
            by_name = {vector.name: vector for vector in vectors()}
            one, other = by_name["record-from-document-pipe-in-selector"], by_name["record-from-document-pipe-in-document"]
            assert "|".join(one.inputs) == "|".join(other.inputs)
            assert one.expected != other.expected

    class TestGivenABaseAddressVector:
        @pytest.mark.parametrize("name, given, expected", base_urls(), ids=[case[0] for case in base_urls()])
        def test_is_normalised_as_rfc_3986_section_6_says(self, name, given, expected):
            """is normalised as RFC 3986 section 6 says

            The reference implementation is given the address as written, and the address it gives back is compared with
            the one the vector holds: the form that RFC 3986 section 6 gives, so one server has one name.
            """
            assert naming.normalised_base_url(given) == expected

    class TestGivenAnyBaseAddressVectorWithAnIpLiteral:
        """given any base address vector whose normalised host is an IP literal"""

        def test_is_an_iri_to_oxigraph(self):
            """is an IRI to Oxigraph

            Each normalised address whose host is an IP address in brackets is given to Oxigraph as an IRI, which must
            accept it, and at least one is tried.
            """
            tried, refused = 0, []
            for name, _, expected in base_urls():
                if "[" in expected:
                    tried += 1
                    try:
                        NamedNode(expected)
                    except ValueError:
                        refused.append(name)
            assert tried and refused == []

    class TestGivenARefusedBaseAddressVector:
        @pytest.mark.parametrize("name, given", refused_base_urls(), ids=[case[0] for case in refused_base_urls()])
        def test_names_no_server(self, name, given):
            """names no server

            The address as written is given to the rule that names a server from an address, which must refuse it with a
            `ValueError` and not name a server from what is no address.
            """
            with pytest.raises(ValueError):
                naming.server_name(given)

        @pytest.mark.parametrize("name, given", refused_base_urls(), ids=[case[0] for case in refused_base_urls()])
        def test_is_refused_in_words_that_do_not_repeat_it(self, name, given):
            """is refused in words that do not repeat it

            The refusal's message is compared with the address as written, and with the address as Python shows it; it
            must hold neither, as an address may hold a token that would then be written to an error log.
            """
            with pytest.raises(ValueError) as refusal:
                naming.normalised_base_url(given)
            assert given not in str(refusal.value) and repr(given) not in str(refusal.value)

        @pytest.mark.parametrize("name", ["base-url-space", "base-url-nul", "base-url-del"])
        def test_is_no_iri_to_oxigraph_when_it_holds_a_forbidden_character(self, name):
            """is no IRI to Oxigraph when it holds a forbidden character

            An address with a space, a NUL or a DEL is given to Oxigraph as an IRI, which must refuse it, so the shape
            that finds such an address with SPARQL has an address to find.
            """
            with pytest.raises(ValueError):
                NamedNode(REFUSED[name])

        @pytest.mark.parametrize("name", ["base-url-bracket-unclosed", "base-url-bracket-unopened", "base-url-bracket-not-ip",
                                          "base-url-bracket-empty", "base-url-ipv6-zone"])
        def test_is_no_iri_to_oxigraph_when_its_bracketed_host_is_malformed(self, name):
            """is no IRI to Oxigraph when its bracketed host is malformed

            An address whose bracketed host is not closed, not opened, not an IP address, empty or an IPv6 address with a
            zone is given to Oxigraph as an IRI, which must refuse it.
            """
            with pytest.raises(ValueError):
                NamedNode(REFUSED[name])

        @pytest.mark.parametrize("name", ["base-url-query", "base-url-empty-query", "base-url-fragment",
                                          "base-url-empty-fragment"])
        def test_holds_the_query_or_fragment_mark_that_a_sparql_regex_finds(self, name):
            """holds the `?` or `#` that a SPARQL `REGEX` finds

            An address with a query or a fragment, empty or not, is given to Oxigraph with the regular expression
            `[?#]`, which must find the mark. This is how a shape that refuses such an address finds it in a pod.
            """
            [solution] = Store().query('SELECT ?given (REGEX(?given, "[?#]") AS ?holds) {}',
                                       substitutions={Variable("given"): OxigraphLiteral(REFUSED[name])})
            assert solution["holds"].value == "true"


class TestQueryFingerprintCases:
    """Query fingerprint cases every runtime reproduces · tests/vectors/query-fingerprint/cases.json

    @rule naming N5
    """

    def test_cleans_each_query_to_the_text_the_case_expects(self):
        """cleans each query to the text the case expects"""
        cases = json.loads((ROOT / "tests" / "vectors" / "query-fingerprint" / "cases.json").read_text(encoding="utf-8"))
        assert cases and [case["name"] for case in cases if naming.cleaned_query(case["query"]) != case["cleaned"]] == []
        assert [case["name"] for case in cases if "fingerprint" in case
                and naming.query_fingerprint(case["query"].encode("utf-8")) != case["fingerprint"]] == []


class TestReferenceImplementation:
    """Reference implementation of the naming rules · tests/naming.py

    `tests/naming.py` has one function for each naming rule, and is what a runtime author ports. These are the things it
    does that no vector's name shows.
    """

    class TestNormalisedBaseUrl:
        """`normalised_base_url()`"""

        @pytest.mark.parametrize("given", ["https://s3cr3t@fhir.example.org/r4", "https://fhir.example.org/r4?tok=s3cr3t",
                                           "https://fhir.example.org:s3cr3t/r4", "https://s3cr3t%zz.example.org/r4",
                                           "https://[s3cr3t]/r4", "https://fhir.example.org/r4#s3cr3t"],
                                 ids=["in the user part", "in the query", "in the port", "in a malformed host",
                                      "in a bracketed host", "in the fragment"])
        def test_refuses_without_repeating_a_credential(self, given):
            """refuses without repeating a credential

            Given an address with a secret in its user part, its query, its port, a malformed host, a bracketed host or
            its fragment, the function refuses it with a `ValueError` whose message does not hold the secret.
            """
            with pytest.raises(ValueError) as refusal:
                naming.normalised_base_url(given)
            assert "s3cr3t" not in str(refusal.value)

    class TestCodeIri:
        """`code_iri()`"""

        def test_puts_a_code_after_its_stem_as_encode_for_uri_writes_it(self):
            """puts a code after its stem as Oxigraph's `ENCODE_FOR_URI` writes it

            Five codes, with reserved characters, parentheses, a leading zero and non-ASCII text, are each given to the
            function with a stem, and the IRI it gives is compared with the stem and what Oxigraph's `ENCODE_FOR_URI`
            gives the same code.
            """
            codes = ["NM_000249.4:c.2042C>T", "NM_000249.4:c.(116+1_117-1)_(380+1_381-1)del", "E11.65", "08",
                     "Ñ \U0001F95C~"]
            [solution] = Store().query("SELECT " + " ".join(f'(ENCODE_FOR_URI("{c}") AS ?c{n})' for n, c in enumerate(codes))
                                       + " {}")
            assert [naming.code_iri("s/", c) for c in codes] == ["s/" + solution[f"c{n}"].value for n in range(len(codes))]

    class TestVersionName:
        """`version_name()`"""

        def test_refuses_content_that_holds_a_blank_node(self):
            """refuses content that holds a blank node

            Given statements with a blank node as their subject, the function raises a `ValueError` that says so, as a
            blank node's name changes between readings and would change the name.
            """
            with pytest.raises(ValueError, match="blank node"):
                naming.version_name({Triple(BlankNode(), NamedNode("urn:x:p"), NamedNode("urn:x:o"))})

    class TestNamedNodes:
        """`named_nodes()`"""

        def test_names_a_padded_time_and_an_absent_value_of_a_version_as_the_vector_of_both_does(self):
            """names a padded time and an absent value of a version as the vector of both does

            The vector `version-padded-and-absent` has its two nodes named `#padded-` and `#absent-`. The same input with
            both written as blank nodes is given to the function, and the canonical N-Quads it gives are those of the
            vector.
            """
            text = (VECTORS / "content" / "version-padded-and-absent.nt").read_text(encoding="utf-8")
            blank = text.replace("<urn:cascade:this-version#padded-abatementDate>", "_:padded").replace(
                "<urn:cascade:this-version#absent-onsetDate>", "_:absent")
            assert "_:padded" in blank and "_:absent" in blank
            assert naming.canonical_nquads(naming.named_nodes(naming.content(blank))) == (
                VECTORS / "content" / "version-padded-and-absent.nq").read_text(encoding="utf-8")

        def test_names_an_absent_value_under_a_node_by_its_parent_and_its_property(self):
            """names an absent value under a node by its parent's name, `-absent-` and its property"""
            cascade = "https://ns.cascadeprotocol.org/cascade#"
            text = (f"<urn:cascade:this-version> <{cascade}structuredDosage> _:d .\n"
                    f"_:d <{cascade}valueAbsentForReason> _:a .\n_:a <{cascade}absentValueProperty> <{cascade}dosageBoundsPeriodEnd> .\n")
            named = {t.object.value for t in naming.named_nodes(naming.content(text))
                     if t.predicate.value == cascade + "valueAbsentForReason"}
            [absent] = named
            assert re.fullmatch(r"urn:cascade:this-version#structured-dosage-[A-Za-z0-9_-]{16}-absent-dosageBoundsPeriodEnd", absent)

        @pytest.mark.parametrize("text", [
            "<urn:cascade:this-version> <urn:x:p> _:a .\n<urn:cascade:this-version> <urn:x:q> _:a .\n",
            "<urn:cascade:this-version> <urn:x:p> _:a .\n_:orphan <urn:x:q> \"1\" .\n",
            "<urn:cascade:this-version> <urn:x:p> \"1\" .\n_:a <urn:x:p> _:b .\n_:b <urn:x:p> _:a .\n",
            "<urn:x:other> <urn:x:p> _:a .\n",
            f"<urn:cascade:this-version> <{PADDED}> _:a .\n",
            f"<urn:cascade:this-version> <{PADDED}> _:a .\n<urn:cascade:this-version> <{PADDED}> _:b .\n"
            f"_:a <{PADDED}Property> <urn:x:t> .\n_:a <urn:x:w> \"1\" .\n"
            f"_:b <{PADDED}Property> <urn:x:t> .\n_:b <urn:x:w> \"2\" .\n",
        ], ids=["two parents", "a node no version links", "a ring of nodes", "a node linked from another named thing",
                "a padded time of no property", "two padded times of one property that differ"])
        def test_refuses(self, text):
            """refuses a version whose nodes cannot be named

            A node with two parents, one no version links, a ring of nodes, one linked from a named thing other than the
            version, a padded time that names no property, and two padded times of one property that differ, each raise
            a `ValueError`: naming any of them would give two things one name or one thing two.
            """
            with pytest.raises(ValueError):
                naming.named_nodes(naming.content(text))

        def test_writes_the_link_of_a_node_in_kebab_case(self):
            """writes the link of a node in kebab case

            A hyphen goes before each upper-case letter but a first one, and every letter is lower case.
            """
            assert [naming.kebab(local) for local in ("attachment", "structuredDosage", "dosageDoseQuantity", "Quantity")] == [
                "attachment", "structured-dosage", "dosage-dose-quantity", "quantity"]

        def test_lowers_only_the_letters_a_to_z(self):
            """lowers only the letters A to Z

            N3 says every letter A to Z in lower case, and a hyphen before each one but a first. A letter outside A to Z
            (É, İ, Σ) is no step of the rule: it stays as it is, and puts no hyphen before it.
            """
            assert [naming.kebab(local) for local in ("fooÉBar", "fooİBar", "fooΣBar", "ÉFoo")] == [
                "fooÉ-bar", "fooİ-bar", "fooΣ-bar", "É-foo"]

    class TestContent:
        """`content()`"""

        def test_keeps_each_turtle_number_as_written(self):
            """keeps each Turtle number as written

            Given Turtle with the numbers `007`, `+5`, `.5` and `-0`, the canonical form of what the function reads holds
            each number as it was written, with its datatype, so that `007` and `7` are not named alike.
            """
            triples = naming.content("<urn:x:s> <urn:x:p> 007, +5, .5, -0 .", "turtle")
            integer, decimal = "http://www.w3.org/2001/XMLSchema#integer", "http://www.w3.org/2001/XMLSchema#decimal"
            assert naming.canonical_nquads(triples) == "".join(sorted(
                f'<urn:x:s> <urn:x:p> "{form}"^^<{kind}> .\n'
                for form, kind in [("007", integer), ("+5", integer), (".5", decimal), ("-0", integer)]))
