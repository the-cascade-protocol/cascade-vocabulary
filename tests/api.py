"""The write calls' JSON Schemas, api/*.schema.json, as the tests read them: each parsed once, in one registry that
resolves the `$ref`s between them."""

import json
import re
from functools import cache

from jsonschema import Draft202012Validator, ValidationError
from jsonschema.validators import extend
from referencing import Registry, Resource

from contract import ROOT

API = ROOT / "api"
CALLS = ("enter", "judge", "annotate", "retract")
# The calls that bring files in, whose request a feature's import and connect steps make: no example writes their body.
BRINGING = ("import", "connect")


def ecma_pattern(validator, pattern, instance, schema):
    """`pattern` read as ECMA-262 reads it, as JSON Schema says: its closing `$` ends the text, where Python's `re`
    would let a line break follow."""
    if validator.is_type(instance, "string") and not re.search(re.sub(r"(?<!\\)\$$", r"\\Z", pattern), instance):
        yield ValidationError(f"{instance!r} does not match {pattern!r}")


Validator = extend(Draft202012Validator, {"pattern": ecma_pattern})


@cache
def documents():
    """Each schema file of api/, by its file name."""
    return {path.name: json.loads(path.read_text(encoding="utf-8")) for path in sorted(API.glob("*.schema.json"))}


@cache
def registry():
    return Registry().with_resources((document["$id"], Resource.from_contents(document))
                                     for document in documents().values())


def uri(call, part):
    """The URI of `part`, one of the `$defs` of `call`'s schema."""
    return f"{documents()[f'{call}.schema.json']['$id']}#/$defs/{part}"


def lookup(ref, resolver=None):
    """The schema `ref` names, as it is written, and the resolver for the `$ref`s inside it."""
    found = (resolver or registry().resolver()).lookup(ref)
    return found.contents, found.resolver


def followed(schema, resolver):
    """`schema` with each `$ref` it starts with followed, its own keywords laid over the ones it names."""
    while "$ref" in schema:
        named, resolver = lookup(schema["$ref"], resolver)
        schema = {**named, **{key: value for key, value in schema.items() if key != "$ref"}}
    return schema, resolver


def errors(call, value, part="request"):
    """What `call`'s schema finds wrong with `value`, read as its `part`: `request` or `answer`."""
    return [error.message for error in Validator({"$ref": uri(call, part)}, registry=registry()).iter_errors(value)]


def named_by(forms, name):
    """Whether `name` is written in one of `forms`, an `x-cascade-named-by`: names of `common.schema.json`'s `$defs`."""
    return any(not errors("common", name, form) for form in forms)


def keys(schema, resolver):
    """The keys an object schema takes, each with its schema, and the keys it needs, through its `allOf`. A key both
    give has the two schemas laid one over the other."""
    schema, resolver = followed(schema, resolver)
    taken = {key: (value, resolver) for key, value in schema.get("properties", {}).items()}
    needed = set(schema.get("required", []))
    for part in schema.get("allOf", []):
        more, more_needed = keys(part, resolver)
        for key, (value, inner) in more.items():
            own = taken.get(key, ({}, resolver))[0]
            taken[key] = ({**value, **own}, inner)
        needed |= more_needed
    return taken, needed


def alternatives(schema, resolver):
    """The sets of keys a body must carry, one for each way a `oneOf` of `required` lists lets it satisfy the schema:
    the one set `keys` gives when there is no such `oneOf`."""
    schema, resolver = followed(schema, resolver)
    needed = keys(schema, resolver)[1]
    options = [set(option["required"]) for option in schema.get("oneOf", []) if set(option) <= {"required", "properties"}]
    return [needed | option for option in options] or [needed]


def arms(call):
    """Each arm of `call`'s request, as `(label, schema, resolver)`: `judge`'s one per verdict, labelled `judge
    <verdict>`, and the one object of each other call."""
    request, resolver = lookup(uri(call, "request"))
    if "oneOf" not in request:
        return [(call, request, resolver)]
    return [(f"{call} {part['$ref'].rsplit('/', 1)[1]}", *followed(part, resolver)) for part in request["oneOf"]]


def arm_of(call, body):
    """The arm of `call`'s request `body` is written to: for `judge` the arm of its verdict, or nothing."""
    if call != "judge":
        return arms(call)[0][1:]
    for _, schema, resolver in arms(call):
        verdict, _ = keys(schema, resolver)[0]["verdict"]
        if isinstance(body, dict) and body.get("verdict") == verdict.get("const"):
            return schema, resolver
    return None
