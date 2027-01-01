# Steps

Every step a runtime implements to run the feature files: [the rules](.) under `runtime/` and each kit under
[`conformance/`](../conformance). A feature file uses no step this document does not list, and a runtime implements each
once. Phrases are written as [Cucumber Expressions](https://github.com/cucumber/cucumber-expressions): `{...}` is one of
the parameters below, `(s)` is optional text and `a/b` is either word.

## How an example runs

An example's `Given` and `When` steps happen in order, its `Background`'s first, to a pod that the first of them
creates. Its `Then` steps read the pod as it stood after the last of them, under the `everyday` lens, unless a step
reads it at another point.

**Writers.** The pod has one writer, the first, until `a second writer of the pod` starts another. Each `Given` and
`When` step is taken by one writer: the first until a step names another, and then the writer the last such step
named. A `Then` reads the pod as the writer that took the step read at holds it.

A `Given` or `When` step may end with a label in parentheses, `(E13)`, which names it. Otherwise a step is named by the
name it quotes: an import or a look by its export's, its download's or its pull's, a download's extension kept, a connect by its
folder's, an entry, a judgment, a note, a message, a proposal or a write by its file's, an open by its tables folder's. The pod's creation, a reference
version's arrival, a matcher run and a recheck are named `pod`, `reference`, `matcher` and `recheck`, a second
writer's start `writer`, a writer's receiving of files `sync` and a step saying who runs the pod `runs`. Two steps of one example never share a name: where
they would, the later is labelled. A name is letters, digits, `-`, `_` and `.`, so that `urn:cascade:step:NAME` below
is an IRI.

**The dataset a `Then` reads** is the one each step has always been read against. Each file of the pod is a named
graph, named by the pod's address plus its path. The lens's derived state is the graph `urn:cascade:derived:<lens>`,
and the type index and `manifest.ttl` are graphs too. The pod holds no view and no label (A15): under the everyday lens
the steps that read entries, an entry's fields, why a record is in no entry and the review read them from the
runtime's derived state as its calls give them, under the lens read at. The
pod's layout, [`pod-layout.ttl`](pod-layout.ttl) read with the pod's address as its base, is the graph
`urn:cascade:pod-layout`. The default graph is the union of all of these. One more graph, `urn:cascade:steps`, outside
the default graph, lists what each step wrote, up to the one read at: `<urn:cascade:step:NAME> prov:generated <file>`,
each file new to the pod, `attachments/` included. A file that arrived from another writer is listed under the step
that wrote it there, never under the step that received it.

The dataset also holds the story's tables. At a read point, the version of each series current then (the tables of the
last `open` step that was not refused, from that step on, else `references/`: its shipped versions and those that have
arrived) is a named graph of its rows, named by the version's IRI, **outside** the default graph. The descriptions of
those versions and their series, as the matcher reads them (M13), are the graph `urn:cascade:references`, which is
**in** the default graph. Every series has its current version here, the rule list and the names included, read the way
the matcher reads them, so a published query reads in an example as it does in an app. A series is left out when the
pod names several current versions of it (a read refuses nothing, where the matcher refuses the step) and when the
pod's current version is not one the folder holds.

**Scripted input** is in the folder `scripted-input/<person>/` beside the feature file, the person's name in lower case,
and `scripted-input/people.ttl` gives each person's subject (`foaf:name`) and pod (`pim:storage`):

| Folder | What it holds |
|---|---|
| `downloads/<export>/apple_health_export/` | an Apple Health export, as the phone writes it |
| `downloads/<file>` | a file the person downloaded, as a patient portal hands it out |
| `downloads/<pull>/` | a pull from a hospital's FHIR API, saved as two files: `bundle.json`, a FHIR R4 Bundle, and `pull.json`, a JSON object whose `fhirBase` is the hospital's FHIR base, and which may list `searches`, each search the pull made as an object with its resource `type` and an optional `category`, and `denied`, the searches the hospital refused (the runtime does not check that each is among `searches`). For each search whose resources become records, the import states their class as the document's `cascade:answersForRecordClass` where the hospital answered it and as its `cascade:refusedForRecordClass` where it refused it; a pull that lists neither states neither. The rest of `pull.json`, and what else the import states with the Bundle, are the runtime's |
| `connects/<connect>/` | an app's connect to a hospital's FHIR server, saved as two files and an optional third: `capability.json`, the server's FHIR R4 `CapabilityStatement` as it answered `GET <base>/metadata`; `connect.json`, a JSON object whose `fhirBase` is the base the app connected to and whose `clientId` is the OAuth 2.0 client id it signed in with; and `smart-configuration.json`, the server's SMART App Launch 2 discovery document as it answered `GET <base>/.well-known/smart-configuration` |
| `bridge/<step>/<file stem>/graph.ttl` | An adapter's output saved by hand for a document of an import step, in a folder named as the step, because a conversion carries its import's start: a step whose folder holds any reads it, and any other import step's download is converted with the adapters the runtime is configured with, as a person's import does |
| `entries/<entry>.ttl` | an entry: its session, the `urn:uuid:` the app minted for it once, and its drafts `urn:cascade:output-N`, with their versions; a draft may instead be a record the pod holds, named by its IRI, which the entry revises |
| `judgments/<judgment>.ttl` | one judgment a person makes, under the IRI it keeps |
| `annotations/<note>.ttl` | one note or question a person makes, a Web Annotation, under the IRI it keeps |
| `messages/<message>.ttl` | one message of a conversation, as the app, or the runtime on its behalf, keeps it: a `cascade:ConversationMessage` under the IRI it keeps, with its conversation, its position, who said it and in what part, when, and its words |
| `writes/<write>.json` | one call an app makes to write, as [`writes.feature`](writes.feature) gives it: its body, a JSON object, of the call its name's first word names, up to its first `-`: `enter`, `judge`, `annotate` or `retract` |
| `proposals/<proposal>.ttl` | one write a model proposes, as it would ask a tool at `cascade:ConsentTierAsk` for it, saying nothing of who or when: an entry's drafts `urn:cascade:output-N`, with their versions; a judgment, a blank node with its verdict and members; or a retraction, a blank node that `prov:invalidated` a judgment |
| `references/` | the matcher's reference tables, below |
| `tables/<name>/` | the tables an open step gives the pod, laid out as `references/` |

The runtime gives each import and each connect a new random UUID on every run, keeps each entry session's IRI, and
gives the session the step's time. A step that is refused writes nothing but the audit record of a write call
([U1](audit.feature)), and the example goes on. A document of such a step that its folder holds no output for is the example's error,
not a refusal.

**The matcher's reference tables** are `references/` until an open step names other tables, in Turtle:

- **`references.ttl`**, the index: each `cascade:ReferenceSeries` with its `rdfs:label`, the one `cascade:TableKind` its
  versions are (`cascade:tableKind`), if it is a table, and the version it `cascade:defaultTableVersion`, and each version, a
  `prov:Entity`, with its `prov:specializationOf` series, its `pav:version` and the version it `prov:wasRevisionOf`, if
  any. A version's description in the pod, and the file a reference step files, are what the index states about the
  series and the version, less `cascade:defaultTableVersion`.
- **One file per version, holding its rows,** named from the version's name by N9. Each row conforms to its kind's
  `cascade:rowShape` in `records.shapes.ttl` and holds no blank node: a mapping row is an `owl:Axiom` named by N11 with
  its `owl:annotatedSource`, `owl:annotatedProperty`, `owl:annotatedTarget` and `sssom:mapping_justification` (a panel
  member row also holds its `cascade:panelSequence` and at most one `cascade:observationRequiredInPanel`). A
  version with no rows is a file with no triples.
- **The rule list is not a table.** Each row is a `cascade:RuleListRow` giving the matcher rule it runs (`cascade:matcherRule`),
  its justification (`cascade:justifiedAs`), each class of record it applies to (`cascade:appliesToClass`), its comparison
  query as a path under
  `queries/` (`cascade:queryPath`), N5's name for that file's text without comments or spacing (`cascade:queryHash`), and the kind of table the query
  reads, if any (`cascade:tableKind`). A matcher judgment cites its rule (`cascade:matcherRule`), and its assertion names the
  rule list's version, whose row for the rule says which query ran, by its cleaned text's hash. A rule list version's description in
  the pod also describes each of its rows, `<version>#<rule's local name>`, with its rule and query hash (M8). Two kinds
  of folder may list a version of the vocabulary's rule list without holding its file: a person's `references/`, and a
  `tables/<name>/` folder an `open` step names. Its rows are then those of the file of that name in
  `runtime/rule-list/`, unless the folder holds a file of that name, whose rows it reads instead. Every other file a
  folder lists, it holds.

The rows of each current version of a kind a rule reads are loaded into the graph named by the version's IRI, and the
descriptions of those versions and their series into the default graph the matcher's queries read (M13). A query reads
rows only inside `GRAPH ?origin`. No other version's rows are loaded, and rows are never written to the pod. The rule
list's rows are `[] a cascade:RuleListRow`: no row shape and no N12 cover them.

## Parameters

| Parameter | Matches | Written | Means |
|---|---|---|---|
| `{person}` | `[A-Z][a-z]+` | `Ada` | a person `people.ttl` names: the pod's subject |
| `{someone}` | `[A-Z][a-z]+` | `Sally` | the pod's subject, as `{person}`, or a related person the pod holds a record of, by the `foaf:name` of its current version |
| `{time}` | `\d{4}-\d{2}-\d{2} at \d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?` | `2026-01-02 at 10:00`, `2026-09-01 at 10:00:04` | a time in UTC |
| `{name}` | `"[^"]*"` | `"first-export"` | a name in quotes: of a step, a file or a series |
| `{step}` | `that step\|that import\|that entry\|"[^"]*"` | `that step`, `that import`, `that entry`, `"E13"` | the last step before this one, or, in a `Then`, the last step the pod is read after; the last import or entry of those; the step of that name |
| `{steps}` | `that step\|"[^"]*"(?:(?:, \|, and \| and \|, or \| or )"[^"]*")*` | `"E15" and "M8"` | steps by name, joined by `,`, `and` or `or` |
| `{record}`, `{records}` | `(?:[^:]\|:(?=\S))+` | `allergy RxNorm 1191 "Ecotrin"`, `H1-ALG-PCN`, `variant HGVS NM_000249.4:c.2042C>T` | records in words, below; several joined by `,` and `and`; a colon is part of the words when a non-space follows it, and the colon ending a step is not |
| `{judgment}` | `(?:[^:]\|:(?=\S))+` | `J21`, `the matcher's same code of H2O-ALG-SULFA and H1-ALG-SULFA` | a judgment in words, below |
| `{kind}` | `allergy\|condition\|immunization\|procedure\|medication\|lab-result\|observation\|patient-profile\|variant\|variant-interpretation` | `allergy` | a kind of entry, below |
| `{lens}` | `[a-z]+` | `export` | a lens under `queries/lenses/` |
| `{count}` | `no file\|1 file\|\d+ files` | `no file`, `1 file`, `3 files` | how many files |
| `{writer}` | `the first writer\|the second writer` | `the second writer` | a writer of the pod: the first, which created it, or the second |

A parameter matches the regular expression beside it, each `\|` written so in the table being an alternation. A time in
a table is written the same way, with or without its `at`.

A `{kind}` names a kind of entry as the runtime's API names it: `allergy` is the kind of the records of the class
[`pod-layout.ttl`](pod-layout.ttl) files under `records/allergies/`. An entry that holds a lab result and an observation is a `lab-result`. `patient-profile` is the subject's: it has one
entry, whose members are the profiles [`queries/reads/subject.rq`](../queries/reads/subject.rq) gives as counted, or no
entry when it counts none.

### Things in words

A record is named by what a person reads in it, never by its IRI, except where a naming rule's example shows the IRI:

- **`<kind> <system> <code> "<name>"`**, as `allergy RxNorm 1191 "Ecotrin"`, with the code, the name or both: the
  record of that kind whose version gives them. The kinds are `allergy`, `condition`, `immunization`, `procedure`,
  `medication`, `dispense`, `lab result`, `observation`, `note`, `variant` and `variant interpretation`; the systems `SNOMED` (an `http://snomed.info/id/` IRI, a condition's `cascade:conditionCode` or a procedure's `cascade:procedureCode`),
  `RxNorm` (an `https://ns.cascadeprotocol.org/codes/rxnorm/` IRI), `NDC` (an
  `https://ns.cascadeprotocol.org/codes/ndc11/` IRI, a medication's `cascade:ndcCode`), `ICD-10-CM` (an
  `https://ns.cascadeprotocol.org/codes/icd10cm/` IRI), `LOINC` (an `http://loinc.org/rdf/` IRI) and `CVX`
  (a `cascade:vaccineCode`), `HGVS` (a variant's `cascade:hgvsCodingDnaExpression`, the expression as written, as in
  `variant HGVS NM_000249.4:c.2042C>T`) and `ClinVar` (a variant's `cascade:clinvarVariationId`, the digits, as in
  `variant ClinVar 90011`); the name is the version's allergen, condition, vaccine, procedure, drug (of a medication or a dispense) or test name, a note's
  title, or a variant's HGVS expression. A `variant interpretation` has neither a code nor a name, so no step names one: a step
  names the variant it interprets, and the interpretation is read by its place in its entry. Each
  draft of an entry has a name of its own, so no record is named by its position.
- **`… from <source>`**, where two imported records share code and name: `from codeine-1` is the record whose
  `cascade:sourceRecordId` the export gave as `codeine-1`. A variant has no such term, so it is never named so.
- **A handle** a kit's `expected/handles.json` gives, as `H1-ALG-PCN`: the record or profile it names by the inputs of
  the rule that names it (`naming.feature`, N1 and N2): by its server, type and ID (`cascade:sourceUrl`); by its entry's
  file and the draft's position; by its `document` and `selector`, the `rdf:value` of its selector, RFC 6901's fragment
  form for a JSON document and the XPath for an XML one, for a FHIR record with no `id` or a `urn:uuid:` `fullUrl`, and
  for a C-CDA entry whose id its document repeats with other content, and for every record of a C-CDA document whose
  custodian has no id that names an organization record, or that states not exactly one patient with an id; a C-CDA
  record with an id by its `document`, whose custodian and patient ids scope it, and its `identifier`, `root:extension`
  or the root alone; one with no id by its `document`, its `class` and its `key`, a list of `field=value` strings whose
  fingerprint its name takes, or, with no key, its `members`, a list of member strings.
- **`server <base URL>`**, as `server https://fhir.example-hospital.example/r4`: the server record whose
  `cascade:serverBaseUrl` is that base URL.
- **A person's name**, as `Alex`: the pod's subject, or else the `cascade:RelatedPerson` whose record's current version
  has that `foaf:name`, as `Sally`.
- **`the runtime`**: the runtime replaying the example, named as N7 says, which every act it performs is
  `prov:wasAssociatedWith`.

Each names exactly one thing in the pod, or the step fails.

A judgment a person makes is named by its handle in a kit (`J21`) or by its file's name (`"retract-b"`), and in a
table's cell `the judgment {name}`. A note or question a person files is `the note {name}`, its file's name, as
`the note "question-for-the-visit"`. A judgment or a note a write made is named by its body's file's name, as
`the note "annotate-peanut-question"`. A matcher
judgment is named `the matcher's <justification> of <records>`, the justification in words, as `same code and date`. A
reference series is named by its `rdfs:label` in `references/` or any of the person's `tables/` folders, one series per label, and a version `<label> version <version>`, as `RxNorm product ingredients version 2`. A version of
a record is `version N of <record>`, where the record's versions are numbered from 1 in the order its revisions first
name them, a revision of it `revision N of <record>`, numbered from 1 in the order the pod wrote them (`prov:generatedAtTime`,
then name), the patient profile its versions name `the patient profile of <record>` (exactly one, never the subject), and a document `the document of <record>`, the one its first revision is derived from, or `the document "<path>"`, the file at that path under the person's `downloads/`, named by N5. An entry is
`the entry of <record>`: the entry that holds the record under the lens read at (`cascade:inEntry`).
Exactly one entry must hold it, or the example is in error.

The matcher is `https://ns.cascadeprotocol.org/cascade#CascadeMatcher`, a `prov:SoftwareAgent` labelled `Cascade matcher`.

## Given and When

Each of these says something happened. A step may be written as `Given`, `When` or `And`.

### `a new pod for {person} on {time}`

The pod is created, at the address `people.ttl` gives the person, with the person as its subject. Every example starts
with this step, or a background that does.

### `the export {name} is imported on {time}`

The person imports the Apple Health export `downloads/<name>/apple_health_export/`. Like every import and connect step
below, it is the `import` call (`connect` for a connect), made on a session whose requesting person is whoever runs the
pod, with no id; its files are named from the folder or file the person picked, its own name first, as
`apple_health_export/export.xml`, `not-a-ccda.xml` or `hospital/connect.json` ([U1](audit.feature)).

### `the download {name} is imported on {time}`

The person imports the file `downloads/<name>`, as they downloaded it. The first importer `cascade-runtime.json` names
that recognises the file as its kind takes it.

### `the pull {name} is imported on {time}`

The person imports the pull saved in the folder `downloads/<name>/`, their record as an app pulled it from a hospital's
FHIR API. The first importer `cascade-runtime.json` names that recognises the folder as its kind takes it. The import's
one document is `bundle.json`, and `pull.json` is none.

### `the connect {name} is made on {time}`

The person's app connects to a hospital's FHIR server, as the folder `connects/<name>/` saved it (A16).

### `{someone} enters {name} on {time}`

The person who runs the pod, whom `{someone}` names, makes the entry `entries/<name>.ttl`, in the subject's folder; the
step fails if another runs it. Its session names as its recorder whoever runs the pod, unless the entry names one
(A12).

### `{someone} runs {person}'s pod`

From this step on, the person named runs the pod of `{person}`, its subject, until another such step: an entry that
names no recorder is recorded by them (A12), and so is a judgment, a note or a retraction that names none (N10), and a
yes to a model's proposal is theirs (Y3). Until a step says
otherwise, the subject runs the pod. It writes nothing.

### `{someone} files the judgment {name} on {time}`

The person who runs the pod, whom `{someone}` names, makes the judgment `judgments/<name>.ttl`, in the subject's folder,
a retraction included; the step fails if another runs it. Its act names as its recorder whoever runs the pod, unless the
file names one (N10). A revision's name depends on its run, so the file names one as
`<urn:cascade:revision-setting:{version}>`, `{version}` a version's IRI: the one revision that sets that version. A version
no revision sets, or that several do, is the story's mistake: the step fails, saying the judgment's Turtle names it. An
act's name is random, so the file names one as `<urn:cascade:act-of-step:{step}>`, `{step}` an earlier step's name: the
act that step performed.

### `{someone} files the note {name} on {time}`

The person who runs the pod, whom `{someone}` names, makes the note or question `annotations/<name>.ttl`, in the
subject's folder; the step fails if another runs it. Its act names as its recorder whoever runs the pod, unless the file
names one (N10).

### `{someone} keeps the message {name} on {time}`

The app, or the runtime on its behalf, keeps one message of a conversation, `messages/<name>.ttl`, in the
subject's folder, as `{someone}`, who runs
the pod, keeps it; the step fails if another runs it. It is filed under the IRI it arrived with, in the folder
pod-layout.ttl gives a cascade:ConversationMessage (A22). The time is the step's; the message's own time is the one its
file states.
### `{someone} writes {name} on {time}`, `an app writes {name} with no requesting person on {time}`

An app makes the call whose body is `writes/<name>.json`, in the subject's folder: the call the name's first word
names, so `annotate-peanut-question` is an `annotate` (D1). It makes it on a session whose requesting person is the
person who runs the pod, whom `{someone}` names, or, in the second form, on a session for no one, given so on purpose;
the first form fails if another runs the pod. The runtime's clock reads the step's time. A call that answers
`written: false` is a refused step. `it answers:` reads what the call answered. A revision's name depends on its run,
so a body names one as the string `urn:cascade:revision-setting:{version}`, `{version}` a version's IRI: the step
sends the full name of the one revision that sets that version, as a judgment's file does. A version no revision sets, or
that several do, is the story's mistake: the step fails, saying the write body names it.

### `version {name} of {name} arrives on {time}`

A reference version arrives: the version so numbered of the series so labelled, as `references.ttl` describes it.

### `the matcher runs on the records of {step} on {time}`

The matcher runs, taking the records with a first revision from that step's import, entry session or connect and the servers
its connect wrote any revision for, or, for a step that received files, those whose first revisions all came from acts its sync names (M1).

### `the matcher rechecks on {time}`

The matcher runs with no step's records: a recheck.

### `the pod is opened with the tables {name} on {time}`

An app opens the pod with the tables in `tables/<name>/` (O1, O2). They are the story's tables from this step on.

### `a second writer of the pod`

A second writer of the pod starts, holding a copy of every file the pod holds as it stands and no snapshot of its own:
a new writer (N14). It writes nothing, and the steps after it are still taken by the writer that took the step before.

### `the steps that follow are {writer}'s`

The steps after this one are taken by that writer. It changes nothing.

### `{writer} receives the files of {writer} on {time}`

The first writer named is given every file the second holds in a folder the layout gives by `solid:instanceContainer`,
the archives' and the requirements' folders aside, writes each it lacks, at its path or in an archive, and writes a sync if
`sync.feature` says it does. The steps after it are
the receiving writer's.

### `{writer} receives the files of {writer} and the file {name} put in them on {time}`

As `{writer} receives the files of {writer} on {time}`, the files the second writer holds being those and, besides, the
file `judgments/<name>.ttl`, which replaces or retracts a judgment, put in the folder the layout gives what it is, as a
writer that went around its runtime leaves it (N16).

### `the tools offered a model are listed`

The runtime lists every tool it offers a model (Y1), whichever door offers it, as two graphs of the dataset, both
outside the default graph. `urn:cascade:tools` holds, for each tool, `<urn:cascade:tool:NAME> rdfs:label "NAME"`, NAME
its name, whatever it declares, with the `cascade:modelToolActKind` it declares and its `cascade:consentTier`, the tier
whose `skos:notation` is the one it declares; a tool that declares no kind or no tier states none of that, and is still
stated by its label. `urn:cascade:vocabulary` holds
[`ontologies/cascade.ttl`](../ontologies/cascade.ttl). It changes nothing.

### `the tools offered a model through a door that cannot ask are listed`

As `the tools offered a model are listed`, of the tools one of the runtime's doors offers a model when it cannot ask the
person (Y2): an MCP server's, to a client that declares no elicitation capability when it initialises. It changes
nothing.

### `a model proposes {name} and {someone} says yes/no on {time}`, `a model proposes {name} and {someone} dismisses the question on {time}`, `a model proposes {name} and {someone} leaves the question unanswered on {time}`

A model calls the runtime's tool at `cascade:ConsentTierAsk` that writes what `proposals/<name>.ttl` holds, through a
door that can ask the person, with that write as the tool's input. The door asks the person, showing what this call
will do, and the person answers so: yes, no, dismissing the question, or leaving it unanswered until the {time} the step
names, when the door stops waiting (for an MCP door, an elicitation the client accepts, declines, cancels, or never
answers). The door asks exactly once for each proposal it is given, so a repeated proposal is asked again. A door that
does not ask fails the step, as does one that writes without a yes. On a yes the door writes it at the step's time, as
Y3 says, naming the session, the judgment or the retraction by a new random UUID; on any other answer the step writes
nothing. The person who said yes is whoever runs the pod, whom `{someone}` names, named by the subject's IRI (A13) or
by their record's (A12); the step fails if another runs it. The door writes
that person's `prov:Person` type in the act's own file, and writes no `prov:wasAssociatedWith` from the act to the
model, so a retraction is `prov:wasAssociatedWith` the person alone.

### `the pod is read as it stood after {step}`, `the pod is read as it stood after {step}, under the {lens} lens`

The `Then` steps that follow read the pod as it stood after that step, under that lens, `everyday` if none is named.
It changes nothing.

### `the query is:`

The SPARQL `SELECT` query in the DocString beneath it is the one the next `it answers` step asks. It changes nothing: the step is written `When`, as the read point is.

### `the query {name} is asked`

The SPARQL `SELECT` query in the file at that path under `queries/` is the one the next `it answers` step asks,
as the file holds it. It changes nothing: the step is written `When`, as the read point is.

### `the download {name} is looked at for its patients`, `the pull {name} is looked at for its patients`

An app makes the `look` call ([`api/look.schema.json`](../api/look.schema.json)) on the file `downloads/<name>`, or the
pull saved in the folder `downloads/<name>/`, with `patients` true, as the pod stands after the step before ([M2b](matcher.feature)).
It writes nothing. The next `it answers` step reads what the call answered.

## Then

Each of these reads the dataset. A table's first row names its columns, and a column a step lists as optional may be
left out; a cell left empty means there is no value, and a table of its first row alone means there are none.

### `{steps} wrote {count}`

Those steps each wrote that many files new to the pod, not counting the audit record a write call makes
([U1](audit.feature)): a refused write, an import that kept nothing and a connect that wrote nothing, each of which
writes its audit record alone, wrote no file.

### `that step is refused`

The step the example took last was refused.

### `the pod holds no revision`

No graph holds a `cascade:Revision`.

### `no file that {steps} wrote names {record}`

No file those steps wrote has the record as a subject or an object, not counting the audit record a write call makes
([U1](audit.feature)), which names the records it writes through `cascade:auditEntity`.

### `the pod neither names nor stores the document {name}`

The file at that path under the person's `downloads/`, as a document named by N5, is in no graph, and no step wrote its
bytes.

### `{record} has these revisions:`, `the records have these revisions:`

| record | arrived | version | <field> | after |
|---|---|---|---|---|

The record's revisions, or those of every record the table names, are exactly these: when each arrived (its
`prov:generatedAtTime`), the number of the version it sets, and when the revision it follows arrived. Any other column
names a field of the version, in words (`verification status` for any property whose local name is
`verificationStatus`), and each cell is that field's values, joined by `,`, in the version that row's revision sets:
so a revision that sets the wrong content fails, not only one that reuses the wrong version.

### `these records have:`

| record | field | value |
|---|---|---|

For each record and field the table names, the record has exactly these values. The fields are `kind`; `version`, the
number of its current version; `subject`, the person whose record the lens says it is; and, of its current version,
`criticality`, `patient` and `influenced by`.

### `the matcher's judgments holding {records} are:`

| justification | members | asserted under | used | inputs | name |
|---|---|---|---|---|---|

The matcher's judgments with any of those records as a member are exactly these. Each is a `cascade:Same` with
that justification and exactly those members, attributed to the matcher. `asserted under` (optional) is each rule list
version an assertion of it names (`cascade:assertedUnderRuleListVersion`), in words; `used` (optional) everything it
came from (`prov:wasDerivedFrom`), in words; `inputs` (optional) the rule first and then the inputs N6 names
it from, joined by `, `, a list in parentheses: `cascade:MatcherJudgmentNamingRule`, the maker `cascade:CascadeMatcher`, the
matcher rule term, the justification, `(` its members `)` and `(` what it used `)`, each the IRI the pod holds (`cascade:`
stands for the namespace); `name` (optional) its IRI. Every column but `name` is checked first, so an input the pod does not
hold and a name the inputs do not give fail apart.

### `the matcher has no judgment holding {records}`

No matcher judgment has any of those records as a member.

### `the matcher still has to run on the records of {steps}`, `the matcher has no run left to make`

The arrivals the matcher has not taken (M1) are exactly the import, entry session, connect or sync of each of those steps,
or there is none.

### `{step} wrote these matcher judgments:`

| justification | members | asserted under | used | inputs | name |
|---|---|---|---|---|---|

The matcher judgments the step asserted, writing an assertion of each, are exactly these, each as the step before says, whether or
not the step wrote the matcher judgment itself (M9). Every matcher judgment the step wrote it asserted, and holds only what N6 names it from;
every other subject in the files the step wrote is an assertion of one of these, the matcher, described as above, a
reference series or version, in the run's own file, the run, its snapshot or the runtime (N7, N14), a finding the run
filed (M18), or a release's retraction or, in its migration's own file, the migration, its snapshot or the runtime (N15).

### `{step} wrote these retractions:`

| justification | members | inputs | name |
|---|---|---|---|

The retractions the step wrote are exactly these, each of an assertion of the matcher's judgment of that justification and
those members, as the step before reads them; each holds only what N15 says: in its own file, that it is a prov:Activity
that prov:invalidated the assertion and prov:used the release, and in the step's migration's file, that it
prov:wasInformedBy that migration. `inputs` are
cascade:ReleaseRetractionNamingRule, then the release it prov:used, the assertion it prov:invalidated and the matcher judgment's
cascade:matcherRule.

### `{step} wrote these findings:`

| kind | under | justification | members | name |
|---|---|---|---|---|

The findings for review the step wrote name exactly these, one row for each thing a finding names: its kind in words
(`matcher judgments no longer reached`, the skos:prefLabel of its oa:hasBody), `under` the rule list version it names
(cascade:noLongerReachedUnderRuleListVersion) in words, and the matcher's judgment it names (oa:hasTarget) by its
justification and members, as the matcher's judgments are read above; `name` (optional) is the finding's IRI. A
finding of `different result values at one instant` or `different result units at one instant` is one row, its two records (oa:hasTarget) as its `members`, its
`under` and `justification` left empty. Each holds only its type, its kind, its oa:motivatedBy oa:classifying, its
version or the versions it compared (prov:wasDerivedFrom) and what it names, and is named by its triples
(cascade:FindingNamingRule).

### `{step} wrote these reference descriptions:`

| reference |
|---|

The reference series and versions the files the step wrote describe are exactly these, each as `references.ttl` does,
and each version of a rule list with its rows as well (M8).

### `{judgment} counts`, `{judgment} does not count`

Whether the judgment has `cascade:countsUnderLens true` under the lens.

### `{judgment} has lapsed`, `{judgment} has not lapsed`

Whether the judgment has `cascade:lapsed true` under the lens.

### `the {kind} entries include these:`

| members |
|---|

The entries of that kind, named as the runtime's API names kinds (`allergy`, `lab-result`), that hold any record the
table names are exactly these, each with exactly those members.

### `there is no {kind} entry`

There is no entry of that kind.

### `the entry of {record} shows:`, `the entry of {record} shows only:`

| field | value |
|---|---|

The entry holding the record has, for each field the table names, exactly these values; with `only`, it states nothing
else but its members. The fields are `type`, `status`, `criticality`, `severity`, `severity not ranked`, `abatement date`, `start date`, `written date`, `status from`,
`lead member`, `taking answer`, `taking answer said by`, `taking answer at` and `taking answer judgment`. A medication's
status is its lifecycle class (L1), a dispense's its class by L2, and its `start date` and `written date` its start and written day as L4 gives them, as written. The `taking answer` fields are the entry's own answer to
"are you taking this?" (L3): `taking answer` its word (`taking`, `stoppedTaking` or `notSureIfTaking`) or `none` when no
answer stands, `said by` the person's name as `{person}` reads it, `at` the time it was said as a step's `{time}` is
written, and `judgment` as the judgment is named in a table's cell. With `only`, an entry with no answer states no `taking answer` field. `severity` is the entry's most severe severity (C6b) as its word, and `severity not ranked` is `true` when a member's severity could not be ranked.

### `these entries have these statuses:`

| record | status |
|---|---|

The entry holding each record shows that status, as `the entry of {record} shows:` reads its `status`.

### `these records have these exposures:`

| record | exposure |
|---|---|

The exposure a read that shows a person a record's exposure gives each record (lifecycle L5), as the record's member
carries it under `include: ["members"]`: `none` where the member has none, else `from`, its `start` and in brackets its
`startBasis`, then ` to `, its `end` and in brackets its `endBasis` when it has one, then `, ongoing` when it is
ongoing, each day `YYYY-MM-DD`: `from 2026-01-05 (use-start) to 2026-01-15 (use-end)`.

### `the review lists:`, `the review lists nothing`, `the review lists no {name}`

| needs | records |
|---|---|

What the pod's review lists, one line for each thing that waits on the person, with what it `needs` and the records,
profiles or revisions it names, in words joined by `, `. A revision has no name in words, so a line of `clock-behind`,
`observed-later` or `no-basis`, which names revisions, is checked by `no "<needs>"` or by a query. With a table, the review holds exactly these lines of each `needs` the
table names; `nothing`, no line at all; `no "<needs>"`, no line of that kind. The kinds, each with the rule that lists
it, are `clock-behind` (A19), `source-went-back` (A18), `withdrawn-by-another` and `replaced-by-another` (N10),
`changed-since-judged` (N16), `profile-unanswered` and `profile-held-back` (M2a), `no-longer-joined` (M19),
`possibly-same-medication` (M16), `different-result-values`, `different-result-units` and `joined-on-one-day` (M21),
`dates-cannot-tell` (M14), `criticality-disagrees`, `severity-disagrees` (C6b), `directions-differ` (C6f), `taking-answers-differ` (L3), `do-not-take`, `says-no`, `one-stopped`, `no-stop-date` and `still-active` (C6h) and `judged-different-still-joined` (C6), `befores-form-a-cycle`
(C4), and `observed-later` and `no-basis` (C5, C7). The vocabulary's `queries/reads/review.rq` gives them all.

### `the review's one profile-unanswered item answers with the bodies of {name} and {name}, each but for its id`

The review lists exactly one item of kind `profile-unanswered`, and its `answers.isMe` is the body of the first
`writes/<write>.json` the step names and its `answers.notMe` that of the second, each as that file says it apart from
its `id`: the same `verdict`, `subject` and `members`, by their references (D4a). An item with no `answers` is not one.

### `the review's profile-unanswered items leave out {name}`

The review lists no item of kind `profile-unanswered` that names the thing, in words (a related person a record names
as its patient is named by the person's name) (D4a).

### `{records} is/are in no entry`

No entry holds the record, or any of the records.

### `these records are in no entry, for these reasons:`

| record | reason | because |
|---|---|---|

No entry holds the record, and it is left out for exactly that reason (`cascade:leftOutFor`), in words, `because` of that
thing. The vocabulary's `queries/reads/left-out.rq` gives these rows.

### `these are named:`

| thing | inputs | name |
|---|---|---|

Each thing, in words, has exactly that IRI. An example showing how things are named uses this step, as the naming rules
do. `inputs` (optional) are the rule that names it and then its inputs in the rule's order, joined by `, `, a
list in parentheses and `cascade:` standing for the namespace: for a record from a server
`cascade:RecordFromServerNamingRule`, the base URL, the resource type and the id; for a record an entry made
`cascade:EnteredRecordNamingRule`, the entry's session IRI, which the record's first revision must hold, and the draft's
position, which reaches the pod only through the name.

### `these are referred to:`

| thing | name | reference |
|---|---|---|

Each thing, in words, has exactly that short reference, written as R1 of [`short-references.feature`](short-references.feature)
writes one: the kind (`cascade:refKind` of its class, or `doc` for a document), the marker its kind takes (`r` for a
record, `v` for a version, `e` for an entry; a patient profile and a revision take none) and the id R3 works out of its name. `name` (optional) is its IRI, as
`these are named:` reads one; it is checked first, so a name the pod does not hold and a reference the name does not
give fail apart. A cell of `reference` left empty means the thing has none.

### `these are referred to by the id of their names:`

| thing | kind |
|---|---|

Each thing, in words, has the short reference of the kind named and the id R3 works out of its name, and a kind that
takes a marker is not named here. It is for a thing whose name depends on the run, which an example never writes out,
as a revision's (N4). For a revision the example shows only the kind and that the id follows the name: the id comes from
the runtime's own R3, so the example proves it consistent, not right. The id rule itself is checked by the vectors,
[`tests/vectors/references/vectors.json`](../tests/vectors/references/vectors.json), which hold a revision's name and id.

### `that step's import is named by a new random UUID`

The step wrote one import, and its IRI is a version 4 `urn:uuid:`.

### `it answers:`, `it answers nothing`

The query, the write or the look step before it gives exactly these rows as a multiset, or none. A look's answer gives
a row for each patient of each source, with its `name`, `birthDate` and `matches` as its columns, each a string, a key
it leaves out an empty cell. A write's answer, a JSON
object, gives a column for each key and a row for each item of the list it holds, `records` or `invalid`, or else one
row; an item of `records` gives its `ref`, `version` and `entry` as its row's columns. A reference it answers is the
thing it names, in words; one listed `invalid` is a string, as the body wrote it; `written` is `false`, and `refused`
is `true`, its reason being the runtime's own words. A cell is a
Turtle term (`<iri>`, a prefixed name, `"text"`, `"2026-01-02"^^xsd:date`, `true`, `22`) or a thing in words. A
prefixed name, in a cell or in the query, may use the prefixes the query declares and, without declaring them, `rdf:`,
`rdfs:`, `xsd:`, `prov:`, `pav:`, `dct:`, `foaf:`, `bridge:`, `oa:` (W3C Web Annotation) and `cascade:` as the vocabulary
declares them. This is the step for what the others do not say; an example uses it only where a plain one would be forced.
