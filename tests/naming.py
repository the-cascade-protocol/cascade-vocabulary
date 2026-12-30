"""The reference implementation of every naming rule, one function per rule term; the vectors
under tests/vectors/naming/ are what every other implementation reproduces."""

import base64
import hashlib
import ipaddress
import re
import struct
from dataclasses import dataclass

from pyoxigraph import BlankNode, CanonicalizationAlgorithm, Dataset, NamedNode, Quad, RdfFormat, Triple, parse

CASCADE = "https://ns.cascadeprotocol.org/cascade#"
NAMESPACE = "90c60849-c5ef-4ca6-bfb8-8662bd07d2b5"
PROV = "http://www.w3.org/ns/prov#"
XSD_STRING = "http://www.w3.org/2001/XMLSchema#string"

RULES = {local: CASCADE + local for local in (
    "RecordFromServerNamingRule", "RecordFromDocumentNamingRule", "RecordFromCcdaNamingRule",
    "RecordFromCcdaWithoutIdNamingRule", "ContainedRecordNamingRule", "EnteredRecordNamingRule", "VersionNamingRule", "RevisionNamingRule",
    "DocumentNamingRule", "FindingNamingRule", "TableRowNamingRule", "TableVersionNamingRule",
    "SnapshotNamingRule", "ServerNamingRule", "OrganizationNamingRule", "PractitionerNamingRule", "MatcherJudgmentNamingRule",
    "MatcherJudgmentAssertionNamingRule", "ReleaseRetractionNamingRule", "WriteAuditRecordNamingRule",
    "NestedNodeNamingRule")}

THIS_VERSION = NamedNode("urn:cascade:this-version")


def escaped(text):
    return text.replace("%", "%25").replace("|", "%7C")


def counted(items):
    """A list as name inputs: its count, then its distinct items in code point order."""
    distinct = sorted(set(items))
    return [str(len(distinct)), *distinct]


def v8_name(rule, inputs):
    """RFC 9562 §5.8: the first 128 bits of SHA-256 over the namespace, the rule's IRI and the inputs, each escaped and
    joined by |, with the version bits 1000 and the variant bits 10."""
    text = "|".join(escaped(part) for part in (NAMESPACE, RULES[rule], *inputs))
    octets = bytearray(hashlib.sha256(text.encode("utf-8")).digest()[:16])
    octets[6] = (octets[6] & 0x0F) | 0x80
    octets[8] = (octets[8] & 0x3F) | 0x80
    hexed = octets.hex()
    return f"urn:uuid:{hexed[:8]}-{hexed[8:12]}-{hexed[12:16]}-{hexed[16:20]}-{hexed[20:]}"


def ni_name(octets):
    """RFC 6920: SHA-256 of the octets in unpadded base64url."""
    return "ni:///sha-256;" + base64.urlsafe_b64encode(hashlib.sha256(octets).digest()).decode("ascii").rstrip("=")


QUERY_TOKEN = re.compile(
    r'("""|' + r"''')(?:\\.|(?!\1).)*(?:\1|\Z)"
    + r'|(["' + r"'])(?:\\.|(?!\2).)*(?:\2|\Z)"
    + r'|<[^\x00-\x20<>"{}|^`\\]*>'
    + r"|\\."
    + r"|(?P<gap>(?:[ \t\r\n]|#[^\r\n]*)+)"
    + r"|.", re.DOTALL)


def cleaned_query(text):
    """N5: the query's text with each run of white space and comments one space and none at either end; strings, IRIs
    and a backslash with the character after it copied as they are."""
    tokens = list(QUERY_TOKEN.finditer(text))
    if tokens and tokens[-1]["gap"]:
        tokens.pop()
    if tokens and tokens[0]["gap"]:
        tokens.pop(0)
    return "".join(" " if token["gap"] else token[0] for token in tokens)


def query_fingerprint(octets):
    """N5: a rule list row's cascade:queryHash, the ni name of its query's cleaned text."""
    return ni_name(cleaned_query(octets.decode("utf-8")).encode("utf-8"))


UNRESERVED = re.compile(r"[A-Za-z0-9\-._~]")
DEFAULT_PORTS = {"http": "80", "https": "443"}


def _percent_normalised(text, lower=False):
    """Every percent-encoded unreserved character decoded and every other encoding's hex digits in upper case; with
    lower, every other character in lower case too, an encoding's hex digits kept upper (RFC 3986 §6.2.2.1)."""
    def one(piece):
        if not re.fullmatch(r"%[0-9A-Fa-f]{2}", piece):
            return piece.lower() if lower else piece
        character = chr(int(piece[1:], 16))
        if UNRESERVED.fullmatch(character):
            return character.lower() if lower else character
        return piece.upper()

    return "".join(one(piece) for piece in re.split(r"(%[0-9A-Fa-f]{2})", text))


def _without_dot_segments(path):
    """RFC 3986 §5.2.4."""
    output = []
    while path:
        if path.startswith("../"):
            path = path[3:]
        elif path.startswith("./"):
            path = path[2:]
        elif path.startswith("/./"):
            path = path[2:]
        elif path == "/.":
            path = "/"
        elif path.startswith("/../"):
            path = path[3:]
            output = output[:-1]
        elif path == "/..":
            path = "/"
            output = output[:-1]
        elif path in (".", ".."):
            path = ""
        else:
            start = 1 if path.startswith("/") else 0
            end = path.find("/", start)
            end = len(path) if end == -1 else end
            output.append(path[:end])
            path = path[end:]
    return "".join(output)


HOST_NAME = re.compile(r"(?:[A-Za-z0-9\-._~!$&'()*+,;=]|%[0-9A-Fa-f]{2})+")
IP_FUTURE = re.compile(r"[vV][0-9A-Fa-f]+\.[A-Za-z0-9\-._~!$&'()*+,;=:]+")


def _host(text):
    """RFC 3986 §3.2.2: a reg-name of ASCII characters and percent-encodings, or an IP-literal in brackets holding an
    IPv6 address or an IPvFuture, with no zone id. Returns it normalised."""
    if not text.isascii():
        raise ValueError("a base URL whose host is not ASCII names nothing: a source sends an IDN punycoded")
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1]
        if IP_FUTURE.fullmatch(inner):
            return f"[{inner.lower()}]"
        if "%" not in inner:
            try:
                ipaddress.IPv6Address(inner)
            except ValueError:
                pass
            else:
                return f"[{inner.lower()}]"
        raise ValueError("a base URL whose bracketed host is not an IPv6 address or an IPvFuture names nothing")
    if "[" in text or "]" in text:
        raise ValueError("a base URL whose host has a bracket that is not an IP-literal's names nothing")
    if not HOST_NAME.fullmatch(text):
        raise ValueError("a base URL whose host is not a reg-name names nothing")
    return _percent_normalised(text, lower=True)


def normalised_base_url(url):
    """RFC 3986 §6.2.2 and §6.2.3: scheme and host in lower case, percent-encodings in upper case and unreserved
    characters decoded, dot segments removed, the scheme's default port dropped; then every trailing / removed. Refused
    with ValueError, never echoing the URL: userinfo, since a credential is never a name input; a control character or
    space, which a URL parser would otherwise drop; a query or a fragment, even an empty one, since a server's base has
    neither and a credential must never be a name input; no scheme or no host; a host that is not a reg-name of ASCII
    characters and percent-encodings or a bracketed IPv6 address or IPvFuture; a port that is not ASCII digits or is
    above 65535. A port is read as an integer, so its leading zeros are dropped."""
    if re.search(r"[\x00-\x20\x7f]", url):
        raise ValueError("a base URL holding a control character or space names nothing")
    if re.search(r"[?#]", url):
        raise ValueError("a base URL carrying a query or a fragment names nothing")
    parts = re.fullmatch(r"([A-Za-z][A-Za-z0-9+.\-]*):(?://([^/]*))?(.*)", url, re.DOTALL)
    if parts is None or parts[2] is None:
        raise ValueError("a base URL with no scheme or no host names nothing")
    scheme, authority, path = parts[1].lower(), parts[2], parts[3]
    if "@" in authority:
        raise ValueError("a base URL carrying userinfo names nothing")
    if authority.startswith("["):
        close = authority.find("]") + 1
        host, rest = (authority[:close], authority[close:]) if close else (authority, "")
        if rest and not rest.startswith(":"):
            raise ValueError("a base URL whose bracketed host is not followed by a port names nothing")
        port = rest[1:]
    else:
        host, _, port = authority.partition(":")
    if not host:
        raise ValueError("a base URL with no scheme or no host names nothing")
    if not re.fullmatch(r"[0-9]*", port):
        raise ValueError("a base URL whose port is not ASCII digits names nothing")
    if port:
        port = port.lstrip("0") or "0"
        if len(port) > 5 or int(port) > 65535:
            raise ValueError("a base URL whose port is above 65535 names nothing")
    host = _host(host)
    netloc = host if port in ("", DEFAULT_PORTS.get(scheme)) else f"{host}:{port}"
    return f"{scheme}://{netloc}{_without_dot_segments(_percent_normalised(path)).rstrip('/')}"


def encoded_for_uri(text):
    """SPARQL's ENCODE_FOR_URI: every character but A-Z a-z 0-9 - _ . ~ as % and two upper-case hex digits of its
    UTF-8."""
    return "".join(c if UNRESERVED.fullmatch(c) else "".join(f"%{b:02X}" for b in c.encode("utf-8")) for c in text)


def code_iri(stem, code):
    """A code joined to its system's stem."""
    return stem + encoded_for_uri(code)


def record_from_server_name(base_url, resource_type, resource_id):
    return v8_name("RecordFromServerNamingRule", [normalised_base_url(base_url), resource_type, resource_id])


def record_from_document_name(document, selector_value):
    return v8_name("RecordFromDocumentNamingRule", [document, selector_value])


def record_from_ccda_name(custodian, patient, entry):
    """Each of custodian, patient and entry is a CDA id's (root, extension), extension "" where the id has none."""
    return v8_name("RecordFromCcdaNamingRule", [*custodian, *patient, *entry])


def record_from_ccda_without_id_name(custodian, patient, record_class, key, members):
    """An entry with no id, named inside its custodian and patient scopes: its record class's IRI, its key
    fingerprint, and its members fingerprint where it has no key; "" for each it lacks."""
    return v8_name("RecordFromCcdaWithoutIdNamingRule", [*custodian, *patient, record_class, key, members])


def contained_record_name(container, container_source_version, contained_id):
    """container_source_version is the version id the source gives the container (FHIR meta.versionId); where it
    gives none, the container's meta.lastUpdated as written; where it gives neither, ""."""
    return v8_name("ContainedRecordNamingRule", [container, container_source_version, contained_id])


def entered_record_name(session, position):
    return v8_name("EnteredRecordNamingRule", [session, str(int(position))])


def server_name(base_url):
    return v8_name("ServerNamingRule", [normalised_base_url(base_url)])


def organization_from_server_name(base_url, organization_id):
    return v8_name("OrganizationNamingRule", [normalised_base_url(base_url), "Organization", organization_id])


def organization_from_identifier_name(system, value):
    """A document's business identifier for the organization, as its version's org:identifier literal states it:
    system is the literal's datatype IRI and value its lexical form."""
    return v8_name("OrganizationNamingRule", [system, value])


def practitioner_name(system, value):
    """A document's identifier for the practitioner, as its version's dct:identifier literal states it: system is the
    literal's datatype IRI and value its lexical form."""
    return v8_name("PractitionerNamingRule", [system, value])


def matcher_judgment_name(maker, matcher_rule, justification, members, used):
    return v8_name("MatcherJudgmentNamingRule", [maker, matcher_rule, justification, *counted(members), *counted(used)])


def matcher_judgment_assertion_name(rule_list_version, judgment):
    return v8_name("MatcherJudgmentAssertionNamingRule", [rule_list_version, judgment])


def release_retraction_name(release, assertion, matcher_rule):
    return v8_name("ReleaseRetractionNamingRule", [release, assertion, matcher_rule])


def write_audit_record_name(call_id, recorded, action, outcome, requesting_person, app, observer, request_body_digest):
    """Each as the record states it, recorded the lexical form of its time; "" for a call id or a requesting person it
    states none of."""
    return v8_name("WriteAuditRecordNamingRule",
                   [call_id, recorded, action, outcome, requesting_person, app, observer, request_body_digest])


def table_row_name(source, predicate, target, panel_sequence=None):
    extra = [] if panel_sequence is None else [str(int(panel_sequence))]
    return v8_name("TableRowNamingRule", [source, predicate, target, *extra])


MUHASH_MODULUS = 2 ** 3072 - 1103717
CHACHA20_CONSTANTS = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)


def _chacha20_block(key, counter):
    """RFC 8439 §2.3, its nonce zero: a block of the keystream Bitcoin Core's ChaCha20Aligned gives."""
    state = [*CHACHA20_CONSTANTS, *struct.unpack("<8I", key), counter, 0, 0, 0]
    x = state[:]

    def quarter(a, b, c, d):
        for p, q, r, shift in ((a, b, d, 16), (c, d, b, 12), (a, b, d, 8), (c, d, b, 7)):
            x[p] = (x[p] + x[q]) & 0xFFFFFFFF
            x[r] ^= x[p]
            x[r] = ((x[r] << shift) | (x[r] >> (32 - shift))) & 0xFFFFFFFF

    for _ in range(10):
        quarter(0, 4, 8, 12), quarter(1, 5, 9, 13), quarter(2, 6, 10, 14), quarter(3, 7, 11, 15)
        quarter(0, 5, 10, 15), quarter(1, 6, 11, 12), quarter(2, 7, 8, 13), quarter(3, 4, 9, 14)
    return struct.pack("<16I", *((a + b) & 0xFFFFFFFF for a, b in zip(x, state)))


def _num3072(member):
    """Bitcoin Core's MuHash3072::ToNum3072: the ChaCha20 keystream under the member's SHA-256, 384 bytes read
    little-endian."""
    key = hashlib.sha256(member).digest()
    return int.from_bytes(b"".join(_chacha20_block(key, counter) for counter in range(6)), "little")


def muhash3072(members):
    """Bitcoin Core's MuHash3072 over the byte strings, each inserted once: the SHA-256 of the product of their
    numbers modulo 2^3072 - 1103717, as 384 bytes little-endian. Bitcoin Core writes the digest byte-reversed."""
    product = 1
    for member in members:
        product = product * _num3072(member) % MUHASH_MODULUS
    return hashlib.sha256(product.to_bytes(384, "little")).digest()


def set_hash(files):
    """cascade:setHash: MuHash3072 over one member per file, its path relative to the pod in UTF-8, a 0x00 byte and
    the SHA-256 of its bytes, written as 64 lower-case hex digits. files: each path and the SHA-256 of its bytes."""
    return muhash3072(path.encode("utf-8") + b"\x00" + digest for path, digest in dict(files).items()).hex()


def act_description_name(triples):
    """The act's description, every triple of its file but the snapshot's, named as cascade:VersionNamingRule names a
    version but with its blank nodes labelled by RDFC-1.0."""
    dataset = Dataset(Quad(t.subject, t.predicate, t.object) for t in triples)
    dataset.canonicalize(CanonicalizationAlgorithm.RDFC_1_0)
    term = lambda t: f"_:{t.value}" if isinstance(t, BlankNode) else canonical(t)  # noqa: E731
    return ni_name("".join(sorted({f"{term(q.subject)} {term(q.predicate)} {term(q.object)} .\n"
                                   for q in dataset})).encode("utf-8"))


def snapshot_name(act, description, first_parent, merged_parents, set_hash):
    """The snapshot of one act; description is act_description_name's; first_parent is None on a writer's first."""
    return v8_name("SnapshotNamingRule", [act, description, *counted([] if first_parent is None else [first_parent]),
                                          *counted(merged_parents), set_hash])


def named(rule, inputs):
    """A rule's name from its inputs as a vector's bridge:nameInputs lists them: strings in the rule's order, a list
    input as a list."""
    one_of = {
        "RecordFromServerNamingRule": lambda: record_from_server_name(*inputs),
        "RecordFromDocumentNamingRule": lambda: record_from_document_name(*inputs),
        "RecordFromCcdaNamingRule": lambda: record_from_ccda_name(inputs[0:2], inputs[2:4], inputs[4:6]),
        "RecordFromCcdaWithoutIdNamingRule": lambda: record_from_ccda_without_id_name(inputs[0:2], inputs[2:4],
                                                                                      *inputs[4:]),
        "ContainedRecordNamingRule": lambda: contained_record_name(*inputs),
        "EnteredRecordNamingRule": lambda: entered_record_name(*inputs),
        "ServerNamingRule": lambda: server_name(*inputs),
        "OrganizationNamingRule": lambda: (organization_from_server_name(inputs[0], inputs[2]) if len(inputs) == 3
                                           else organization_from_identifier_name(*inputs)),
        "PractitionerNamingRule": lambda: practitioner_name(*inputs),
        "MatcherJudgmentNamingRule": lambda: matcher_judgment_name(*inputs),
        "MatcherJudgmentAssertionNamingRule": lambda: matcher_judgment_assertion_name(*inputs),
        "ReleaseRetractionNamingRule": lambda: release_retraction_name(*inputs),
        "WriteAuditRecordNamingRule": lambda: write_audit_record_name(*inputs),
        "TableRowNamingRule": lambda: table_row_name(*inputs),
        "SnapshotNamingRule": lambda: snapshot_name(inputs[0], inputs[1], *(inputs[2] or [None]), inputs[3], inputs[4]),
    }
    return one_of[rule]()


ECHAR = {"\\": "\\\\", '"': '\\"', "\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r"}


def canonical(term):
    """A pyoxigraph term as RDFC-1.0's canonical N-Quads write it, for a graph with no blank node; Oxigraph holds a language tag
    in lower case, since BCP 47 tags are case-insensitive."""
    if isinstance(term, BlankNode):
        raise ValueError("a content name is never taken over a blank node")
    if isinstance(term, NamedNode):
        return f"<{term.value}>"
    text = "".join(ECHAR.get(c) or (f"\\u{ord(c):04X}" if c < " " or c == "\x7f" else c) for c in term.value)
    if term.language:
        return f'"{text}"@{term.language}'
    if term.datatype.value != XSD_STRING:
        return f'"{text}"^^<{term.datatype.value}>'
    return f'"{text}"'


FORMATS = {"nt": RdfFormat.N_TRIPLES, "turtle": RdfFormat.TURTLE}


def content(text, format="nt"):
    """The triples of an N-Triples or Turtle text as Oxigraph parses them, every literal's lexical form as written:
    rdflib rewrites Turtle's 007, +5, .5 and -0 even with its literal normalisation off, and RDFC-1.0 hashes the form
    written."""
    return {Triple(quad.subject, quad.predicate, quad.object)
            for quad in parse(text.encode("utf-8"), format=FORMATS[format])}


def canonical_nquads(triples):
    """RDFC-1.0 of a graph with no blank node: its N-Quads lines, each once, in code point order."""
    return "".join(sorted({f"{canonical(t.subject)} {canonical(t.predicate)} {canonical(t.object)} .\n"
                           for t in triples}))


def content_name(triples):
    return ni_name(canonical_nquads(triples).encode("utf-8"))


def version_name(triples):
    """triples: the version's, its subject urn:cascade:this-version, prov:specializationOf its record among them."""
    return content_name(triples)


@dataclass(frozen=True)
class At:
    """A node's place in the thing being written: "" is the node itself and each step down adds "-" and the step's
    name, so -dosage-dose-quantity-Lm4c0V9QetB1xZ8s is a node two steps below."""
    path: str


PADDED_DATE_TIME = CASCADE + "paddedDateTime"
PADDED_DATE_TIME_PROPERTY = CASCADE + "paddedDateTimeProperty"
VALUE_ABSENT_FOR_REASON = CASCADE + "valueAbsentForReason"
ABSENT_VALUE_PROPERTY = CASCADE + "absentValueProperty"
NODE_HASH_LENGTH = 16


def local_name(iri):
    return re.sub(r"^.*[#/]", "", iri)


def kebab(local):
    """A link's local name in kebab case: a hyphen before each letter A to Z but a first one, every letter A to Z in
    lower case. A letter outside A to Z (É, Σ) stays as it is."""
    return re.sub(r"[A-Z]", lambda letter: letter.group().lower(), re.sub(r"(?<=.)([A-Z])", r"-\1", local))


def _written(term, frame):
    if isinstance(term, At):
        return f"<urn:cascade:this-node{term.path}>" if frame == "node" else f"<{THIS_VERSION.value}#{term.path[1:]}>"
    return canonical(term)


def _lines(rows, frame):
    return sorted({f"{_written(s, frame)} {_written(p, frame)} {_written(o, frame)} .\n" for s, p, o in rows})


def node_hash(rows):
    """The first 16 characters of the unpadded base64url SHA-256 of a node's rows, the node written
    urn:cascade:this-node and each node under it by its path from there, one N-Triples line each, in code point order."""
    text = "".join(_lines(rows, "node")).encode("utf-8")
    return base64.urlsafe_b64encode(hashlib.sha256(text).digest()).decode("ascii").rstrip("=")[:NODE_HASH_LENGTH]


def named_nodes(triples):
    """cascade:NestedNodeNamingRule: the triples of a version whose nodes are blank nodes, the version written
    urn:cascade:this-version, with each node given its name. A node's step is padded- or absent- and the local name of
    the property it stands for (a padded time, a value absent for a reason), else its link's local name in kebab case,
    a hyphen and the node's hash; its name is the version's IRI, #, and the steps from the version, a hyphen between
    each. Children are named first. Two siblings that hash alike get one name, so their rows are written once."""
    by_subject, parent, blanks = {}, {}, set()
    for triple in triples:
        by_subject.setdefault(triple.subject, []).append(triple)
        if isinstance(triple.subject, BlankNode):
            blanks.add(triple.subject)
        if isinstance(triple.object, BlankNode):
            if triple.object in parent:
                raise ValueError("a blank node linked from two places: no two parents share a node")
            if triple.subject != THIS_VERSION and not isinstance(triple.subject, BlankNode):
                raise ValueError("a node is linked from the version or from another node")
            parent[triple.object] = triple.subject
    reached = set()

    def gather(subject, written):
        """The rows of one subject, written as `written`, with the rows of each node under it, each of those moved down
        by its step; two siblings of one name are one, and are refused if they differ."""
        rows, children = [], {}
        for triple in by_subject.get(subject, ()):
            if isinstance(triple.object, BlankNode):
                step, below = settle(triple.object, triple.predicate)
                if step in children and _lines(children[step], "node") != _lines(below, "node"):
                    raise ValueError("two nodes of one name that differ")
                children[step] = below
                rows.append((written, triple.predicate, At("-" + step)))
            else:
                rows.append((written, triple.predicate, triple.object))
        for step, below in children.items():
            rows += [tuple(At(f"-{step}{term.path}") if isinstance(term, At) else term for term in row) for row in below]
        return rows

    def settle(node, link):
        """The node's step and its rows, itself written At("") and each node under it by its path."""
        reached.add(node)
        rows = gather(node, At(""))
        if link.value in (PADDED_DATE_TIME, VALUE_ABSENT_FOR_REASON):
            padded = link.value == PADDED_DATE_TIME
            props = [t.object for t in by_subject.get(node, ())
                     if t.predicate.value == (PADDED_DATE_TIME_PROPERTY if padded else ABSENT_VALUE_PROPERTY)]
            if len(props) != 1 or not isinstance(props[0], NamedNode):
                raise ValueError("a padded time or an absent value that names no one property has no name")
            return ("padded-" if padded else "absent-") + local_name(props[0].value), rows
        return f"{kebab(local_name(link.value))}-{node_hash(rows)}", rows

    rows = []
    for subject in {t.subject for t in triples if not isinstance(t.subject, BlankNode)}:
        rows += gather(subject, subject)
    if blanks - reached:
        raise ValueError("a node that no version links")
    named = lambda term: NamedNode(f"{THIS_VERSION.value}#{term.path[1:]}") if isinstance(term, At) else term  # noqa: E731
    return {Triple(*(named(term) for term in row)) for row in rows}


def document_name(octets):
    return ni_name(octets)


def table_version_name(series, revises, rows):
    """rows: the version's row triples as content() gives them."""
    triples = {Triple(THIS_VERSION, NamedNode(PROV + "specializationOf"), NamedNode(series)), *rows}
    if revises is not None:
        triples.add(Triple(THIS_VERSION, NamedNode(PROV + "wasRevisionOf"), NamedNode(revises)))
    return content_name(triples)
