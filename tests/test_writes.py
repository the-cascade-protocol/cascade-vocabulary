import json
import re
from functools import cache

import pytest
from rdflib.namespace import OWL, RDF

from api import CALLS, arm_of, errors, followed, keys, named_by
from contract import ROOT, feature_documents
from ontologies import terms

SCRIPTED = ROOT / "runtime" / "scripted-input"
WRITE_STEP = re.compile(r'^(?:[A-Z][a-z]+ writes|an app writes) "([^"]*)" ')
NEW_POD = re.compile(r"^a new pod for ([A-Z][a-z]+) ")
DESCRIBED = re.compile(r"^(?:(version \d+ of )|(the entry of ))?([a-z][a-z-]*) ")
REFUSED_FOR_ITS_SHAPE = {
    "annotate-with-an-uppercase-id": "an id that is no lower-case urn:uuid:",
    "annotate-about-nothing": "a list with nothing in it",
    "annotate-with-no-text": "a text with no character",
    "annotate-for-a-reminder": "a purpose that is neither of its two",
    "judge-about-the-peanut-allergy": "an About that names no subject",
    "judge-acknowledged-the-peanut-allergy": "an acknowledged that names no warning",
    "judge-about-two-members": "more members than its verdict's arm takes",
    "judge-before-with-no-earlier": "a Before that names no earlier",
    "judge-before-with-no-later": "a Before that names no later",
    "judge-given-for-with-no-from": "a link that names no from",
    "judge-given-for-with-no-to": "a link that names no to",
    "judge-given-for-to-nothing": "a link of a list with nothing in it as its to",
    "judge-separate-with-no-to": "a separate that names no to",
    "judge-separate-with-members": "a separate that names members, which its arm does not take",
    "judge-different-with-a-from-and-to": "a Different that names a from and a to, which its arm does not take",
    "judge-said-by-no-one": "an empty name",
    "judge-taking-ventolin-said-on-a-day-alone": "a day with no time, as when it was said",
    "judge-same-over-one-medicine": "fewer members than its verdict's arm takes",
    "retract-nothing-named": "a key its call needs, left out",
    "enter-nothing": "a list with nothing in it",
    "enter-a-nested-value": "a nested value for a property whose range is no node class",
    "judge-drafted-by-a-model-with-no-label": "a drafting model with no label",
    "judge-drafted-by-a-model-with-an-iri-that-is-no-iri": "a drafting model named by no IRI",
    "judge-drafted-by-a-model-with-a-key-it-does-not-take": "a drafting model with a key more",
    "judge-drafted-by-a-model-named-by-a-short-reference": "a drafting model named by a short reference",
    "judge-drafted-by-a-model-with-a-label-of-spaces": "a drafting model with a label of no character but spaces",
}
NAMED_AMISS = {
    "judge-a-version": "a version as a member, where its arm takes records",
    "judge-an-entry": "an entry as a member, where its arm takes records",
    "judge-taking-the-peanut-allergy": "an allergy as a member, where its arm takes medications",
    "judge-before-a-record-as-earlier": "a record as the earlier, where its arm takes revisions",
    "judge-given-for-from-a-note": "a note as the from, where its arm takes records",
    "judge-is-about-to-a-note": "a note among the to, where its arm takes records",
    "judge-said-by-an-allergy": "an allergy as who said it",
    "judge-about-the-latex-gloves-allergy": "an allergy as the member, where its arm takes patient profiles",
    "annotate-about-an-entry": "an entry as what a note is about",
    "retract-a-version": "a version as what is taken back",
    "retract-an-entry": "an entry as what is taken back",
    "enter-an-unknown-field": "a field the vocabulary defines no property of",
}


@cache
def properties(prefixes):
    """The local name of each property the vocabulary defines in the namespace of each of `prefixes` ending in a colon,
    and the one a `prefix:local` names: what a field's key may be."""
    namespaces = {f"{prefix}:": str(namespace) for prefix, namespace in terms().namespaces()}
    return {str(subject).removeprefix(namespace) for each in prefixes
            for namespace in [namespaces[each.split(":")[0] + ":"]] for kind in (OWL.DatatypeProperty, OWL.ObjectProperty)
            for subject in terms().subjects(RDF.type, kind)
            if str(subject).startswith(namespace) and (each.endswith(":") or str(subject) == namespace + each.split(":")[1])}


def amiss(schema, resolver, value):
    """What `value`, of `schema`, names in a form its key's `x-cascade-named-by` does not list, and each field whose
    key the vocabulary defines no property of."""
    schema, resolver = followed(schema, resolver)
    if "x-cascade-named-by" in schema:
        return [] if named_by(schema["x-cascade-named-by"], value) else [value]
    if "x-cascade-properties" in schema and isinstance(value, dict):
        defined = properties(tuple(schema["x-cascade-properties"]))
        return [key for key in value if key not in defined]
    if "items" in schema and isinstance(value, list):
        return [found for item in value for found in amiss(schema["items"], resolver, item)]
    if isinstance(value, dict):
        taken, _ = keys(schema, resolver)
        return [found for key, item in value.items() if key in taken for found in amiss(*taken[key], item)]
    return []


def write_steps():
    """Each write step of the features: the body it names, by its person's folder and its name, and whether the
    example shows it refused (a `that step is refused` after it, before the next Given or When)."""
    for path, _, pickles in feature_documents():
        for pickle in pickles:
            steps = pickle["steps"]
            person = next((found.group(1).lower() for step in steps[:1] if (found := NEW_POD.match(step["text"]))), None)
            for at, step in enumerate(steps):
                if not (found := WRITE_STEP.match(step["text"])):
                    continue
                after = []
                for later in steps[at + 1:]:
                    if later["type"] != "Outcome":
                        break
                    after.append(later["text"])
                yield path.name, pickle["name"], person, found.group(1), "that step is refused" in after


def answers():
    """Each answer of a write an example states: an `it answers` table after a write step, with no query between."""
    for path, _, pickles in feature_documents():
        for pickle in pickles:
            written = None
            for step in pickle["steps"]:
                if found := WRITE_STEP.match(step["text"]):
                    written = found.group(1)
                elif step["text"].startswith("the query is"):
                    written = None
                elif step["text"] == "it answers:" and written is not None:
                    rows = [[cell["value"] for cell in row["cells"]] for row in step["argument"]["dataTable"]["rows"]]
                    yield f"{path.name}: {pickle['name']}", written, rows


def reference(cell):
    """The reference of the form a table's cell describes: `the judgment "…"`, `the note "…"`, a record by its kind
    word, `version 1 of` one, `the entry of` one or a person by their name. Its id is the runtime's to work out, so
    twelve zeros stand in."""
    if cell.startswith("the judgment "):
        return "judgment:000000000000"
    if cell.startswith("the note "):
        return "annotation:000000000000"
    if re.fullmatch(r"[A-Z][a-z]+", cell):
        return "person:000000000000"
    found = DESCRIBED.match(cell)
    if found is None:
        return cell
    marker = "v" if found.group(1) else "e" if found.group(2) else "r"
    return f"{found.group(3)}@{marker}:000000000000"


def answer_of(call, rows):
    """The JSON answer a table states: one that wrote nothing from `written`, `refused` and `key` and `ref`, else the
    references it describes, `enter`'s each row one of its records."""
    header, *values = rows
    if "written" in header:
        cells = [dict(zip(header, row)) for row in values]
        stated = {"written": json.loads(cells[0]["written"])}
        if cells[0].get("refused") == "true":
            return {**stated, "refused": "why, in the runtime's own words"}
        return {**stated, "invalid": [{"key": json.loads(each["key"]), "ref": json.loads(each["ref"])} for each in cells]}
    items = [{key: reference(cell) for key, cell in zip(header, row)} for row in values]
    return {"records": items} if call == "enter" else items[0] if len(items) == 1 else items


def body_path(person, name):
    return SCRIPTED / person / "writes" / f"{name}.json"


def call_of(name):
    return name.split("-", 1)[0]


@cache
def bodies():
    """Each body a feature writes, with whether any example shows it written and whether any shows it refused."""
    found = {}
    for _, _, person, name, refused in write_steps():
        written_in, refused_in = found.get((person, name), (False, False))
        found[(person, name)] = (written_in or not refused, refused_in or refused)
    return found


def read(person, name):
    return json.loads(body_path(person, name).read_text(encoding="utf-8"))


EVERY_BODY = sorted(bodies())
ANSWERS = list(answers())


class TestWrites:
    """The calls that write · runtime/writes.feature, runtime/scripted-input/*/writes/, api/

    An app writes with six calls, four of them, enter, judge, annotate and retract, each one JSON body. A feature's write step names
    a body in its person's writes folder, whose first word names its call, and states what the call answers. Without a
    second runtime the vocabulary holds each body and each answer to its call's schema in `api/`, and each name a body
    gives to the forms its key is named by.
    """

    class TestGivenTheFeatures:
        def test_write_with_every_call(self):
            """write with every call

            The bodies the features write name, between them, each of the four calls by their first word.
            """
            assert {call_of(name) for _, name in EVERY_BODY} == set(CALLS)

        def test_name_only_bodies_their_persons_writes_folder_holds(self):
            """name only bodies their person's writes folder holds"""
            assert [f"{person}/writes/{name}.json" for person, name in EVERY_BODY
                    if person is None or not body_path(person, name).is_file()] == []

        def test_write_every_body_a_writes_folder_holds(self):
            """write every body a writes folder holds

            A body no example writes specifies nothing, so none is left in a writes folder.
            """
            held = {(path.parent.parent.name, path.stem) for path in SCRIPTED.glob("*/writes/*.json")}
            assert sorted(held - set(EVERY_BODY)) == []

        def test_show_refused_every_body_listed_here_as_refused(self):
            """show refused every body listed here as refused

            The bodies this file lists as refused for their shape, and as naming a thing amiss, are each one an
            example writes and shows refused.
            """
            refused = {name for (_, name), (_, shown) in bodies().items() if shown}
            assert sorted({*REFUSED_FOR_ITS_SHAPE, *NAMED_AMISS} - refused) == []

    class TestGivenEveryBodyAFeatureWrites:
        @pytest.mark.parametrize("person, name", EVERY_BODY, ids=[f"{person}/{name}" for person, name in EVERY_BODY])
        def test_is_of_its_calls_schema_unless_refused_for_its_shape(self, person, name):
            """is of its call's schema, unless refused for its shape

            The body validates against `api/<call>.schema.json`, as every body an example writes, answers `invalid`
            for, or refuses by a rule the pod holds does. A body D1 refuses for its shape fails it, and only those this
            file lists so: no key its call does not take, none left out that it needs, and each value of a form its
            key takes. A judgment of fewer members than its verdict's arm takes fails it too. A rule the pod refuses after its
            `invalid` check, as a nested key that is no property of its node's class, does not.
            """
            assert bool(errors(call_of(name), read(person, name))) == (name in REFUSED_FOR_ITS_SHAPE)

        @pytest.mark.parametrize("person, name", EVERY_BODY, ids=[f"{person}/{name}" for person, name in EVERY_BODY])
        def test_names_each_thing_as_its_key_is_named_unless_listed(self, person, name):
            """names each thing as its key is named, unless listed

            In a body of its call's schema each name is written in a form its key's `x-cascade-named-by` lists, and
            each field's key is a property `ontologies/cascade.ttl` defines; only the bodies this file lists as naming
            a thing amiss break this, each one an example refuses.
            """
            call, body = call_of(name), read(person, name)
            assert bool(not errors(call, body) and amiss(*arm_of(call, body), body)) == (name in NAMED_AMISS)

    class TestGivenEveryAnswerAFeatureStates:
        @pytest.mark.parametrize("where, name, rows", ANSWERS, ids=[f"{name}-{at}" for at, (_, name, _) in
                                                                    enumerate(ANSWERS)])
        def test_is_of_its_calls_answer_schema(self, where, name, rows):
            """is of its call's answer schema

            The table's columns are the keys of the call's answer, or `written` with `refused` or with `invalid`, whose rows are `key` and `ref`, and each
            thing it describes is a reference of the kind its key takes.
            """
            assert errors(call_of(name), answer_of(call_of(name), rows), "answer") == []
