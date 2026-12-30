import base64
import json
import re
from functools import cache

import pytest
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from contract import CASCADE, ROOT, feature_documents

ONTOLOGY = ROOT / "ontologies" / "cascade.ttl"
RECORDS = ROOT / "queries" / "derivations" / "records.rq"
VECTORS = ROOT / "tests" / "vectors" / "references" / "vectors.json"
OA = Namespace("http://www.w3.org/ns/oa#")

KIND_WORD = re.compile(r"[a-z]+(-[a-z]+)*")
UUID_NAME = re.compile(r"urn:uuid:([0-9a-fA-F]{8})-([0-9a-fA-F]{4})-([0-9a-fA-F]{4})-([0-9a-fA-F]{4})-([0-9a-fA-F]{12})")
HASH_NAME = re.compile(r"ni:///sha-256;([A-Za-z0-9_-]{43})")
ENTRY_NAME = re.compile(r"urn:cascade:entry:([0-9a-f]{64})")

CITED_BY_NO_CLASS = {"doc"}
ONE_WORD_FOR_TWO_CLASSES = {"person"}


@cache
def vectors():
    return json.loads(VECTORS.read_text(encoding="utf-8"))


@cache
def ontology():
    return Graph().parse(ONTOLOGY)


def id_of(name):
    """R3: the first 12 lower-case hex characters of what the name holds, or None for a name in no form it lists."""
    if match := UUID_NAME.fullmatch(name):
        return "".join(match.groups()).lower()[:12]
    if match := HASH_NAME.fullmatch(name):
        digest = match.group(1)
        return base64.urlsafe_b64decode(digest + "=").hex()[:12]
    if match := ENTRY_NAME.fullmatch(name):
        return match.group(1)[:12]
    return None


def parsed(text):
    """R1: the kind, the marker and the id of a reference, or None where the text is none."""
    kinds = vectors()["kinds"]
    match = re.fullmatch(r"(?P<kind>[a-z]+(?:-[a-z]+)*)(?:@(?P<marker>[rve]))?:(?P<id>[0-9a-f]{12})", text)
    if match is None:
        return None
    kind, marker = match["kind"], match["marker"]
    if kind in kinds["marked"] and marker is not None or kind in kinds["unmarked"] and marker is None:
        return kind, marker, match["id"]
    return None


def kind_words():
    """Each class with a `cascade:refKind`, with the words it gives."""
    graph = ontology()
    return {cls: sorted(str(word) for word in graph.objects(cls, CASCADE.refKind))
            for cls in set(graph.subjects(CASCADE.refKind, None))}


def classes_of_the_records_query():
    return {CASCADE[local] for local in re.findall(r'\(cascade:(\w+)\s+"[^"]*"\s+(?:true|false)\)',
                                                    RECORDS.read_text(encoding="utf-8"))}


@cache
def the_feature():
    for path, document, pickles in feature_documents():
        if path.name == "short-references.feature":
            return document, pickles
    raise LookupError("runtime/short-references.feature is not there")


def referred_to_rows():
    """Each row of each `these are referred to:` table of the feature: its thing, its name and its reference."""
    _, pickles = the_feature()
    rows = []
    for pickle in pickles:
        for step in pickle["steps"]:
            if step["text"] == "these are referred to:":
                header, *body = [[cell["value"] for cell in row["cells"]] for row in step["argument"]["dataTable"]["rows"]]
                rows += [(pickle["name"], dict(zip(header, row))) for row in body]
    return rows


class TestShortReferences:
    """Short references · runtime/short-references.feature, tests/vectors/references/vectors.json, ontologies/cascade.ttl

    A reference is a kind word, a marker where the kind has one, and the first 12 hex characters of the thing's name.
    The kind words are the `cascade:refKind` of each citable class; the vectors hold the grammar and the ids that every
    runtime reproduces.

    @rule references R1
    """

    class TestGivenTheValidReferencesOfTheVectors:
        """given the valid references of the vectors"""

        def test_is_read_as_the_kind_the_marker_and_the_id_it_gives(self):
            """is read as the kind, the marker and the id the vector gives

            Each reference is read by R1's grammar; one that reads as another triple, or as none, fails. Every kind word
            and every marker of the lists is used by one.
            """
            wrong = [v["reference"] for v in vectors()["valid"]
                     if parsed(v["reference"]) != (v["kind"], v["marker"], v["id"])]
            kinds = vectors()["kinds"]
            assert wrong == []
            assert {v["kind"] for v in vectors()["valid"]} == {*kinds["marked"], *kinds["unmarked"]}
            assert {v["marker"] for v in vectors()["valid"]} == {*vectors()["markers"], None}

    class TestGivenTheInvalidTextsOfTheVectors:
        """given the invalid texts of the vectors"""

        def test_is_read_as_no_reference(self):
            """is read as no reference

            Each text is read by R1's grammar as a whole; one that reads as a reference fails, a text with a line break
            after a valid reference included.
            """
            assert len(vectors()["invalid"]) > 30
            assert [v["text"] for v in vectors()["invalid"] if parsed(v["text"]) is not None] == []

        def test_holds_a_reason_for_each_and_none_twice(self):
            """holds a reason for each, and no text twice"""
            texts = [v["text"] for v in vectors()["invalid"]]
            assert sorted(v["text"] for v in vectors()["invalid"] if not v["why"]) == [] and len(set(texts)) == len(texts)

    class TestGivenTheNamesOfTheVectors:
        """given the names of the vectors, and the ids R3 works out of them"""

        def test_gives_each_name_the_id_the_vector_says(self):
            """gives each name the id the vector says

            An id is made from a `urn:uuid:` as the UUID's digits without hyphens, from an `ni:///sha-256;` name as the
            hash's bytes in hex, and from an entry's name as its hash; each in lower case, the first 12 characters.
            """
            wrong = [(v["name"], id_of(v["name"])) for v in vectors()["ids"] if id_of(v["name"]) != v["id"]]
            assert wrong == []
            assert {re.match(r"urn:uuid:|ni:///sha-256;|urn:cascade:entry:", v["name"])[0] for v in vectors()["ids"]} == {
                "urn:uuid:", "ni:///sha-256;", "urn:cascade:entry:"}

        def test_gives_the_hash_of_a_name_its_bytes_and_not_its_text(self):
            """gives the hash of a name its bytes in hex, and not the first characters of its text"""
            [vector] = [v for v in vectors()["ids"] if v["name"].endswith("mlP4M3MU6FDEoeHJF6GRr-LuhBzOMUoqUdvgpoWlI18")]
            assert vector["id"] != "mlP4M3MU6FDE".lower() and vector["id"] == "9a53f8337314"

        def test_gives_the_other_names_no_id(self):
            """gives the other names no id

            Each name of the `noReference` list, one of another form or a near miss of a form (a UUID of 31 digits, a
            padded hash, a hash of 63 digits), is given none.
            """
            assert len(vectors()["noReference"]) > 10
            assert [v["name"] for v in vectors()["noReference"] if id_of(v["name"]) is not None] == []

    class TestGivenTheClashesOfTheVectors:
        """given the clashes of the vectors"""

        def test_holds_names_that_differ_and_share_their_id_and_a_reference_that_follows_from_it(self):
            """holds names that differ and share one id, and the reference they share

            A clash is two names of one kind (and one marker, where the kind has one) with one id: each pair's names
            differ, their ids are the same and give the reference the vector names.
            """
            for clash in vectors()["clashes"]:
                first, second = clash["names"]
                marker = clash.get("marker")
                assert first != second and id_of(first) == id_of(second)
                assert parsed(clash["reference"]) == (clash["kind"], marker, id_of(first))

        def test_holds_no_clash_between_references_that_differ(self):
            """holds no clash between references that differ

            One id under two kinds, or under two markers of one kind, gives references that differ.
            """
            for group in vectors()["noClash"]:
                references = [each["reference"] for each in group["references"]]
                assert len(set(references)) == len(references)
                assert {parsed(reference)[2] for reference in references} == {id_of(each["name"]) for each in group["references"]}

    class TestGivenTheClassesWithAKindWord:
        """given each class of `cascade.ttl` with a `cascade:refKind`"""

        def test_has_exactly_one_word(self):
            """has exactly one word

            Collects each class with the property; one with two words, or with a word that is no plain string, fails. The
            classes named in the vectors, the sixteen clinical records and the judgment, annotation and person classes,
            are among them.
            """
            words = kind_words()
            assert len(words) >= 17
            assert sorted(str(cls) for cls, each in words.items() if len(each) != 1) == []
            assert all(isinstance(word, Literal) and word.datatype is None
                       for word in ontology().objects(None, CASCADE.refKind))

        def test_has_a_word_no_other_class_has_but_person(self):
            """has a word no other class has, but person

            The subject and a related person are one kind, `person`; any other word given to two classes fails.
            """
            by_word = {}
            for cls, [word] in kind_words().items():
                by_word.setdefault(word, set()).add(cls)
            assert {word for word, classes in by_word.items() if len(classes) > 1} == ONE_WORD_FOR_TWO_CLASSES
            assert by_word["person"] == {CASCADE.Subject, CASCADE.RelatedPerson}

        def test_has_a_word_the_grammar_allows(self):
            """has a word the grammar allows

            The word is lower-case words joined by hyphens, and is one of the kinds of the vectors, those with a marker
            and those with none; a word of the held kinds, `msg` and `conv`, fails.
            """
            kinds = vectors()["kinds"]
            words = {word for [word] in kind_words().values()}
            assert [word for word in words if not KIND_WORD.fullmatch(word)] == []
            assert words <= {*kinds["marked"], *kinds["unmarked"]}
            assert not words & set(kinds["held"])

        def test_names_the_kinds_of_the_vectors_but_doc_and_no_other(self):
            """names the kinds of the vectors, but doc, and no other

            `doc` is a source document, a `prov:Entity` named by `cascade:DocumentNamingRule`, with no class of its own.
            """
            kinds = vectors()["kinds"]
            assert {word for [word] in kind_words().values()} == {*kinds["marked"], *kinds["unmarked"]} - CITED_BY_NO_CLASS

        def test_is_marked_where_it_is_one_of_the_sixteen_clinical_classes_of_the_records_query(self):
            """is one of the marked kinds where it is one of the sixteen clinical classes of the records query

            The classes of `queries/derivations/records.rq`'s first table are the clinical records; each has a kind of
            the vectors' marked list, and no other class has one.
            """
            kinds = vectors()["kinds"]
            clinical = classes_of_the_records_query()
            words = {cls: word for cls, [word] in kind_words().items()}
            assert len(clinical) == 16
            assert {cls for cls, word in words.items() if word in kinds["marked"]} == clinical
            assert {cls: words[cls] for cls in clinical}[CASCADE.ClinicalNoteOrDocument] == "note"
            assert {words[cls] for cls in clinical} == set(kinds["marked"])

        def test_names_the_other_classes_a_pod_cites(self):
            """names the other classes a pod cites

            The judgment, the web annotation, the subject and a related person, a patient profile, an organization
            and a revision.
            """
            words = {cls: word for cls, [word] in kind_words().items()}
            assert {cls: word for cls, word in words.items() if word in vectors()["kinds"]["unmarked"]} == {
                CASCADE.Judgment: "judgment", OA.Annotation: "annotation", CASCADE.Subject: "person",
                CASCADE.RelatedPerson: "person", CASCADE.PatientProfile: "patient-profile",
                CASCADE.Organization: "organization", CASCADE.Revision: "revision"}

        def test_is_none_of_a_server(self):
            """is none of a server

            The classes the vectors list as having no kind have no `cascade:refKind`.
            """
            classes = [URIRef(CASCADE[name.removeprefix("cascade:")]) for name in vectors()["kinds"]["classesWithNoKind"]]
            assert len(classes) == 1
            assert [cls for cls in classes if (cls, RDF.type, None) not in ontology()] == []
            assert [cls for cls in classes if (cls, CASCADE.refKind, None) in ontology()] == []

    class TestGivenTheTermRefKind:
        """given the term `cascade:refKind`"""

        def test_is_declared_once_as_an_annotation_property_with_a_label_and_a_comment(self):
            """is declared once as an annotation property with a label and a comment"""
            graph = ontology()
            assert list(graph.objects(CASCADE.refKind, RDF.type)) == [URIRef("http://www.w3.org/2002/07/owl#AnnotationProperty")]
            assert len(list(graph.objects(CASCADE.refKind, URIRef("http://www.w3.org/2000/01/rdf-schema#label")))) == 1
            assert len(list(graph.objects(CASCADE.refKind, URIRef("http://www.w3.org/2000/01/rdf-schema#comment")))) == 1

    class TestGivenTheFeature:
        """given `runtime/short-references.feature`"""

        def test_holds_rules_numbered_from_r1_and_each_with_an_example_or_the_reason_for_none(self):
            """holds rules numbered from R1, each with an example or the reason it has none

            Read through `contract.feature_documents`. A rule with no example says "No example".
            """
            document, _ = the_feature()
            rules = [child["rule"] for child in document["feature"]["children"] if "rule" in child]
            assert [rule["name"].split(".")[0] for rule in rules] == [f"R{n}" for n in range(1, len(rules) + 1)]
            assert [rule["name"] for rule in rules
                    if not any("scenario" in child for child in rule["children"])
                    and "No example" not in rule["description"]] == []

        def test_writes_each_reference_of_an_example_as_its_name_gives_it(self):
            """writes each reference of an example as its name gives it

            In each row of each example's table the reference reads by R1 and its id is the one R3 works out of the
            name; a marker `r` stands over a name of a record, `v` of a version, `e` of an entry, and none over a
            document, a judgment, a note or a person.
            """
            rows = referred_to_rows()
            assert len(rows) >= 10
            wrong = []
            for example, row in rows:
                kind, marker, id = parsed(row["reference"]) or (None, None, None)
                name = row["name"]
                form = {"r": UUID_NAME, "v": HASH_NAME, "e": ENTRY_NAME, None: None}.get(marker)
                if kind is None or id != id_of(name) or (form is not None and not form.fullmatch(name)):
                    wrong.append((example, row["thing"]))
                if marker is None and not (UUID_NAME.fullmatch(name) or HASH_NAME.fullmatch(name)):
                    wrong.append((example, row["thing"]))
            assert wrong == []
            assert {parsed(row["reference"])[0] for _, row in rows} >= {"allergy", "doc", "judgment", "annotation", "person"}
            assert {parsed(row["reference"])[1] for _, row in rows} == {"r", "v", "e", None}

        def test_says_where_msg_and_conv_wait(self):
            """says where msg and conv wait

            The feature names the two held kinds and vocabulary #699.
            """
            document, _ = the_feature()
            text = json.dumps(document)
            assert all(word in text for word in (*vectors()["kinds"]["held"], "#699"))
