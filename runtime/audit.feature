Feature: Audit records
  What a runtime records of each write an app makes, apart from attribution: a write's statements say who said them and
  who wrote them down (A12, N10), and its audit record says what happened, as FHIR keeps AuditEvent apart from
  Provenance. In an example the runtime's clock reads the step's time, and the person who runs the pod is the
  requesting person of the session each of their steps writes on, an import and a connect among them.

  Rule: U1. Every write call makes exactly one audit record, a refused call and a retry included
    A write call is enter, judge, annotate, retract, import or connect, each made on a session that names the
    requesting person, or no one, and the app; a runtime's own paths to them are write calls too, so each step that
    enters an entry, files a judgment, a note or a retraction, writes what a person said yes to a model proposing,
    imports an export, a download or a pull, or makes a connect makes one. No other step does: a matcher run, which is
    the pod's own act, an open, a sync, the pod's creation and a reference version's arrival make none, and nor does a
    proposal no one said yes to, which calls nothing.

    The record is a cascade:WriteAuditRecord the runtime fills in itself, taking nothing of it from the call's body: the
    call (cascade:auditAction); whether it succeeded or was refused (cascade:auditOutcome) and, refused, why
    (cascade:auditRefusedBecause), as the call answered; the session's requesting person
    (cascade:auditRequestingPerson), if it names one; the app, by its package URL (cascade:auditApp); the runtime, as N7
    names it (cascade:auditObserver); the pod's subject (cascade:auditPatient); each thing the call wrote
    (cascade:auditEntity), which of an import is the import and each document it kept and of a connect the connect,
    never the records they wrote; when it recorded the call, by its own clock (cascade:auditRecorded), whatever day the body says the thing was said (D1a); the id the call carried
    (cascade:auditCallId); and the digest of its body (cascade:auditRequestBodyDigest). The person and the app are as
    the app declared them, and nothing is authenticated. It changes no attribution: who said a thing and who wrote it
    down are what the statements written say.

    A refused call writes nothing but its record, which names nothing written, and so does an import that kept nothing
    or a connect that wrote nothing (A11, A16), which succeeded. A retry of an enter, a judge, an annotate or a
    retract, the same call with the same id and the same body digest, writes nothing but its record too: it succeeded, and
    names what its first attempt wrote.
    Where the id names something in the pod and no record carries it (a crash came between the write and its record),
    there is no digest to compare: the runtime works out the files the body would write, and where they are all
    already there the call is a retry, answered from what they hold and writing its record alone; otherwise it is
    refused. An import's or a connect's id names nothing in the pod (N7) and is recorded, never compared: each such
    call is a new call, and a repeat of the same files keeps nothing (A1, A11) and its record names nothing, or, of a live pull whose
    document gives no date, that call's import alone. The digest is of the body as
    cascade:auditRequestBodyDigest says, a call with no body, or one that cannot be written as I-JSON, having the
    digest of no bytes, and being refused; an import's and a connect's body is its files, each as its digest.
    The record is named by N17 and filed where pod-layout.ttl files a cascade:WriteAuditRecord. It is no act, so it
    leaves no snapshot (N14), and it is written after every other file of its step (W1): a runtime that stops between
    the two leaves the write done and no record of it, and writes none later; a retry of that write makes its own.
    queries/reads/audit.rq lists the records, newest first.

    Example: each write call makes one audit record, requested by whoever runs the pod, and no other step makes any
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "family" on 2026-02-01 at 08:40
      And Ben files the note "question-for-the-visit" on 2026-02-03 at 09:00
      And Ben files the judgment "withdraw-the-question" on 2026-02-04 at 09:00
      And Sally runs Ben's pod
      When Sally files the judgment "sally-agrees-with-the-peanut-allergy" on 2026-02-05 at 18:00
      And the query is:
        """
        SELECT ?step ?action ?outcome ?requestedBy ?patient (COUNT(DISTINCT ?audit) AS ?records) WHERE {
          GRAPH <urn:cascade:steps> { ?step prov:generated ?file }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome ;
                          cascade:auditRequestingPerson ?requestedBy ; cascade:auditPatient ?patient }
        }
        GROUP BY ?step ?action ?outcome ?requestedBy ?patient
        """
      Then it answers:
        | step                                                    | action                    | outcome                    | requestedBy | patient | records |
        | <urn:cascade:step:entry>                                | cascade:EnterWriteCall    | cascade:WriteCallSucceeded | Ben         | Ben     | 1       |
        | <urn:cascade:step:family>                               | cascade:EnterWriteCall    | cascade:WriteCallSucceeded | Ben         | Ben     | 1       |
        | <urn:cascade:step:question-for-the-visit>               | cascade:AnnotateWriteCall | cascade:WriteCallSucceeded | Ben         | Ben     | 1       |
        | <urn:cascade:step:withdraw-the-question>                | cascade:RetractWriteCall  | cascade:WriteCallSucceeded | Ben         | Ben     | 1       |
        | <urn:cascade:step:sally-agrees-with-the-peanut-allergy> | cascade:JudgeWriteCall    | cascade:WriteCallSucceeded | Sally       | Ben     | 1       |

    Example: an entry's audit record names each record it wrote, the runtime, an app's package and the time it was made
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      And the query is:
        """
        SELECT ?entity ?observer ?atTheStep ?byAPackage ?callId ?digested WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:entry> prov:generated ?file }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditEntity ?entity ; cascade:auditObserver ?observer ;
                          cascade:auditRecorded ?recorded ; cascade:auditApp ?app ; cascade:auditCallId ?callId ;
                          cascade:auditRequestBodyDigest ?digest }
          BIND (?recorded = "2026-02-01T08:30:00Z"^^xsd:dateTime AS ?atTheStep)
          BIND (STRSTARTS(STR(?app), "pkg:") AS ?byAPackage)
          BIND (STRSTARTS(STR(?digest), "ni:///sha-256;") AS ?digested)
        }
        """
      Then it answers:
        | entity             | observer    | atTheStep | byAPackage | callId                                          | digested |
        | allergy "Peanut"   | the runtime | true      | true       | <urn:uuid:ee6c4455-4446-4a5a-b28b-dedf744f4c01> | true     |
        | condition "Asthma" | the runtime | true      | true       | <urn:uuid:ee6c4455-4446-4a5a-b28b-dedf744f4c01> | true     |

    Example: a refused entry writes nothing but its audit record, which says why and names nothing written
      Given a new pod for Finn on 2026-06-01 at 09:00
      When Finn enters "entry-of-two-activities" on 2026-06-05 at 09:00
      Then that step is refused
      And that step wrote no file
      When the query is:
        """
        SELECT ?action ?outcome ?requestedBy ?saysWhy ?namesNothing WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:entry-of-two-activities> prov:generated ?file }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome ;
                          cascade:auditRequestingPerson ?requestedBy }
          BIND (EXISTS { GRAPH ?file { ?audit cascade:auditRefusedBecause ?why } } AS ?saysWhy)
          BIND (NOT EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?entity } } AS ?namesNothing)
        }
        """
      Then it answers:
        | action                 | outcome                  | requestedBy | saysWhy | namesNothing |
        | cascade:EnterWriteCall | cascade:WriteCallRefused | Finn        | true    | true         |

    Example: an import's audit record names the import and each document it kept, never a record, and its files' digest
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      And the query is:
        """
        SELECT ?action ?outcome ?requestedBy ?namesTheImport ?namesEachDocumentItKept ?namesNothingElse ?digest
               (COUNT(DISTINCT ?audit) AS ?records) WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:first-export> prov:generated ?file , ?importFile }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome ;
                          cascade:auditRequestingPerson ?requestedBy ; cascade:auditRequestBodyDigest ?digest }
          GRAPH ?importFile { ?import a cascade:DocumentImport }
          BIND (EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?import } } AS ?namesTheImport)
          BIND (NOT EXISTS {
            GRAPH ?importFile { ?import prov:used ?document }
            FILTER NOT EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?document } }
          } AS ?namesEachDocumentItKept)
          BIND (NOT EXISTS {
            GRAPH ?file { ?audit cascade:auditEntity ?entity }
            FILTER (?entity != ?import)
            FILTER NOT EXISTS { GRAPH ?importFile { ?import prov:used ?entity } }
          } AS ?namesNothingElse)
        }
        GROUP BY ?action ?outcome ?requestedBy ?namesTheImport ?namesEachDocumentItKept ?namesNothingElse ?digest
        """
      Then it answers:
        | action                  | outcome                    | requestedBy | namesTheImport | namesEachDocumentItKept | namesNothingElse | digest                                                      | records |
        | cascade:ImportWriteCall | cascade:WriteCallSucceeded | Ada         | true           | true                    | true             | <ni:///sha-256;jfd3KijoitpO3qX5JUTDtNWWfgJxV7ISYuvaRs_DkDk> | 1       |

    Example: a connect's audit record names the connect alone, requested by whoever runs the pod
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "hospital" is made on 2026-06-08 at 08:55
      And the query is:
        """
        SELECT ?action ?outcome ?requestedBy ?namesTheConnect ?namesNothingElse ?digest WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:hospital> prov:generated ?file , ?actFile }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome ;
                          cascade:auditRequestingPerson ?requestedBy ; cascade:auditRequestBodyDigest ?digest }
          GRAPH ?actFile { ?connect a cascade:ConnectToServer }
          BIND (EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?connect } } AS ?namesTheConnect)
          BIND (NOT EXISTS {
            GRAPH ?file { ?audit cascade:auditEntity ?entity }
            FILTER (?entity != ?connect)
          } AS ?namesNothingElse)
        }
        """
      Then it answers:
        | action                   | outcome                    | requestedBy | namesTheConnect | namesNothingElse | digest                                                      |
        | cascade:ConnectWriteCall | cascade:WriteCallSucceeded | Finn        | true            | true             | <ni:///sha-256;dbSqzvWD6jQ2o1Wl6vald2V3TAxxeFW7yTARFEhCAXY> |

    Example: a refused import writes nothing but its audit record, which says why and names nothing written
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "not-a-ccda.xml" is imported on 2026-06-04 at 11:00
      Then that step is refused
      And that step wrote no file
      When the query is:
        """
        SELECT ?action ?outcome ?requestedBy ?saysWhy ?namesNothing WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:not-a-ccda.xml> prov:generated ?file }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome ;
                          cascade:auditRequestingPerson ?requestedBy }
          BIND (EXISTS { GRAPH ?file { ?audit cascade:auditRefusedBecause ?why } } AS ?saysWhy)
          BIND (NOT EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?entity } } AS ?namesNothing)
        }
        """
      Then it answers:
        | action                  | outcome                  | requestedBy | saysWhy | namesNothing |
        | cascade:ImportWriteCall | cascade:WriteCallRefused | Finn        | true    | true         |

    Example: an import that kept nothing succeeded, and its audit record names nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When the export "same-bytes" is imported on 2026-01-03 at 10:00
      Then that step wrote no file
      When the query is:
        """
        SELECT ?action ?outcome ?namesNothing WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:same-bytes> prov:generated ?file }
          GRAPH ?file { ?audit a cascade:WriteAuditRecord ; cascade:auditAction ?action ; cascade:auditOutcome ?outcome }
          BIND (NOT EXISTS { GRAPH ?file { ?audit cascade:auditEntity ?entity } } AS ?namesNothing)
        }
        """
      Then it answers:
        | action                  | outcome                    | namesNothing |
        | cascade:ImportWriteCall | cascade:WriteCallSucceeded | true         |
