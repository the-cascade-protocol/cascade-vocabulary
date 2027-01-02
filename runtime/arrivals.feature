Feature: Arrivals
  Which arrivals a runtime writes, and what each writes: when an import brings a document, an entry brings drafts, an
  app connects to a server, or the pod is created.

  Each pod starts empty, at https://pod.example/, with one person as its subject (scripted-input/people.ttl). Ada
  imports Apple Health exports of four allergies (peanut, latex, shellfish, mango) from one hospital, and later
  exports that change them. Ben enters a peanut allergy and an asthma by hand, and names his mother, Sally, and his
  football coach, Dan; Sally runs his pod and enters an ankle sprain Dan told her of. Finn brings exports, downloads and
  entries a runtime must refuse, two allergies of one code, a C-CDA download of one allergy, and a pull from his
  hospital, whose FHIR server his app connects to; then pulls of his allergies before and after the hospital restored
  a backup, and pulls on a clock that ran behind.

  Rule: A1. A document whose bytes the pod already keeps brings nothing new
    It is not converted, and nothing is written but the audit record of the import (U1). But a live pull that answers with
    the bytes of a document the pod keeps, one that states no time it was made (dct:created), answered as of
    (cascade:answeredAsOf) or was gathered (cascade:gatheredOn), saw its source give those states again. Its import is
    written, with prov:used that document and, as cascade:retrievedAgainOn, when the pull retrieved it, so that each state
    counts as last seen then (C2); it adds no document and no revision. It holds the types, the label and start the pull
    gives, the runtime's association and its snapshot, and no adapter's association, since nothing was converted. Where
    every state the document gave carries a source change time, which the pull gives again, nothing is written, unless the
    pull is the first to give one of them since a withdrawal known from files with no date alone that is its record's
    current state: its source says now that this one is so (C2, step 2b; C5).

    Example: an export bringing a document the pod already keeps writes nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "same-bytes" is imported on 2026-01-03 at 10:00
      Then that step wrote no file

    Example: a pull answering with the bytes of an earlier pull makes that pull's state current again, and adds no revision
      The second pull says the allergy is inactive; the third answers with the first pull's bytes, that it is active.

      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      And the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      When the pull "hospital-unstamped-pull-again" is imported on 2026-06-12 at 09:00
      Then allergy "Sesame" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-06-10 at 09:00 | 1       | active          |                     |
        | 2026-06-11 at 09:00 | 2       | inactive        | 2026-06-10 at 09:00 |
      And these records have:
        | record           | field   | value |
        | allergy "Sesame" | version | 1     |
      When the query is:
        """
        SELECT ?retrievedAgain ?document WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-unstamped-pull-again> prov:generated ?file }
          GRAPH ?file { ?import a cascade:DocumentImport ; prov:used ?document ; cascade:retrievedAgainOn ?retrievedAgain }
        }
        """
      Then it answers:
        | retrievedAgain                       | document                                            |
        | "2026-06-12T09:00:00Z"^^xsd:dateTime | the document "hospital-unstamped-pull/bundle.json" |

  Rule: A2. A record's first arrival writes the record, its version, and a revision with no prov:wasRevisionOf

    Example: each record's first arrival is its first version and a revision that follows none
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      Then the records have these revisions:
        | record              | arrived             | version | after |
        | allergy "Peanut"    | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Latex"     | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Shellfish" | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Mango"     | 2026-01-02 at 10:00 | 1       |       |

  Rule: A3. An arrival whose version, source version and source change time a revision of the record holds writes no revision
    The source version is the arrival's pav:version and its change
    time its pav:lastUpdateOn. So does an arrival that carries no source change time and whose version the record
    holds, whatever stamp the revision holding it carries. Either holds whether or not the arrival would be current: it
    would be only if a judgment removed the revision that holds its state, and writing it again would undo the
    judgment. A source version alone tells nothing apart.

    Its document says that it gave the state again, so that the state counts as last seen in the newest document that gives
    it (C2), and the record's history shows no change that did not happen: cascade:repeatsState, in the import's own
    description (A11), names each revision of the record that holds the version with the arrival's own source change time,
    or, like it, with none; or, where none does, a cascade:RepeatedState, a blank node with the version and the
    arrival's change time, if it has one. It names nothing where the pod already holds a sighting that would rank the same:
    the document has no dct:created, the arrival carries a change time, and a document with no dct:created gave that
    version with that change time before, whether it wrote a revision or repeated one. A revision whose document says when
    it was made does not rank the same, being ranked by that. But a live pull's document names it where the record's current
    state is a withdrawal known from files with no date alone, and no live pull the pod holds gave this state after it: the
    source says now that this one is so, which such a withdrawal gives way to (C2, step 2b), or which the review asks about
    where a person placed it before the withdrawal (C5). Once is enough for both, so later pulls name nothing.

    Example: an older state the record holds arrives again after a newer one, and writes nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When the export "first-export" is imported on 2026-01-09 at 10:00 (second-import)
      Then allergy "Peanut" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-01-02 at 10:00 | 1       | active          |                     |
        | 2026-01-06 at 10:00 | 2       | inactive        | 2026-01-02 at 10:00 |

    Example: the latex allergy arrives under a source version it already has, with other content, and is a revision
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "known-source-version" is imported on 2026-01-04 at 10:00
      Then allergy "Latex" has these revisions:
        | arrived             | version | after               |
        | 2026-01-02 at 10:00 | 1       |                     |
        | 2026-01-04 at 10:00 | 2       | 2026-01-02 at 10:00 |

  Rule: A4. An arrival whose version is the record's current version writes no revision
    Even under a new source version or a new source change time. Its document says that it gave the state again, as A3 says,
    a new change time on a cascade:RepeatedState.
    The record's current version is its current revision's, as the ladder picks it before the step (C2).

    Example: the peanut allergy arrives again unchanged under a new source version
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "current-version-again" is imported on 2026-01-05 at 10:00
      Then allergy "Peanut" has these revisions:
        | arrived             | version | after |
        | 2026-01-02 at 10:00 | 1       |       |

  Rule: A5. Any other arrival writes a revision after each of the record's heads
    Its prov:wasRevisionOf names each head, as a git merge names each parent: one, unless two writers revised the
    record apart (S6).

    Example: new content under a new source version is a revision after the last
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "new-content" is imported on 2026-01-06 at 10:00
      Then allergy "Peanut" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-01-02 at 10:00 | 1       | active          |                     |
        | 2026-01-06 at 10:00 | 2       | inactive        | 2026-01-02 at 10:00 |

  Rule: A6. Arrivals with no source version are told apart by their content alone
    So, by A4, one with the content the record is at now writes no revision.

    Example: with no source version, new content is a revision and the content the record is at is none
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "no-source-version" is imported on 2026-01-07 at 10:00
      When the export "no-source-version-again" is imported on 2026-01-07 at 12:00
      Then allergy "Shellfish" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-01-02 at 10:00 | 1       | active          |                     |
        | 2026-01-07 at 10:00 | 2       | inactive        | 2026-01-02 at 10:00 |

  Rule: A7. A change that is undone at its source reuses the earlier version
    The new revision points at it.

    Example: the peanut allergy changes and changes back, and its third revision sets its first version again
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When the export "change-undone" is imported on 2026-01-08 at 10:00
      Then allergy "Peanut" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-01-02 at 10:00 | 1       | active          |                     |
        | 2026-01-06 at 10:00 | 2       | inactive        | 2026-01-02 at 10:00 |
        | 2026-01-08 at 10:00 | 1       | active          | 2026-01-06 at 10:00 |

  Rule: A8. A record that is missing from a later export gets nothing written, and nothing of it goes

    Example: three allergies missing from a later export keep what they had
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "same-bytes" is imported on 2026-01-03 at 10:00
      Then the records have these revisions:
        | record              | arrived             | version | after |
        | allergy "Peanut"    | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Latex"     | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Shellfish" | 2026-01-02 at 10:00 | 1       |       |
        | allergy "Mango"     | 2026-01-02 at 10:00 | 1       |       |

  Rule: A9. A revision holds exactly the triples listed in N4

    Example: a revision holds its own seven statements and its arrival's, the import that made it shown as its step
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          { SELECT DISTINCT ?import WHERE {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?importFile }
            GRAPH ?importFile { ?import a cascade:DocumentImport ; prov:used ?document }
          } }
          GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?file }
          GRAPH ?file { ?revision cascade:revisionOf <urn:uuid:beaefb13-def8-8f7f-882d-eff4a1ee11d9> ; ?predicate ?object }
          BIND(IF(sameTerm(?object, ?import), <urn:cascade:step:first-export>,
                  IF(STRSTARTS(STR(?object), CONCAT(STR(?revision), "#")), STRAFTER(STR(?object), STR(?revision)), ?object)) AS ?value)
        }
        """
      Then it answers:
        | predicate            | value                                |
        | rdf:type             | cascade:Revision                     |
        | cascade:revisionOf   | allergy "Peanut"                     |
        | cascade:version      | version 1 of allergy "Peanut"        |
        | prov:generatedAtTime | "2026-01-02T10:00:00Z"^^xsd:dateTime |
        | cascade:observedAsOf | "2025-12-01T00:00:00Z"^^xsd:dateTime |
        | cascade:observedAsOfBasis | cascade:ObservedFromSourceChanged |
        | prov:wasGeneratedBy  | <urn:cascade:step:first-export>      |
        | pav:version          | "1"                                  |
        | pav:lastUpdateOn     | "2025-12-01T00:00:00Z"^^xsd:dateTime |
        | oa:hasSelector       | "#selector"                          |
        | oa:hasSource         | the document of allergy "Peanut"     |
        | prov:wasDerivedFrom  | the document of allergy "Peanut"     |

  Rule: A10. Every document an import brings is kept
    Kept is its bytes under attachments/, and its description, whether it wrote a revision, repeated a state the pod
    holds, reported an older state (A18), raised findings or brought no record at all (a lone Patient). A document
    whose bytes the pod already keeps is not brought again (A1).
    Its description also keeps each row its adapter returned of what it held that the adapter does not carry, as a
    cascade:SourcePlaceNotCarried annotation, and none where the adapter returned none. A row's target selects the first
    node at its place in the form N4 gives an arrival's selector.
    It keeps each thing its adapter reported of it too, of whatever kind, one cascade:AdapterGap for each kind: how many
    there are, and the place of each with the value the adapter gave and the record it is about, whether that arrival
    wrote a revision or repeated a state. The record is the one read from the innermost place that holds it. What stands
    in an entry of a C-CDA section or of a Bundle is looked for no further out than that entry: where no record of the
    entry was read from a place that holds it, it is about the one record the entry gave, a practitioner's or an
    organization's not counted, and about none where the entry gave several or none. It is never about the note of the
    section around the entry, which says nothing of one entry. The document says how many there are in all, zero included
    (cascade:adapterGapCount), and each record one is about (cascade:gapInRecord).

    Example: a document that wrote no revision is kept, and the import that brought it is written
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "no-source-version" is imported on 2026-01-07 at 10:00
      When the export "no-source-version-again" is imported on 2026-01-07 at 12:00
      When the query is:
        """
        SELECT ?document (COUNT(DISTINCT ?attachment) AS ?storedFiles) ?usedByTheImport WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:no-source-version-again> prov:generated ?description }
          GRAPH ?description { ?document a prov:Entity }
          OPTIONAL {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:no-source-version-again> prov:generated ?attachment }
            FILTER NOT EXISTS { GRAPH ?attachment { ?s ?p ?o } }
          }
          BIND(EXISTS {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:no-source-version-again> prov:generated ?importFile }
            GRAPH ?importFile { ?import a cascade:DocumentImport ; prov:used ?document }
          } AS ?usedByTheImport)
        }
        GROUP BY ?document ?usedByTheImport
        """
      Then it answers:
        | document                                                                                                    | storedFiles | usedByTheImport |
        | the document "no-source-version-again/apple_health_export/clinical-records/AllergyIntolerance-shellfish.json" | 1           | true            |

  Rule: A11. An import that kept any document writes its description once
    That description is that it is a cascade:DocumentImport and a prov:Activity; the label, the start and the
    association the adapter gave; the runtime that performed the import (N7); prov:used for each kept document; and what
    each says of a state it gave again (cascade:repeatsState, A3). The import's snapshot (N14) is in its file.
    A live pull that retrieved a kept document again is written too, with prov:used that document,
    cascade:retrievedAgainOn and no adapter's association (A1).
    Any other import that kept nothing, every document it brought being one the pod already keeps (A1), writes nothing but
    its audit record (U1), not even its own description.

    Example: an import writes its label, its start, its association and each document it kept
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          { SELECT DISTINCT ?import ?file WHERE {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?file }
            GRAPH ?file { ?import a cascade:DocumentImport ; prov:used ?document }
          } }
          GRAPH ?file {
            { ?import ?predicate ?value FILTER (!isBlank(?value)) }
            UNION
            { ?import prov:qualifiedAssociation/prov:hadPlan/rdfs:label ?value BIND(prov:qualifiedAssociation AS ?predicate) }
          }
        }
        """
      Then it answers:
        | predicate                 | value                                |
        | rdf:type                  | prov:Activity                        |
        | rdf:type                  | cascade:DocumentImport               |
        | rdfs:label                | "Apple Health export"                |
        | prov:startedAtTime        | "2026-01-02T10:00:00Z"^^xsd:dateTime |
        | prov:qualifiedAssociation | "fhir-r4"                            |
        | prov:wasAssociatedWith    | the runtime                          |
        | prov:used                 | the document of allergy "Peanut"     |
        | prov:used                 | the document of allergy "Latex"      |
        | prov:used                 | the document of allergy "Shellfish"  |
        | prov:used                 | the document of allergy "Mango"      |

    Example: a download's import writes its label, its start, its association and the document it kept
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-summary.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          { SELECT DISTINCT ?import ?file WHERE {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:allergy-summary.xml> prov:generated ?file }
            GRAPH ?file { ?import a cascade:DocumentImport ; prov:used ?document }
          } }
          GRAPH ?file {
            { ?import ?predicate ?value FILTER (!isBlank(?value)) }
            UNION
            { ?import prov:qualifiedAssociation/prov:hadPlan/rdfs:label ?value BIND(prov:qualifiedAssociation AS ?predicate) }
          }
        }
        """
      Then it answers:
        | predicate                 | value                                |
        | rdf:type                  | prov:Activity                        |
        | rdf:type                  | cascade:DocumentImport               |
        | rdfs:label                | "C-CDA download"                     |
        | prov:startedAtTime        | "2026-06-07T09:00:00Z"^^xsd:dateTime |
        | prov:qualifiedAssociation | "ccda"                               |
        | prov:wasAssociatedWith    | the runtime                          |
        | prov:used                 | the document "allergy-summary.xml"   |

    Example: a pull's import uses its bundle.json as its one document, and its pull.json as none
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "allergy-pull" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          { SELECT DISTINCT ?import ?file WHERE {
            GRAPH <urn:cascade:steps> { <urn:cascade:step:allergy-pull> prov:generated ?file }
            GRAPH ?file { ?import a cascade:DocumentImport ; prov:used ?document }
          } }
          GRAPH ?file {
            { ?import ?predicate ?value FILTER (!isBlank(?value)) }
            UNION
            { ?import prov:qualifiedAssociation/prov:hadPlan/rdfs:label ?value BIND(prov:qualifiedAssociation AS ?predicate) }
          }
        }
        """
      Then it answers:
        | predicate                 | value                                   |
        | rdf:type                  | prov:Activity                           |
        | rdf:type                  | cascade:DocumentImport                  |
        | rdfs:label                | "FHIR pull"                             |
        | prov:startedAtTime        | "2026-06-08T09:00:00Z"^^xsd:dateTime    |
        | prov:qualifiedAssociation | "fhir-r4"                               |
        | prov:wasAssociatedWith    | the runtime                             |
        | prov:used                 | the document "allergy-pull/bundle.json" |
      And the pod neither names nor stores the document "allergy-pull/pull.json"

  Rule: A12. An entry writes its session's description
    The session is a cascade:HandEntrySession and a prov:Activity, with what else the entry says of it. It starts when the
    person said it: now, unless it is put in with the day it was said or as said on a day no one knows (D1a), and then each revision
    it generates still says when it was written (prov:generatedAtTime), now. Each draft
    becomes a record (N2) with its version and a first revision, at the session's start, generated by the session; a
    draft may be a cascade:RelatedPerson, a person other than the subject, who acts in the pod under that record's IRI.
    A draft named by the IRI of a record the pod holds, entered or imported, is an edit of that record, of the record's
    own kind: its version becomes a revision of it, after each of its current heads as A5 says, at the session's start,
    generated by the session, and every earlier version stays. An edit restating the record's current version writes no
    revision, as A4 says. An edit that types the held record as another kind is refused, and so is a version whose record
    is no draft and no record the pod holds: it is the version of no draft.
    The entry names who asserted its claims, on a prov:qualifiedAssociation in cascade:AuthorRole that is also in
    cascade:PatientRole for the subject and cascade:RelatedPersonRole for a related person; a model asserting in its
    own name is in no person's role. Where the entry says how they know, that association keeps its cascade:basis; the
    pod never supplies one. Where the entry names no association in cascade:EntererRole, the session gets one whose
    prov:agent is whoever runs the pod when the entry is made, as the app says: the subject, unless a step says another
    person runs it, or a model acting in that session. The pod never works the recorder out later.

    Example: an entry writes its session and, for each draft, a record with its version and a first revision
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      When the query is:
        """
        SELECT ?record ?version ?at ?sessionStarted ?sessionLabel ?previous WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:entry> prov:generated ?sessionFile }
          GRAPH <urn:cascade:steps> { <urn:cascade:step:entry> prov:generated ?revisionFile }
          GRAPH ?sessionFile { ?session a prov:Activity, cascade:HandEntrySession ; prov:startedAtTime ?sessionStarted ; rdfs:label ?sessionLabel }
          GRAPH ?revisionFile {
            ?revision a cascade:Revision ; cascade:revisionOf ?record ; cascade:version ?version ; prov:generatedAtTime ?at ;
              prov:wasGeneratedBy ?session .
          }
          OPTIONAL { ?revision prov:wasRevisionOf ?previous }
        }
        """
      Then it answers:
        | record             | version                         | at                                   | sessionStarted                       | sessionLabel                 | previous |
        | allergy "Peanut"   | version 1 of allergy "Peanut"   | "2026-02-01T08:30:00Z"^^xsd:dateTime | "2026-02-01T08:30:00Z"^^xsd:dateTime | "entered in the Cascade app" |          |
        | condition "Asthma" | version 1 of condition "Asthma" | "2026-02-01T08:30:00Z"^^xsd:dateTime | "2026-02-01T08:30:00Z"^^xsd:dateTime | "entered in the Cascade app" |          |

    Example: an entry that names a record the pod holds revises it, after its current revision
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben enters "asthma-resolved" on 2026-02-06 at 09:00
      Then condition "Asthma" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-02-01 at 08:30 | 1       | active          |                     |
        | 2026-02-06 at 09:00 | 2       | resolved        | 2026-02-01 at 08:30 |

    Example: an entry that restates the record's current version writes no revision
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "asthma-resolved" on 2026-02-06 at 09:00
      When Ben enters "asthma-resolved-again" on 2026-02-08 at 09:00
      Then condition "Asthma" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-02-01 at 08:30 | 1       | active          |                     |
        | 2026-02-06 at 09:00 | 2       | resolved        | 2026-02-01 at 08:30 |

    Example: an entry that names no recorder is recorded by whoever runs the pod, the subject until a step names another
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      When the query is:
        """
        SELECT ?asserter ?asserterRole ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:entry> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole , ?asserterRole ; prov:agent ?asserter ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            FILTER (?asserterRole != cascade:AuthorRole)
          }
        }
        """
      Then it answers:
        | asserter | asserterRole        | recorder |
        | Ben      | cascade:PatientRole | Ben      |

    Example: what the coach told Sally, entered while she runs Ben's pod, is the coach's, seen by him, recorded by her
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "family" on 2026-02-01 at 08:10
      And Sally runs Ben's pod
      When Sally enters "sprain-dan-saw" on 2026-02-02 at 18:00
      When the query is:
        """
        SELECT ?asserter ?asserterRole ?basis ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:sprain-dan-saw> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole , ?asserterRole ; prov:agent ?asserter ;
                                          cascade:basis ?basis ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            FILTER (?asserterRole != cascade:AuthorRole)
          }
        }
        """
      Then it answers:
        | asserter | asserterRole              | basis               | recorder |
        | Dan      | cascade:RelatedPersonRole | cascade:SawItHappen | Sally    |

    Example: an entry that names its recorder keeps it, whoever runs the pod
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "family" on 2026-02-01 at 08:10
      When Ben enters "what-sally-wrote-down" on 2026-02-03 at 09:00
      When the query is:
        """
        SELECT ?asserter ?asserterRole ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:what-sally-wrote-down> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole , ?asserterRole ; prov:agent ?asserter ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            FILTER (?asserterRole != cascade:AuthorRole)
          }
        }
        """
      Then it answers:
        | asserter | asserterRole        | recorder |
        | Ben      | cascade:PatientRole | Sally    |

    Example: a model that makes an entry in its own name is its asserter and its recorder, with its version, and no person's role
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "model-asserts" on 2026-02-04 at 10:00
      When the query is:
        """
        SELECT ?name ?version ?recordedByTheModel ?asserterInAPersonsRole WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:model-asserts> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole ; prov:agent ?model ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            ?model a prov:SoftwareAgent ; rdfs:label ?name ; pav:version ?version .
            BIND (?recorder = ?model AS ?recordedByTheModel)
            BIND (EXISTS { ?session prov:qualifiedAssociation [ prov:hadRole ?personsRole ] FILTER (?personsRole IN (cascade:PatientRole, cascade:RelatedPersonRole)) } AS ?asserterInAPersonsRole)
          }
        }
        """
      Then it answers:
        | name                      | version   | recordedByTheModel | asserterInAPersonsRole |
        | "Example assistant model" | "2026-11" | true               | false                  |

    Example: Sally is Ben's mother, since 2015, and reads back with her date
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "family" on 2026-02-01 at 08:10
      When the query is:
        """
        SELECT ?relationship ?since WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:family> prov:generated ?file }
          GRAPH ?file {
            ?version foaf:name "Sally" ; cascade:relationshipToSubject ?relationship ; cascade:relationshipToSubjectSince ?since
          }
        }
        """
      Then it answers:
        | relationship                                               | since             |
        | "MTH"^^<http://terminology.hl7.org/CodeSystem/v3-RoleCode> | "2015"^^xsd:gYear |

    Example: an observation of a number with a unit and one of words are each filed, each an entry of its own
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "observations" on 2026-02-01 at 08:30
      Then the observation entries include these:
        | members                         |
        | observation "Body temperature"  |
        | observation "Limp"              |

  Rule: A13. The pod's creation writes the subject as a cascade:Subject
    With it, the owner's profile, saying only who the owner is, where the pod's root is and where the preferences file
    is, and the preferences file, saying only that it is one and where the owner's type index is. The type index
    registers nothing a runtime works out (A15). The subject acts in the pod under the subject's IRI, which the file of
    each act they take types prov:Person; the profile's person is the Solid identity the pod is found by, and no act's
    agent.

    Example: the pod's creation files its subject
      Given a new pod for Ben on 2026-02-01 at 08:00
      When the query is:
        """
        SELECT ?subject WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:pod> prov:generated ?file }
          GRAPH ?file { ?subject a cascade:Subject }
        }
        """
      Then it answers:
        | subject |
        | Ben     |

  Rule: A14. Some steps are refused, and a refused step writes no revision and no import
    Refused are: an export, a download or a pull no importer recognises, or one its importer cannot read, as an Apple
    Health export whose export.xml it cannot read, a downloaded file that is not well-formed or a pull whose pull.json
    names no FHIR base; a connect whose connect.json names no FHIR base that can be normalised or no client id, whose
    capability.json is no CapabilityStatement, or whose smart-configuration.json is no JSON object; a document no
    adapter of its media type accepts, as a CDA that is not a C-CDA, or one its adapter fails on; a graph holding a statement about no record, version, arrival, document or import; a
    record or draft of a type the pod files nowhere; one import's documents disagreeing on the import's description; an
    entry holding other than one activity; an entry whose activity states a property by which the layout files an
    activity elsewhere than an entry's, or states prov:used of anything but a message the pod holds (A23); and an entry whose draft names a record the pod holds as another kind than it
    is, or names a record the pod does not hold (A12); and a message kept under a name the pod holds as anything else
    or as a message stating something else, or under a name that is no lower-case urn:uuid: (A22).

    Example: a Bridge graph holding a statement about nothing the pod files
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the export "stray-statement" is imported on 2026-06-02 at 09:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: a record of a type the pod files nowhere
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the export "type-filed-nowhere" is imported on 2026-06-03 at 09:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: one import's documents disagreeing on the import's description, so not even the agreeing one is written
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the export "import-disagreement" is imported on 2026-06-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: a downloaded file that is not well-formed
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "not-well-formed.xml" is imported on 2026-06-04 at 10:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: a downloaded CDA that is not a C-CDA, which no adapter accepts
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "not-a-ccda.xml" is imported on 2026-06-04 at 11:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: a pull whose pull.json names no FHIR base
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "pull-without-base" is imported on 2026-06-08 at 10:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: a connect whose connect.json names no client id
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "connect-without-client-id" is made on 2026-06-08 at 08:55
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: an entry holding two activities
      Given a new pod for Finn on 2026-06-01 at 09:00
      When Finn enters "entry-of-two-activities" on 2026-06-05 at 09:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: an entry whose session states prov:used of something that is not a message
      Given a new pod for Finn on 2026-06-01 at 09:00
      When Finn enters "entry-session-filed-elsewhere" on 2026-06-06 at 09:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: an entry whose session states prov:invalidated, which the layout files elsewhere than an entry's
      Given a new pod for Finn on 2026-06-01 at 09:00
      When Finn enters "entry-session-retracting-a-judgment" on 2026-06-06 at 10:00
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: an entry whose session states prov:used of a message the pod does not hold
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "wheezing-from-a-message-not-kept" on 2026-02-04 at 18:01
      Then that step is refused
      And that step wrote no file
      And the pod holds no revision

    Example: an entry that types a record the pod holds as another kind
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben enters "asthma-as-allergy" on 2026-02-06 at 09:00
      Then that step is refused
      And that step wrote no file
      And condition "Asthma" has these revisions:
        | arrived             | version | clinical status | after |
        | 2026-02-01 at 08:30 | 1       | active          |       |

    Example: an entry that names a record the pod does not hold
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben enters "asthma-not-held" on 2026-02-06 at 09:00
      Then that step is refused
      And that step wrote no file

  Rule: A15. No step writes what a runtime works out from the pod's files
    What a runtime works out from the pod's files, a record's current version, its entry and every other derivation, is
    worked out when it is read, and no step writes it into the pod; the type index registers none of it.

    Example: an entry of an allergy and a condition writes no worked-out triple
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      And the query is:
        """
        SELECT ?file WHERE {
          GRAPH <urn:cascade:steps> { ?step prov:generated ?file }
          GRAPH ?file { ?thing ?derived ?value }
          FILTER (?derived IN (cascade:inEntry, cascade:currentRevision, cascade:countsUnderLens))
        }
        """
      Then it answers nothing

  Rule: A16. A connect writes its act and a version of its server's record holding what the server reported
    A connect is a cascade:ConnectToServer and a prov:Activity, named
    as N7 says, started at the step's time. It writes its server's record, named by cascade:ServerNamingRule from
    connect.json's fhirBase and stating that base, normalised, as its cascade:serverBaseUrl, unless the pod holds it;
    and a version of it, with a revision as A2 to A5 say, generated by the connect. The version holds what
    capability.json, the server's CapabilityStatement, says, as the server wrote it: implementation.url as
    cascade:selfAssertedBaseUrl; software.name and software.version as cascade:serverSoftwareName and
    cascade:serverSoftwareVersion; and as cascade:authorizationEndpoint, the authorization_endpoint of
    smart-configuration.json, the server's SMART App Launch 2 discovery document, or, where the connect saved none or it
    names none, the authorize valueUri of the oauth-uris extension on the security of capability.json's first rest
    whose mode is server; each only where it is a string that is not empty. It holds connect.json's clientId as
    cascade:connectClientId. A connect whose version is the one the server's record is
    at writes nothing but its audit record (U1), not even its own description, as an import that kept nothing; a connect with no pull is complete.

    Example: a connect's version holds what the server reported and the client id it was reported to
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "hospital" is made on 2026-06-08 at 08:55
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital> prov:generated ?file }
          GRAPH ?file { ?version prov:specializationOf ?server ; ?predicate ?value }
        }
        """
      Then it answers:
        | predicate                     | value                                                     |
        | prov:specializationOf         | <urn:uuid:4461f3ef-4caf-8a24-93f1-da07a8455cc5>           |
        | cascade:selfAssertedBaseUrl   | "https://fhir.example-hospital.example/api/FHIR/R4/"      |
        | cascade:authorizationEndpoint | "https://login.example-hospital.example/oauth2/authorize" |
        | cascade:serverSoftwareName    | "Example EHR"                                             |
        | cascade:serverSoftwareVersion | "2026.2"                                                  |
        | cascade:connectClientId       | "cascade-app"                                             |

    Example: a connect is an act that generated its server's revision, and names the runtime that performed it
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "hospital" is made on 2026-06-08 at 08:55
      When the query is:
        """
        SELECT ?predicate ?value WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital> prov:generated ?revisionFile, ?actFile }
          GRAPH ?revisionFile { [] cascade:revisionOf ?server ; prov:wasGeneratedBy ?connect }
          GRAPH ?actFile { ?connect ?predicate ?value }
        }
        """
      Then it answers:
        | predicate              | value                                |
        | rdf:type               | prov:Activity                        |
        | rdf:type               | cascade:ConnectToServer              |
        | prov:startedAtTime     | "2026-06-08T08:55:00Z"^^xsd:dateTime |
        | prov:wasAssociatedWith | the runtime                          |

    Example: a server serving no SMART configuration names its authorization endpoint in its CapabilityStatement
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "hospital-without-smart-configuration" is made on 2026-06-08 at 08:55
      When the query is:
        """
        SELECT ?endpoint WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-without-smart-configuration> prov:generated ?file }
          GRAPH ?file { [] prov:specializationOf ?server ; cascade:authorizationEndpoint ?endpoint }
        }
        """
      Then it answers:
        | endpoint                                                 |
        | "https://fhir.example-hospital.example/oauth2/authorize" |

    Example: a connect reporting what its server's record already says writes nothing
      Given a new pod for Finn on 2026-06-01 at 09:00
      And the connect "hospital" is made on 2026-06-08 at 08:55
      When the connect "hospital" is made on 2026-06-09 at 08:55 (hospital-again)
      Then that step wrote no file

    Example: a connect reporting other than its server's record says writes a revision after the record's last
      Given a new pod for Finn on 2026-06-01 at 09:00
      And the connect "hospital" is made on 2026-06-08 at 08:55
      When the connect "hospital-without-smart-configuration" is made on 2026-06-09 at 08:55
      When the query is:
        """
        SELECT ?server WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital> prov:generated ?first }
          GRAPH ?first { ?previous a cascade:Revision ; cascade:revisionOf ?server }
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-without-smart-configuration> prov:generated ?second }
          GRAPH ?second { [] a cascade:Revision ; cascade:revisionOf ?server ; prov:wasRevisionOf ?previous }
        }
        """
      Then it answers:
        | server                                          |
        | <urn:uuid:4461f3ef-4caf-8a24-93f1-da07a8455cc5> |

    Example: a connect after a pull from its server writes a version and a revision, and not the record again
      Given a new pod for Finn on 2026-06-01 at 09:00
      And the pull "allergy-pull" is imported on 2026-06-08 at 09:00
      When the connect "hospital" is made on 2026-06-08 at 09:30
      When the query is:
        """
        SELECT ?written WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital> prov:generated ?file }
          {
            GRAPH ?file { [] prov:specializationOf <urn:uuid:4461f3ef-4caf-8a24-93f1-da07a8455cc5> }
            BIND ("version" AS ?written)
          } UNION {
            GRAPH ?file { [] a cascade:Revision }
            BIND ("revision" AS ?written)
          } UNION {
            GRAPH ?file { [] a cascade:Server }
            BIND ("record" AS ?written)
          }
        }
        """
      Then it answers:
        | written    |
        | "version"  |
        | "revision" |

  Rule: A17. An import writes the record of each server its kept documents name, with no version, when the pod has none
    Each document an import keeps (A10) that states a
    cascade:serverBaseUrl, as a pull's and an Apple Health export's do, names a server: the import writes that server's
    record, named and stating its base as A16 says, with no version, unless the pod holds it. So a server a connect
    wrote is not written again, and a server known only from a document has a record with no version. A base URL that
    cannot be normalised names no server, so the import writes no server record for it and is not refused.

    Example: a pull writes the record of the server it came from, with no version
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "allergy-pull" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?server ?base WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:allergy-pull> prov:generated ?file }
          GRAPH ?file { ?server a cascade:Server ; cascade:serverBaseUrl ?base }
          FILTER NOT EXISTS { ?version prov:specializationOf ?server }
        }
        """
      Then it answers:
        | server                                          | base                                       |
        | <urn:uuid:4461f3ef-4caf-8a24-93f1-da07a8455cc5> | "https://fhir.example-hospital.example/r4" |

    Example: a pull after a connect to its server writes no server record
      Given a new pod for Finn on 2026-06-01 at 09:00
      And the connect "hospital" is made on 2026-06-08 at 08:55
      When the pull "allergy-pull" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?server WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:allergy-pull> prov:generated ?file }
          GRAPH ?file { ?server a cascade:Server }
        }
        """
      Then it answers nothing

  Rule: A18. An import whose source reports states older than it reported before files one finding naming each record that went back
    A live pull is a document that states pav:retrievedBy; two are of one source when both name one transmitter, the same
    agent, or neither names one and both state one cascade:serverBaseUrl, as the ladder reads them (C2). An arrival from a live pull
    that carries a source change time, of a record holding revisions from live pulls of the same source stamped later,
    contradicts each of those. After its revisions and before its act (W1), the import files one
    cascade:FindingForReview whose oa:hasBody is cascade:SourceReportedOlderStates, whose oa:motivatedBy is
    oa:classifying, whose oa:hasTarget is, for each such arrival, the revision holding its state, the one A3 found or
    the one the import wrote, and whose cascade:contradictedEarlierRevision is each revision it contradicts, so naming
    each earlier act and each record that went back. It names no record a finding the pod holds already names with
    each revision the arrival contradicts, acknowledged or not, and is not filed when it would name none: a repeat pull
    of the rolled-back states files nothing. The current pick is unchanged (C2): a state the record held writes
    no revision, and one it never held is written and ranked below the later stamp. A copy by another path, a file, an
    export or a transmitter's, contradicts nothing. It carries no time and names no act, and is named by cascade:FindingNamingRule
    from its triples.

    Example: a pull after the hospital restored a backup files one finding, and shows the later states still
      The restored pull reports the peanut allergy at its first state, which the pod holds, and the latex allergy at a
      state stamped between the first two pulls, which it never held.

      Given a new pod for Finn on 2026-06-01 at 09:00
      And the pull "hospital-first-pull" is imported on 2026-06-08 at 09:00
      And the pull "hospital-second-pull" is imported on 2026-06-15 at 09:00
      When the pull "hospital-restored-pull" is imported on 2026-06-20 at 09:00
      When the query is:
        """
        SELECT ?record ?older ?contradicted WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-restored-pull> prov:generated ?file }
          GRAPH ?file {
            ?finding oa:hasBody cascade:SourceReportedOlderStates ; oa:motivatedBy oa:classifying ;
                     oa:hasTarget ?olderRevision ; cascade:contradictedEarlierRevision ?contradictedRevision
          }
          ?olderRevision cascade:revisionOf ?record ; cascade:version ?older .
          ?contradictedRevision cascade:revisionOf ?record ; cascade:version ?contradicted .
        }
        """
      Then it answers:
        | record                  | older                                | contradicted                         |
        | allergy SNOMED 91935009 | version 1 of allergy SNOMED 91935009 | version 2 of allergy SNOMED 91935009 |
        | allergy "Latex"         | version 3 of allergy "Latex"         | version 2 of allergy "Latex"         |
      And these records have:
        | record                  | field   | value |
        | allergy SNOMED 91935009 | version | 2     |
        | allergy "Latex"         | version | 2     |

    Example: pulling the rolled-back states again names only the record that went back since
      The pull after the restore left out the mango allergy; the next pull returns it at its first state, beside the
      peanut and latex allergies at the states the earlier finding names.

      Given a new pod for Finn on 2026-06-01 at 09:00
      And the pull "hospital-first-pull" is imported on 2026-06-08 at 09:00
      And the pull "hospital-second-pull" is imported on 2026-06-15 at 09:00
      And the pull "hospital-restored-pull" is imported on 2026-06-20 at 09:00
      When the pull "hospital-restored-pull-again" is imported on 2026-06-21 at 09:00
      When the query is:
        """
        SELECT ?record ?older ?contradicted WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-restored-pull-again> prov:generated ?file }
          GRAPH ?file { ?finding oa:hasTarget ?olderRevision ; cascade:contradictedEarlierRevision ?contradictedRevision }
          ?olderRevision cascade:revisionOf ?record ; cascade:version ?older .
          ?contradictedRevision cascade:revisionOf ?record ; cascade:version ?contradicted .
        }
        """
      Then it answers:
        | record          | older                        | contradicted                 |
        | allergy "Mango" | version 1 of allergy "Mango" | version 2 of allergy "Mango" |

    Example: an export of a state older than the one an earlier export holds files nothing
      Apple Health names itself as the transmitter of each export, so each export is a path of its own, and its copy of
      the peanut allergy stamped 4 January, after the export stamped 5 January, is a stale copy.

      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When the export "stale-copy" is imported on 2026-01-08 at 10:00
      When the query is:
        """
        SELECT ?finding WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:stale-copy> prov:generated ?file }
          GRAPH ?file { ?finding a cascade:FindingForReview }
        }
        """
      Then it answers nothing

  Rule: A19. An act whose revisions show the writer's clock behind files one finding, unless an act in its first-parent ancestry filed one no one answered
    A revision's observation time is the writer's own clock when its cascade:observedAsOfBasis (C1) is
    cascade:ObservedFromImportStarted, cascade:ObservedFromEntrySessionStarted or cascade:ObservedFromConnectStarted, or
    is cascade:ObservedFromRetrieved and its document is a live pull (A18). A file's dates are never the writer's clock.
    Three checks run on each revision an act writes, each asking for at least one whole day: one whose observation time
    is the writer's clock and precedes the cascade:observedAsOf of a head it names (prov:wasRevisionOf); one from a live
    pull whose source change time (pav:lastUpdateOn) is after the pull's pav:retrievedOn; and
    one whose basis is cascade:ObservedFromDocumentCreated and whose cascade:observedAsOf is after the act's start, its
    prov:generatedAtTime, as a document made after the import that brought it began. The last two cannot tell a writer's
    slow clock from a fast one of the source or of the document's maker. In these checks a creation time with no time of
    day, or no time zone, counts as the earliest instant it can be, its first instant or its clock time at +14:00, and not
    as C1 ranks it: a document dated today and imported just after midnight in New Zealand would otherwise show a clock a
    day behind that was right.
    After its revisions and before its act (W1), the act files a cascade:FindingForReview whose oa:hasBody is
    cascade:ClockBehind, whose oa:motivatedBy is oa:classifying, whose oa:hasTarget is each revision any of the three checks
    found, and whose cascade:writerClockBehindByAtLeastDays is the greatest whole number of days one of them shows; it
    files none when an act in the first-parent ancestry of its snapshot (cascade:firstParentSnapshot, N14) filed one
    that no person's judgment answers: a cascade:Acknowledged of cascade:ClockBehind naming the act that filed it, or a
    cascade:ClockDiscounted whose member is that act, each standing as C7 reads a person's judgment; an Acknowledged
    of another kind answers nothing here. So a
    writer has one unanswered at a time, and a clock that stays wrong is found once more after each answer; another
    writer's finding, received by a sync, silences nothing. Its name follows cascade:FindingNamingRule.

    Example: a pull on a clock behind the head it revises files a finding of the days between
      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      When the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      When the query is:
        """
        SELECT ?days ?record ?version WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-on-a-clock-behind> prov:generated ?file }
          GRAPH ?file {
            ?finding oa:hasBody cascade:ClockBehind ; oa:motivatedBy oa:classifying ;
                     cascade:writerClockBehindByAtLeastDays ?days ; oa:hasTarget ?revision
          }
          ?revision cascade:revisionOf ?record ; cascade:version ?version .
        }
        """
      Then it answers:
        | days | record           | version                       |
        | 9    | allergy "Sesame" | version 2 of allergy "Sesame" |

    Example: a pull returning a record its source stamped after the pull's own time files a finding
      Given a new pod for Finn on 2026-05-31 at 09:00
      When the pull "hospital-pull-stamped-after-it" is imported on 2026-06-12 at 09:00
      When the query is:
        """
        SELECT ?days ?record WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-stamped-after-it> prov:generated ?file }
          GRAPH ?file { ?finding oa:hasBody cascade:ClockBehind ; cascade:writerClockBehindByAtLeastDays ?days ; oa:hasTarget ?revision }
          ?revision cascade:revisionOf ?record .
        }
        """
      Then it answers:
        | days | record           |
        | 5    | allergy "Sesame" |

    Example: a writer whose earlier act filed a clock finding files no second
      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      And the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      When the pull "hospital-pull-stamped-after-it" is imported on 2026-06-12 at 09:00
      When the query is:
        """
        SELECT ?finding WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-stamped-after-it> prov:generated ?file }
          GRAPH ?file { ?finding a cascade:FindingForReview }
        }
        """
      Then it answers nothing

    Example: a writer whose clock finding the person answered files one more
      Finn discounted the clock of the act that filed the first finding, which answers it.

      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      And the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      And Finn files the judgment "discount-the-clock-behind" on 2026-06-11 at 12:00
      When the pull "hospital-pull-stamped-after-it" is imported on 2026-06-12 at 09:00
      When the query is:
        """
        SELECT ?days ?record WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-stamped-after-it> prov:generated ?file }
          GRAPH ?file { ?finding oa:hasBody cascade:ClockBehind ; cascade:writerClockBehindByAtLeastDays ?days ; oa:hasTarget ?revision }
          ?revision cascade:revisionOf ?record .
        }
        """
      Then it answers:
        | days | record           |
        | 5    | allergy "Sesame" |

    Example: a writer whose clock finding the person acknowledged by its kind files one more
      Finn acknowledged a warning of kind clock behind over the act that filed the first finding, which answers it.

      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      And the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      And Finn files the judgment "acknowledge-the-clock-behind" on 2026-06-11 at 12:00
      When the pull "hospital-pull-stamped-after-it" is imported on 2026-06-12 at 09:00
      When the query is:
        """
        SELECT ?days ?record WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-stamped-after-it> prov:generated ?file }
          GRAPH ?file { ?finding oa:hasBody cascade:ClockBehind ; cascade:writerClockBehindByAtLeastDays ?days ; oa:hasTarget ?revision }
          ?revision cascade:revisionOf ?record .
        }
        """
      Then it answers:
        | days | record           |
        | 5    | allergy "Sesame" |

    Example: a writer whose clock finding the person acknowledged under another kind files no second
      Finn acknowledged a warning of kind matcher judgments no longer reached over the act that filed the first finding, which answers nothing about a clock.

      Given a new pod for Finn on 2026-05-31 at 09:00
      And the pull "hospital-unstamped-pull" is imported on 2026-06-10 at 09:00
      And the pull "hospital-pull-on-a-clock-behind" is imported on 2026-06-11 at 09:00
      And Finn files the judgment "acknowledge-the-clock-behind-under-another-kind" on 2026-06-11 at 12:00
      When the pull "hospital-pull-stamped-after-it" is imported on 2026-06-12 at 09:00
      When the query is:
        """
        SELECT ?finding WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-stamped-after-it> prov:generated ?file }
          GRAPH ?file { ?finding a cascade:FindingForReview }
        }
        """
      Then it answers nothing

    Example: a document made a day after the import that brought it began files a finding
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-a-day-after.xml" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?days ?basis WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:allergy-made-a-day-after.xml> prov:generated ?file }
          GRAPH ?file { ?finding oa:hasBody cascade:ClockBehind ; cascade:writerClockBehindByAtLeastDays ?days ; oa:hasTarget ?revision }
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | days | basis                               |
        | 1    | cascade:ObservedFromDocumentCreated |

  Rule: A20. A pull writes the record of each Organization it holds, and a lab result names the organization that performed it
    An Organization a pull's Bundle holds at the top of an entry, with an id and a fullUrl that is no urn:uuid, is a
    cascade:Organization record named by cascade:OrganizationNamingRule from the pull's fhirBase, normalised,
    Organization and its id, whatever names it, unless another entry holds an Organization with that id, when neither is
    a record. Like any record from a server it states its cascade:sourceUrl, <base>/Organization/<id>, and its
    cascade:sourceRecordId, and its version holds what the resource says, as A2 to A5 write any record's: its name as
    foaf:name, each identifier as org:identifier, typed by its system, and each address and each telecom as a node,
    cascade:address and cascade:contactPoint.
    A lab result from a pull whose performers name one Organization, as Organization/<id> or <base>/Organization/<id>,
    a version's /_history/ dropped, holds that organization's record as prov:wasAttributedTo on its version. The
    reference alone names it, so the result is attributed whether or not the pull holds the Organization, unlike a
    document's interpretation, whose performer names a record only where it resolves to an Organization of the
    document. A reference made from an entry whose fullUrl is a urn:uuid, to an Organization the pull holds under one,
    or to an id two entries hold an Organization under names none, and performers naming two name none. The
    organization is content of the version, so a later pull naming another performer writes a revision of the same
    record. An organization record is never the subject's (M2).

    Example: a pull's Organization is a record named by its server and id, with a version of what it says
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "hospital-pull-with-a-lab" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        PREFIX foaf: <http://xmlns.com/foaf/0.1/>
        PREFIX org: <http://www.w3.org/ns/org#>
        SELECT ?organization ?predicate ?value WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-with-a-lab> prov:generated ?recordFile, ?versionFile }
          GRAPH ?recordFile { ?organization a cascade:Organization }
          GRAPH ?versionFile {
            ?version prov:specializationOf ?organization .
            { ?version ?predicate ?value } UNION { ?version cascade:address ?address . ?address ?predicate ?value }
          }
          FILTER (?predicate NOT IN (prov:specializationOf, cascade:address))
        }
        """
      Then it answers:
        | organization                                    | predicate                   | value                                             |
        | <urn:uuid:7b40ed6a-7e98-86bb-aa22-26e771ea51a3> | foaf:name                   | "Example Hospital Laboratory"                     |
        | <urn:uuid:7b40ed6a-7e98-86bb-aa22-26e771ea51a3> | org:identifier              | "1234567893"^^<http://hl7.org/fhir/sid/us-npi>    |
        | <urn:uuid:7b40ed6a-7e98-86bb-aa22-26e771ea51a3> | cascade:addressText         | "12 Harbour Road, Bellingham, WA 98225"           |

    Example: a pulled lab result's version is attributed to the organization its performer names
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "hospital-pull-with-a-lab" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?organization WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital-pull-with-a-lab> prov:generated ?file }
          GRAPH ?file { [] prov:specializationOf ?lab ; prov:wasAttributedTo ?organization }
          ?lab a cascade:LaboratoryTestResult .
        }
        """
      Then it answers:
        | organization                                    |
        | <urn:uuid:7b40ed6a-7e98-86bb-aa22-26e771ea51a3> |

  Rule: A21. A document names the part each party played on an association of the act that generated it, and is attributed to its author and custodian
    The document's prov:wasGeneratedBy names the act, a blank node with no rdf:type. Each prov:qualifiedAssociation of
    the act names a party as prov:agent and the part it played as prov:hadRole: cascade:AuthorRole,
    cascade:CustodianRole or cascade:TransmitterRole. The document is prov:wasAttributedTo its author and its custodian,
    each by the node its association names, and never to its transmitter. Each writer of the document writes its own
    act, the importer's facts one and a record's mapping another, so a document may carry several, and a reader walks
    prov:wasGeneratedBy/prov:qualifiedAssociation, which does not count them. The act and its associations are kept in
    the document's file with it (A10). No role is on an attribution, since PROV allows a role on none.

    Example: an export's document names its hospital as author and Apple Health as transmitter, and is attributed to the hospital alone
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      When the query is:
        """
        SELECT ?document ?role ?party ?attributed WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?file }
          GRAPH ?file { ?document prov:wasGeneratedBy/prov:qualifiedAssociation ?association .
                        ?association prov:hadRole ?role ; prov:agent ?agent .
                        ?agent rdfs:label ?party
                        BIND (EXISTS { ?document prov:wasAttributedTo ?agent } AS ?attributed) }
          ?revision prov:wasDerivedFrom ?document ; cascade:version/cascade:allergenName "Peanut" .
        }
        """
      Then it answers:
        | document                         | role                    | party              | attributed |
        | the document of allergy "Peanut" | cascade:AuthorRole      | "Example Hospital" | true       |
        | the document of allergy "Peanut" | cascade:TransmitterRole | "Apple Health"     | false      |

  Rule: A22. A message is kept under the name its input gives it, in the conversations folder, and kept again writes nothing
    A message of a conversation, a cascade:ConversationMessage, is a statement, as a note is: one message from one
    speaker at one time. It arrives with its name, which the app, or the runtime on its behalf,
    minted once, and the runtime files it under that IRI
    and gives it no other, as N10 says for a note, in the folder pod-layout.ttl gives a cascade:ConversationMessage,
    with the act that generated it, a blank node in its file unless the act is kept under a name of its own. Kept
    again with the same input (D2 says when two bodies are the same), it writes nothing: the app may send a message twice
    and the pod holds it once, and the runtime fills in no position on a message already kept. Kept under a name the pod
    holds as anything else, or as a message whose statements differ from the input's, in either direction (a position,
    for one), it is refused (A14), as D2 refuses an id the pod names otherwise; so is a name that is no lower-case
    urn:uuid: (D2). It states its conversation (dct:isPartOf), its position
    in the conversation (cascade:positionInConversation), a count from 1 the app, or the runtime on its behalf,
    gives it, its words (rdf:value), when
    it was said (prov:generatedAtTime), and who said it (prov:wasAttributedTo), named again on an association of its act
    in the part they said it in: cascade:PatientRole or cascade:RelatedPersonRole for a person, cascade:AuthorRole for a
    model or an app. A message is never a yes to a write, whatever a conversation said.

    Example: a message is filed under the IRI it arrived with, in the conversations folder, with its position and who said it
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:00
      And the query is:
        """
                SELECT ?message ?conversation ?position ?said ?role ?folder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:i-wheezed-after-football> prov:generated ?file }
          GRAPH ?file {
            ?message a cascade:ConversationMessage ; dct:isPartOf ?conversation ; cascade:positionInConversation ?position ;
                     prov:wasAttributedTo ?said ;
                     prov:wasGeneratedBy/prov:qualifiedAssociation [ prov:agent ?said ; prov:hadRole ?role ] .
          }
          BIND (STRBEFORE(STRAFTER(STR(?file), "https://pod.example/"), "/") AS ?folder)
        }
        """
      Then it answers:
        | message                                         | conversation                                    | position | said | role                | folder          |
        | <urn:uuid:6a1f0d84-2c3b-4e97-8b5a-d4c2f9e1a736> | <urn:uuid:3e9a7c15-58d2-4b6f-a0c4-91d2e6b8f357> | 1        | Ben  | cascade:PatientRole | "conversations" |

    Example: a message kept again writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:00
      When Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:02 (again)
      Then that step wrote no file

    Example: a message kept under the name of one the pod holds, with other words, is refused
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:00
      When Ben keeps the message "i-wheezed-after-football-in-other-words" on 2026-02-04 at 18:02
      Then that step is refused
      And that step wrote no file

    Example: a message kept under a name that is no lower-case urn:uuid: is refused
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben keeps the message "i-wheezed-after-football-under-a-web-address" on 2026-02-04 at 18:00
      Then that step is refused
      And that step wrote no file

  Rule: A23. What is written because of a conversation names each message it came from: its act states prov:used of each
    The act that writes an entry, a judgment or a note states prov:used of each message it came from: an entry's
    session, a prov:Activity in the entry's file, or the act that generated a judgment or a note, a blank node in its
    file. This is how the thing came to be, and no argument for it: a record that supports a claim is a
    cascade:SupportsLink, a statement of its own. An entry's session may state prov:used of messages the pod holds and
    of nothing else (A14), and it is filed where every entry's session is, since the layout files an import because it
    is a cascade:DocumentImport, never because it states prov:used. A reader that finds an import by what it used reads
    its class too. A note may be about a message, as it may be about a record or another note.

    Example: an entry made from two messages names both, and its session is filed with the sessions
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:00
      And Ben keeps the message "shall-i-add-wheezing" on 2026-02-04 at 18:00
      When Ben enters "wheezing-from-the-conversation" on 2026-02-04 at 18:01
      And the query is:
        """
        SELECT ?message ?folder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:wheezing-from-the-conversation> prov:generated ?file }
          GRAPH ?file { ?session a cascade:HandEntrySession ; prov:used ?message }
          BIND (REPLACE(STRAFTER(STR(?file), "https://pod.example/"), "^([^/]+/[^/]+)/.*$", "$1") AS ?folder)
        }
        """
      Then it answers:
        | message                                         | folder                  |
        | <urn:uuid:6a1f0d84-2c3b-4e97-8b5a-d4c2f9e1a736> | "provenance/activities" |
        | <urn:uuid:d07b52e9-91a6-4f3c-b8e2-5c7a3f10d6e4> | "provenance/activities" |
      And these records have:
        | record                              | field   | value |
        | condition "Wheezing after football" | version | 1     |

    Example: a note about a message names it as what its act used
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben keeps the message "i-wheezed-after-football" on 2026-02-04 at 18:00
      And Ben keeps the message "shall-i-add-wheezing" on 2026-02-04 at 18:00
      When Ben files the note "about-the-offer" on 2026-02-04 at 18:05
      And the query is:
        """
        SELECT ?note ?about ?used WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:about-the-offer> prov:generated ?file }
          GRAPH ?file { ?note oa:hasTarget ?about ; prov:wasGeneratedBy/prov:used ?used }
        }
        """
      Then it answers:
        | note                                            | about                                           | used                                            |
        | <urn:uuid:8e1a4c7d-3b92-4f05-a6d8-c2f9b0e7153a> | <urn:uuid:d07b52e9-91a6-4f3c-b8e2-5c7a3f10d6e4> | <urn:uuid:d07b52e9-91a6-4f3c-b8e2-5c7a3f10d6e4> |

    Example: an import is filed with the imports because it is one
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      And the query is:
        """
        SELECT DISTINCT ?folder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?file }
          GRAPH ?file { ?import a cascade:DocumentImport }
          BIND (REPLACE(STRAFTER(STR(?file), "https://pod.example/"), "^([^/]+/[^/]+)/.*$", "$1") AS ?folder)
        }
        """
      Then it answers:
        | folder               |
        | "provenance/imports" |

  Rule: A24. An import writes the record of each specimen it holds, and a link to a specimen or an order it lacks names the record and writes none
    A FHIR Specimen, or the specimen/specimenRole of a C-CDA result, Result Organizer or procedure, is a cascade:Specimen
    record of its own, arriving as any record does (A2 to A5). The result, the report or the procedure that names it
    states cascade:specimen, the specimen's record. The link stays on the version that states it: a specimen of a report
    is not written onto its results, and a read that shows one there says which report it is from
    (api/entry.schema.json, `specimens`).

    The reference alone gives the record's name, so a result that names a Specimen its import does not hold states the
    link and no Specimen version is written: a later import that holds it writes the record the link already names. An
    order is named so by cascade:basedOn, whether or not the pod has a class for it.

    A C-CDA result is written as the class its source gives it: a cascade:LaboratoryTestResult only where its
    sdtc:category, or its organizer's, says laboratory, and else a cascade:Observation with a cascade:observationCategory
    for each category its source states, and none only where the source states none. The import reads no table to decide
    it (A15; currency.feature, C11).

    No example here shows this rule: no scripted input holds a specimen. The adapters' fixtures do.
