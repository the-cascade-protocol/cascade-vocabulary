# cascade-vocabulary

The contract a Cascade pod is built and read by. It holds no code that builds a pod, and nothing generated.
[`ro-crate-metadata.json`](ro-crate-metadata.json) has an entry for a file a runtime finds by its role (a derivation's
position, a question's columns) and for a file copied from elsewhere, with its source and licence; no other file is
listed. The package a runtime loads:

- [`ontologies/`](ontologies): the terms and shapes a
  [Cascade Bridge Adapter](https://github.com/the-cascade-protocol/cascade-bridge-spec)'s output and a pod are read against, every
  one in the namespace `https://ns.cascadeprotocol.org/cascade#`: [`cascade.ttl`](ontologies/cascade.ttl) and
  [`cascade.shapes.ttl`](ontologies/cascade.shapes.ttl), under `Apache-2.0 AND CC-BY-4.0`, as [`NOTICE`](NOTICE)
  says. Each term in the namespace says what it is in its `rdfs:comment`; a term copied from another vocabulary
  carries its `dct:source` and `dct:license`. An adapter is the converter that turns a source's files, such as FHIR or
  C-CDA, into a pod's records, and the adapters read these two files by their paths.
- [`queries/`](queries): the standard queries over a pod: the derivations and lenses, the views and
  labels, the matcher's comparisons, and the questions. Beside a query a runtime answers from SQLite is a `.sql` that
  gives its rows, over the tables [`statements.sql`](queries/statements.sql) makes, calling the functions
  [`sql-functions.json`](queries/sql-functions.json) gives the vectors of.
- [`runtime/`](runtime): what a runtime does when something arrives, as numbered rules in Gherkin feature files, each
  with the examples that show it; [`runtime/steps.md`](runtime/steps.md) lists the steps they are written in, and
  [`runtime/rules.md`](runtime/rules.md) says how a runtime runs them.
- [`runtime/pod-layout.ttl`](runtime/pod-layout.ttl): where a pod files each kind of thing, as RDF.
- [`runtime/rule-list/`](runtime/rule-list): the matcher's rule list an app uses, apart from every table. The table
  kinds its rules read, each kind's row shape and the code systems' IRI forms are in `cascade.ttl` and
  `cascade.shapes.ttl`.
- [`conformance/`](conformance): the conformance kits, the scenarios every runtime must pass, one folder each: a story's feature file, its scripted input and its right answers ([`the-kit.feature`](runtime/the-kit.feature)).
- [`people/`](people): the hand-written test people, each the one place their name, birth date and gender are written,
  with what each hospital holds of them, checked to agree.

Beside them, [`tests/fixtures/`](tests/fixtures) holds the small hand-made pods each query is tested on, and
[`PRINCIPLES.md`](PRINCIPLES.md) says what a design here is judged by.

## Docs

- [The Cascade hub](https://reference.cascadeprotocol.org/): where to go for each thing, and every repository.
- [Term reference](https://reference.cascadeprotocol.org/terms/): every term the vocabulary defines or copies.
- [The rules](https://reference.cascadeprotocol.org/spec/): the rules, feature by feature.
- [Latest conformance run](https://reference.cascadeprotocol.org/conformance/): the reference runtime's result for every example of the features and conformance kits.
- [Unit-test reports](https://reference.cascadeprotocol.org/conformance/tests/cascade-vocabulary/): each case of the vocabulary's tests, with its result, from the newest run on main; [the runtime's](https://reference.cascadeprotocol.org/conformance/tests/cascade-runtime-js/) are beside it.

## How a runtime proves it conforms

It runs every example of the feature files, the rules' and each kit's, and the checks [the conformance kit](runtime/the-kit.feature) names, and reports each in EARL.

The reference runtime is [cascade-runtime-js](https://github.com/the-cascade-protocol/cascade-runtime-js). From a clone of
`cascade-runtime-js`, with this repository cloned beside it, see it build Alex's pod and the site that documents it:

```sh
npm install
npm run build:example alex-rivera
```

## Trying a change against the runtime

Every pull request here, and a nightly run, runs the reference runtime over this checkout (the `compatibility` check). A change the runtime must follow is a pair of pull requests, here and in cascade-runtime-js, each naming the other on a `Depends-On:` line; the rules are cascade-bridge-spec's [`compatibility.md`](https://github.com/the-cascade-protocol/cascade-bridge-spec/blob/main/compatibility.md).

Locally, with cascade-runtime-js cloned beside this checkout, the runtime reads this checkout as it is on disk:

```sh
npm run conformance -- --report earl.nt   # in cascade-runtime-js
```

## Red-main alerts

The [`red-main` workflow](.github/workflows/red-main.yml) keeps one issue labelled `red-main` open in each `the-cascade-protocol/cascade-*` repository for each workflow whose latest run on `main` failed, and closes it once that workflow is green again. It needs the secret `RED_MAIN_TOKEN`, a fine-grained token on those repositories with Issues read and write, Actions read and Metadata read. When one opens, fix the cause or comment the issue that tracks it; do not close it by hand.

## The vocabulary's own tests

```sh
python3 -m pip install -r requirements.txt
python3 -m pytest -n auto --dist loadgroup
```

[`CONTRIBUTING.md`](CONTRIBUTING.md) says what to run while you work. A run prints its seed: pass it back with `-p randomly --randomly-seed=N`.
