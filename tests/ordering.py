"""How the rows a query gives are compared with the rows a fixture's result file wants, each term as N-Triples: as
multisets, and, where the query ends in an ORDER BY, in the order its keys give, rows the keys tie either way round."""

import re
from collections import Counter
from dataclasses import dataclass

from rdflib import Literal

XSD = "http://www.w3.org/2001/XMLSchema#"
LANG_STRING = "http://www.w3.org/1999/02/22-rdf-syntax-ns#langString"
BLANK, IRI, LITERAL = 1, 2, 3


@dataclass(frozen=True, order=True)
class Term:
    """An RDF term as SPARQL tells terms apart: its kind, its IRI, blank node label or lexical form, and a literal's
    datatype and language."""
    kind: int
    value: str
    datatype: str | None = None
    lang: str | None = None

    def __str__(self):
        if self.kind == IRI:
            return f"<{self.value}>"
        if self.kind == BLANK:
            return f"_:{self.value}"
        text = '"' + "".join(escaped(c) for c in self.value) + '"'
        if self.lang:
            return f"{text}@{self.lang}"
        return text if self.datatype == XSD + "string" else f"{text}^^<{self.datatype}>"


ESCAPED = {"\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r", '"': '\\"', "\\": "\\\\"}


def escaped(character):
    """A character of a literal as Oxigraph's N-Triples writes it: a short escape where there is one, any other control
    character as \\u and four upper-case hexadecimal digits, and every other character as itself."""
    if character in ESCAPED:
        return ESCAPED[character]
    return f"\\u{ord(character):04X}" if ord(character) < 0x20 or ord(character) == 0x7F else character


def read_as_text(condition):
    """How an ORDER BY condition reads its variable where it orders by its STR: the position its text is taken from,
    the length taken, None for the rest, and whether an unbound value reads as "", as in
    DESC(COALESCE(SUBSTR(STR(?a), 1, 10), "")); None where it orders the term itself."""
    if not re.search(r"\bSTR\s*\(\s*\?\w+\s*\)", condition):
        return None
    cut = re.search(r"SUBSTR\s*\(\s*STR\s*\(\s*\?\w+\s*\)\s*,\s*(\d+)(?:\s*,\s*(\d+))?\s*\)", condition)
    return (int(cut[1]) if cut else 1, int(cut[2]) if cut and cut[2] else None,
            re.search(r',\s*""\s*\)', condition) is not None)


def as_text(term, read):
    """The value a condition reading its variable as text, as read_as_text gives it, orders the term by."""
    start, length, unbound_empty = read
    text = None if term is None or term.kind == BLANK else term.value
    if text is not None:
        text = text[start - 1:None if length is None else start - 1 + length]
    return "" if text is None and unbound_empty else text


FIRST_BOUND = re.compile(r"COALESCE\s*\(\s*(\?\w+(?:\s*,\s*\?\w+)*)\s*\)")


def final_order(text, names):
    """The keys the query's rows are ordered by, after its last brace, one for each condition of its ORDER BY, each the
    columns whose first bound value it orders by and how it reads that, as read_as_text gives: a condition is a
    projected variable, or a COALESCE of projected variables, alone or in an expression of it and of no other variable,
    such as DESC(COALESCE(STR(?a), "")) or COALESCE(SUBSTR(STR(COALESCE(?a, ?b)), 1, 10), ""). None when the query has
    no ORDER BY there; a condition that is not one of these is a ValueError naming it, never a key left out."""
    tail = text[text.rfind("}"):]
    clause = re.search(r"ORDER\s+BY\s", tail)
    if not clause:
        return None
    rest, keys = tail[clause.end():].strip(), []
    while rest:
        variable = re.match(r"\?(\w+)", rest)
        if variable:
            condition = variable.group(0)
        else:
            call = re.match(r"\w+\s*\(", rest)
            if not call:
                raise ValueError(f"no key can be read from the ORDER BY condition {rest.split()[0]}")
            depth, at = 0, call.end() - 1
            for at in range(call.end() - 1, len(rest)):
                depth += {"(": 1, ")": -1}.get(rest[at], 0)
                if depth == 0:
                    break
            condition = rest[:at + 1]
        coalesced = FIRST_BOUND.search(condition)
        shape = FIRST_BOUND.sub("?_", condition, count=1) if coalesced else condition
        others = set(re.findall(r"\?(\w+)", re.sub(r'"[^"]*"', "", shape)))
        found = re.findall(r"\w+", coalesced[1]) if coalesced else sorted(others)
        if others != ({"_"} if coalesced else set(found)) or len(others) != 1 or not set(found) <= set(names):
            raise ValueError(f"no key can be read from the ORDER BY condition {condition}")
        keys.append((tuple(names.index(each) for each in found), read_as_text(shape)))
        rest = rest[len(condition):].strip()
    return keys


def tied(left, right):
    """Whether an ORDER BY may put two terms either way round: one term, two blank nodes, or two literals SPARQL's `<`
    does not order, such as a value with no zone and one with a zone within fourteen hours of it, whose order is the
    engine's own."""
    if left == right:
        return True
    if left is None or right is None or left.kind != right.kind or left.kind == IRI:
        return False
    if left.kind == BLANK:
        return True
    one, other = (Literal(term.value, lang=term.lang, datatype=None if term.lang else term.datatype)
                  for term in (left, right))
    try:
        return not (one < other or other < one)
    except TypeError:
        return True


def ordered(one, other, keys):
    """Whether an ORDER BY of the keys puts the two rows one way round: the first key whose value differs, a text a
    condition reads or else the term, holds two texts, or two terms SPARQL's `<` orders."""
    for columns, read in keys:
        left, right = (next((row[column] for column in columns if row[column] is not None), None) for row in (one, other))
        if read is not None:
            if as_text(left, read) != as_text(right, read):
                return True
        elif left != right:
            return not tied(left, right)
    return False


def runs(found, keys):
    """The lengths of the rows' runs, in their order: a run ends where the ORDER BY's keys put a row and the next one
    way round."""
    lengths = [1] if found else []
    for one, other in zip(found, found[1:]):
        if ordered(one, other, keys):
            lengths.append(1)
        else:
            lengths[-1] += 1
    return lengths


def shown(names, found):
    return " ".join(f"?{name}={value}" for name, value in zip(names, found) if value is not None)


def written(found):
    return [str(value) if value is not None else "" for value in found]


def compared(names, wanted, found, keys):
    """Why rows found are not the rows wanted, as lines, or none when they are: as multisets, and, given the key columns
    of an ORDER BY, as the same runs of rows those keys order, in the same order, the rows of a run being a multiset;
    so where SPARQL leaves two rows' order to the engine, as it does for rows the keys tie, either order passes."""
    lacking, extra = Counter(wanted) - Counter(found), Counter(found) - Counter(wanted)
    lines = [*(f"missing: {shown(names, r)}" for r in sorted(lacking.elements(), key=written)),
             *(f"unexpected: {shown(names, r)}" for r in sorted(extra.elements(), key=written))]
    if lines or keys is None:
        return lines
    at = 0
    for length in runs(wanted, keys):
        run = wanted[at:at + length]
        if Counter(run) != Counter(found[at:at + length]):
            wrong = next((i for i in range(at, at + length) if found[i] not in run), at)
            return [f"the same rows in another order, from row {wrong + 1}: expected "
                    f"{' or '.join(shown(names, r) for r in run)}, found {shown(names, found[wrong])}"]
        at += length
    return lines
