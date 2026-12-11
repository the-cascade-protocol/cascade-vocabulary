import json
import re
from functools import cache

import pytest
from rdflib.namespace import OWL, RDF

from contract import CASCADE, ROOT, feature_documents
from ontologies import terms

SCRIPTED = ROOT / "runtime" / "scripted-input"
WRITE_STEP = re.compile(r'^(?:[A-Z][a-z]+ writes|an app writes) "([^"]*)" ')
NEW_POD = re.compile(r"^a new pod for ([A-Z][a-z]+) ")
UUID = re.compile(r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
REFERENCE = re.compile(r"^([a-z][a-z-]*)(?:@([rve]))?:[0-9a-f]{12}$")
FULL_NAME = re.compile(r"^(?:urn|ni|https?):[^\s<>\"{}|\\^`]+$")
UNMARKED = {"doc", "judgment", "annotation", "person"}
CALLS = {
    "enter": {"id", "records"},
    "judge": {"id", "verdict", "members"},
    "annotate": {"id", "text", "about", "purpose"},
    "retract": {"id", "what"},
}
LEAST_MEMBERS = {"same": 2, "different": 2, "erroneous": 1, "agreed": 1, "declined": 1, "taking": 1,
                 "stoppedTaking": 1, "notSureIfTaking": 1}
PURPOSES = {"question", "comment"}


@cache
def properties():
    """The local name of each property the vocabulary defines in its namespace: what a field's key may be."""
    return {str(subject).removeprefix(str(CASCADE)) for kind in (OWL.DatatypeProperty, OWL.ObjectProperty)
            for subject in terms().subjects(RDF.type, kind) if str(subject).startswith(str(CASCADE))}


def is_name(value):
    """A thing named by its short reference, a clinical kind's with its @r, @v or @e marker and the others' with none,
    or by its full name."""
    if not isinstance(value, str):
        return False
    found = REFERENCE.match(value)
    if found:
        return (found.group(2) is None) == (found.group(1) in UNMARKED)
    return bool(FULL_NAME.match(value))


def marker(value):
    found = REFERENCE.match(value) if isinstance(value, str) else None
    return found.group(2) if found else None


def names_no_version_or_entry(value):
    """A name that is no version's or entry's reference; a full name's thing only the pod shows."""
    return is_name(value) and marker(value) not in ("v", "e")


def names_no_entry(value):
    """A name that is no entry's reference: a version's is taken as its record's."""
    return is_name(value) and marker(value) != "e"


def is_field_value(value):
    if isinstance(value, list):
        return bool(value) and all(is_field_value(item) and not isinstance(item, list) for item in value)
    if isinstance(value, dict):
        return set(value) == {"system", "code"} and all(isinstance(part, str) and part for part in value.values())
    return isinstance(value, (str, int, float, bool))


def call_faults(call, body):
    """What breaks the call's body shape, as far as the body alone shows it."""
    if call == "enter":
        records = body["records"]
        if not isinstance(records, list) or not records:
            return ["records is no list of at least one record"]
        faults = []
        for record in records:
            if not isinstance(record, dict) or set(record) != {"kind", "fields"}:
                faults.append("a record is not { kind, fields }")
                continue
            if not isinstance(record["kind"], str) or not record["kind"]:
                faults.append("a record's kind is no word or IRI")
            if not isinstance(record["fields"], dict) or not record["fields"]:
                faults.append("a record's fields are no object of at least one field")
                continue
            faults += [f"{key} is no property the vocabulary defines" for key in record["fields"] if key not in properties()]
            faults += [f"{key} has a value of no form a field takes" for key, value in record["fields"].items()
                       if not is_field_value(value)]
        return faults
    if call == "judge":
        members = body["members"]
        least = LEAST_MEMBERS.get(body["verdict"]) if isinstance(body["verdict"], str) else None
        if least is None:
            return [f"{body['verdict']!r} is no verdict a judge takes"]
        if not isinstance(members, list) or len({json.dumps(member) for member in members}) < least:
            return [f"a {body['verdict']} takes at least {least} members"]
        return [f"{member!r} names no record" for member in members if not names_no_version_or_entry(member)]
    if call == "annotate":
        faults = [] if isinstance(body["text"], str) and body["text"] else ["text is empty"]
        if not isinstance(body["purpose"], str) or body["purpose"] not in PURPOSES:
            faults.append(f"{body['purpose']!r} is no purpose")
        about = body["about"]
        if not isinstance(about, list) or not about:
            return faults + ["about names nothing"]
        return faults + [f"{target!r} names no record, document or note" for target in about if not names_no_entry(target)]
    return [] if names_no_version_or_entry(body["what"]) else [f"{body['what']!r} names nothing a retraction takes"]


def faults(call, body):
    """What breaks the specification of a write in its body alone, or nothing: its JSON, its keys, its id, saidBy and
    the names in it. What only the pod shows, a reference to nothing held or a kind it files nowhere, is not seen."""
    if not isinstance(body, dict):
        return ["the body is no JSON object"]
    missing, unknown = CALLS[call] - set(body), set(body) - CALLS[call] - {"saidBy"}
    if missing or unknown:
        return [f"{call} lacks {sorted(missing)} or holds {sorted(unknown)}"]
    found = [] if isinstance(body["id"], str) and UUID.match(body["id"]) else ["id is no lower-case urn:uuid:"]
    if "saidBy" in body and not is_name(body["saidBy"]):
        found.append("saidBy names no one")
    return found + call_faults(call, body)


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
WRITTEN = [key for key in EVERY_BODY if bodies()[key][0]]


class TestWrites:
    """The calls that write · runtime/writes.feature, runtime/scripted-input/*/writes/

    An app writes with four calls, enter, judge, annotate and retract, each one JSON body. A feature's write step names
    a body in its person's writes folder, whose first word names its call. Without a second runtime the vocabulary
    checks what the body alone shows: that it parses, holds its call's keys, is named by a lower-case urn:uuid:,
    names things by reference or full name, and keys its fields by the vocabulary's own property names.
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

    class TestGivenEveryBodyAFeatureShowsWritten:
        @pytest.mark.parametrize("person, name", WRITTEN, ids=[f"{person}/{name}" for person, name in WRITTEN])
        def test_is_of_its_calls_shape(self, person, name):
            """is of its call's shape

            It parses as a JSON object of its call's keys, its id a lower-case urn:uuid:, every thing it names a short
            reference or a full name, and every field's key a property `ontologies/cascade.ttl` defines.
            """
            assert faults(call_of(name), read(person, name)) == []

    class TestGivenEveryBodyAFeatureWrites:
        @pytest.mark.parametrize("person, name", EVERY_BODY, ids=[f"{person}/{name}" for person, name in EVERY_BODY])
        def test_breaks_its_calls_shape_only_where_an_example_shows_it_refused(self, person, name):
            """breaks its call's shape only where an example shows it refused

            A body that breaks its call's shape in a way the body alone shows is one an example shows refused, so no
            example writes a body the specification refuses.
            """
            assert not faults(call_of(name), read(person, name)) or bodies()[(person, name)][1]


ANNOTATE = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "text": "Why?", "about": ["allergy@r:25a4876c740b"],
            "purpose": "question"}
ENTER = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20",
         "records": [{"kind": "condition", "fields": {"conditionName": "Asthma", "onsetDate": "2019"}}]}
JUDGE = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "verdict": "same",
         "members": ["medication@r:3a850ad07e16", "urn:uuid:d2d84b12-5b41-8ad3-aeee-ca2e7c70e781"]}
RETRACT = {"id": "urn:uuid:0d6b2f6e-3f1c-4a59-9c2e-6a7d1b8e4f20", "what": "annotation:a09473d7c660",
           "saidBy": "person:7c2d9e415a8b"}
BROKEN = {
    "a field the vocabulary does not define": ("enter", {**ENTER, "records": [{"kind": "condition",
                                                                              "fields": {"diagnosisName": "Asthma"}}]}),
    "a nested field value": ("enter", {**ENTER, "records": [{"kind": "condition",
                                                             "fields": {"conditionName": {"text": "Asthma"}}}]}),
    "no record": ("enter", {**ENTER, "records": []}),
    "an id that is no urn:uuid:": ("annotate", {**ANNOTATE, "id": "question-1"}),
    "an id in upper case": ("annotate", {**ANNOTATE, "id": ANNOTATE["id"].upper().replace("URN:UUID:", "urn:uuid:")}),
    "a key its call does not take": ("annotate", {**ANNOTATE, "pod": "ben"}),
    "a key its call needs left out": ("annotate", {key: value for key, value in ANNOTATE.items() if key != "purpose"}),
    "about nothing": ("annotate", {**ANNOTATE, "about": []}),
    "no text": ("annotate", {**ANNOTATE, "text": ""}),
    "a purpose of no form": ("annotate", {**ANNOTATE, "purpose": "reminder"}),
    "said by no one": ("annotate", {**ANNOTATE, "saidBy": ""}),
    "a Same of one member": ("judge", {**JUDGE, "members": JUDGE["members"][:1]}),
    "a Same of one member twice": ("judge", {**JUDGE, "members": JUDGE["members"][:1] * 2}),
    "a clinical kind with no marker": ("judge", {**JUDGE, "members": ["condition:58858af9286c", JUDGE["members"][0]]}),
    "a person that is no twelve hex digits": ("annotate", {**ANNOTATE, "saidBy": "person:Sally"}),
    "a person with a marker": ("annotate", {**ANNOTATE, "saidBy": "person@r:7c2d9e415a8b"}),
    "an entry as a thing a note is about": ("annotate", {**ANNOTATE, "about": ["allergy@e:41376997974d"]}),
    "a version as a member": ("judge", {**JUDGE, "members": [JUDGE["members"][0], "medication@v:9a53f8337314"]}),
    "a verdict no judge takes": ("judge", {**JUDGE, "verdict": "about"}),
    "a retraction of an entry": ("retract", {**RETRACT, "what": "allergy@e:41376997974d"}),
    "a body that is no object": ("retract", [RETRACT]),
}


class TestChecksOfTheBodyCheck:
    """Checks of the check on a write's body · tests/test_writes.py

    `faults()` is what the body tests above rest on, so it is held to bodies whose answer is known.
    """

    class TestFaults:
        """`faults()`"""

        @pytest.mark.parametrize("call, body", [("annotate", ANNOTATE), ("enter", ENTER), ("judge", JUDGE),
                                                ("retract", RETRACT)], ids=["annotate", "enter", "judge", "retract"])
        def test_finds_nothing_in_a_body_of_its_calls_shape(self, call, body):
            """finds nothing in a body of its call's shape"""
            assert faults(call, body) == []

        def test_finds_nothing_in_a_note_about_a_document_or_a_version(self):
            """finds nothing in a note about a document or a version"""
            assert faults("annotate", {**ANNOTATE, "about": ["doc:2bde9d43b34c", "allergy@v:9a53f8337314"]}) == []

        @pytest.mark.parametrize("call, body", list(BROKEN.values()), ids=list(BROKEN))
        def test_finds_a_body_breaking_its_calls_shape(self, call, body):
            """finds a body breaking its call's shape

            Each body is one of its call's shape with one thing broken, so the check must find a fault in it.
            """
            assert faults(call, body) != []
