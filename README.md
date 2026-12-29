# cascade-vocabulary

The contract a Cascade pod is built and read by. It holds no code that builds a pod, and nothing generated.
[`ro-crate-metadata.json`](ro-crate-metadata.json) has an entry for a file a runtime finds by its role and for a file copied from elsewhere, with its source and licence; no other file is
listed. The package a runtime loads:

- [`ontologies/`](ontologies): the terms and shapes a
  [Cascade Bridge Adapter](https://github.com/the-cascade-protocol/cascade-bridge-spec)'s output and a pod are read against, every
  one in the namespace `https://ns.cascadeprotocol.org/cascade#`: [`cascade.ttl`](ontologies/cascade.ttl) and
  [`cascade.shapes.ttl`](ontologies/cascade.shapes.ttl), under `Apache-2.0 AND CC-BY-4.0`, as [`NOTICE`](NOTICE)
  says. Each term in the namespace says what it is in its `rdfs:comment`; a term copied from another vocabulary
  carries its `dct:source` and `dct:license`. An adapter is the converter that turns a source's files, such as FHIR or
  C-CDA, into a pod's records, and the adapters read these two files by their paths.
- [`maps/`](maps): the vocabulary's maps a builder applies to a publisher's release to fill a table.
  [`lab-headings.ttl`](maps/lab-headings.ttl) gives a LOINC code its heading of `cascade:LabResultHeadings` from the
  code's CLASS, COMPONENT and SYSTEM in the LOINC Table; it holds LOINC content, as [`NOTICE`](NOTICE) says.
- [`api/`](api): one JSON Schema (draft 2020-12) for each call that writes, `enter`, `judge`, `annotate` and
  `retract`, what its body takes and what it answers, each key naming the property it fills; `judge` has one arm per
  verdict. Each call that reads has one too, its request and its answer, with four keywords that
  [`reads.schema.json`](api/reads.schema.json) explains: `x-cascade-reads` (a query's columns against the keys they
  fill), `x-cascade-runtime-adds` (the keys the runtime adds), `x-cascade-default-fields` (what an entry of a kind
  holds unasked) and `x-cascade-class` (the class whose `cascade:refKind` is the arm's word). [`version.json`](api/version.json) holds the API's one version number.
- [`queries/`](queries): readable SPARQL over a pod's files. [`reads/`](queries/reads) asks what a runtime's calls
  answer (the entries, one entry, a record, counts, what waits on review, an import and what it did not carry, whom
  the pod is about, every act in order), each tested on fixtures; a runtime's answers are checked against them.
  The calls that write, what each takes, answers and refuses, are rules in
  [`runtime/writes.feature`](runtime/writes.feature), each body an example gives under its person's
  `scripted-input/<person>/writes/`.
  [`derivations/`](queries/derivations) works out what the reads rest on, such as each record's current version and
  which records make one entry; [`lenses/`](queries/lenses) says which judgments count, [`matcher/`](queries/matcher) holds the matcher's comparisons and [`tables/`](queries/tables) reads the
  reference tables. A runtime serves an app from its own store, not by running these: they explain how the records,
  revisions, versions, documents and judgments fit together, and they are what its answers are held to.
- [`runtime/`](runtime): what a runtime does when something arrives, as numbered rules in Gherkin feature files, each
  with the examples that show it; [`runtime/steps.md`](runtime/steps.md) lists the steps they are written in, and
  [`runtime/rules.md`](runtime/rules.md) says how a runtime runs them.
- [`runtime/pod-layout.ttl`](runtime/pod-layout.ttl): where a pod files each kind of thing, as RDF.
- [`runtime/rule-list/`](runtime/rule-list): the matcher's rule list an app uses, apart from every table. The table
  kinds its rules read, each kind's row shape and the code systems' IRI forms are in `cascade.ttl` and
  `cascade.shapes.ttl`.
- [`conformance/`](conformance): the conformance kits, the scenarios every runtime must pass, one folder each: a story's feature file, its scripted input and its right answers ([`the-kit.feature`](runtime/the-kit.feature)).
- [`people/`](people): the hand-written test people, each the one place their name, birth date and gender are written,
  with what each hospital holds of them.

Beside them, [`tests/fixtures/`](tests/fixtures) holds the small hand-made pods each query is tested on, and
[`PRINCIPLES.md`](PRINCIPLES.md) says what a design here is judged by.

## Docs

- [The Cascade hub](https://reference.cascadeprotocol.org/): where to go for each thing, and every repository.
