# Contributing to cascade-vocabulary

[`PRINCIPLES.md`](PRINCIPLES.md) says what a design here is judged by, and [`CLAUDE.md`](CLAUDE.md) lists the few rules
no check catches. Read both before you propose a new term, query or fixture.

Report a security problem privately, by email to contact@cascadeprotocol.org, never in a public issue.

## Checking a `.sql`

A `.sql` is compared with its `.rq` by the reference runtime, not by these tests. To check one while you write it, run
this in a [cascade-runtime-js](https://github.com/the-cascade-protocol/cascade-runtime-js) checkout with this repository
cloned beside it, after its `npm ci` (about 1 second for one fixture, 4 for one query), naming a fixture or a `.sql` path
from the root of this repository. Build, then run the built command, which takes a path with spaces on every system
(`npm run conformance -- --sql-only <fixture name>` does both steps, but cmd on Windows breaks a path with spaces):

```sh
npx tsc -b packages/runtime packages/cascade-runtime
node packages/runtime/dist/src/node/cli.js conformance --sql-only "queries/questions/pod/How many judgments count.sql"
```

## Commits and pull requests

Put a closing keyword (`closes`, `fixes`, `resolves`) only before an issue the pull request finishes: GitHub closes it
whatever the rest of the sentence says.

## Licence

Contributions are under the licences the repository states: Apache-2.0, and CC-BY-4.0 for the clinical terms adapted
from the Cascade Protocol specification (see [`NOTICE`](NOTICE)).
