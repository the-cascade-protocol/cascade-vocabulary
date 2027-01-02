Feature: The conformance kit
  A kit is a scenario every runtime must pass: a folder under conformance/ holding a feature file, its scripted input
  and the handles that name its records only. What follows says it of conformance/alex-rivera/, Alex Rivera's pod from
  https://github.com/the-cascade-protocol/cascade-vocabulary/issues/4, and FHIR only; the other kits are alike.

  - alex-rivera.feature is her story, the Background every example replays: each of Alex's judgments is a step of its
    own, and each matcher run a step with its time. Under it, each planted case P1 to P25 is a rule, and each example
    under it is one thing that happens in it, reading the pod at the smallest set of steps and lenses at which it can
    fail for its own reason. A runtime
    runs them on its one SPARQL engine; whether two engines agree is the vocabulary's own check, made over the fixtures
    of its queries.
  - scripted-input/alex/ holds what the steps name. A kit saves no adapter's output: the runtime converts its downloads
    with the adapters it is configured with, as a person's import does. The facts the importer gives an adapter are not input: the importer writes them from export.xml.
  - expected/ holds handles.json, the scenario's name inputs for each record and profile it gives a handle, and
    nothing else.

  A runtime passes a kit when every rule below holds for one replay of its story. An EARL report names checks 2 to 4
  as tests by an IRI relative to the kit's folder: check 2 is #check-2-every-file-conforms-to-the-shapes,
  check 3 is #check-3-every-name-follows-its-rule, and check 4 is #check-4-every-file-is-where-the-layout-says.

  Rule: Check 1. Every example passes
    Every example of the kit's feature file, and every example of the rules' feature files. Check 1 is no test of its
    own: its tests are the examples.

  Rule: Check 2. Every RDF file of the pod conforms to the vocabulary's shapes
    Each read with the files that describe what it names.

    No example states this check: SPARQL cannot run SHACL.

  Rule: Check 3. Every name follows its rule
    N1 to N7, N9, N10, N14, N15 and N17, computed from that run's own inputs, its random import and matcher run IDs among them.
    Each conversion of an import step's download is in the pod less its arrivals, with its
    import replaced by the import its step wrote and the runtime that performed it left out (A9, A11), and with them what
    the import says of the document that the conversion's graph does not: the states it repeats, and what its adapter
    reported, which is each finding the conversion gave and no other, with its kind, its place, its value and the record
    it is about, how many there are and of which records (A10). Each revision
    follows an earlier revision of the same record.
    Each act leaves one snapshot, named by its rule, whose first parent is the snapshot before it and whose added files
    are the files of the set its act wrote; its set hash is the set's after its step, and the last snapshot's is the set
    hash of the files the final pod lists of that set: a pod with one file of the set removed or changed fails it.

    No example states this check: SPARQL cannot hash a canonical graph.

  Rule: Check 4. Every file the runtime wrote is where pod-layout.ttl says
    The check is open-world: the pod may also hold files another app wrote. A file is where the layout says when its
    path is, whether the runtime keeps it at that path or in an archive (X1); an archive is where the layout says when
    it is named as N9 names an archive and holds only files an archive may hold. A pod that holds an archive holds the file O4 names for cascade:ReadingFilesHeldInArchives, with O4's bytes.

    No example states this check: SPARQL cannot read a stored document's bytes.
