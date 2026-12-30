Feature: Short references
  How a thing in a pod is cited in a few characters, in a model's prompt and answer and on an app's screen, so that two
  runtimes cite the same thing alike and a citation can be checked against a rule. (Not "references" as the reference
  tables are: those are the matcher's tables.) A reference names the kind of thing it points at and carries the start of
  the thing's own name, and a pod holds no reference: it holds full names (R4). tests/vectors/references/vectors.json
  holds the vectors every implementation reproduces: the kind words, the references the grammar accepts and refuses,
  the id each name gives and the names with none, and the pairs of names that clash.

  The kinds of the conversation, msg and conv, which vocabulary #699 brought, have no short reference yet: they are no
  kinds here (R2), and a reference that begins with either is not valid.

  Each pod starts empty, at https://pod.example/, with one person as its subject (scripted-input/people.ttl). Ada
  imports Apple Health exports of four allergies from one hospital. Ben enters a peanut allergy and an asthma by hand,
  and files a question for a visit. Cleo files judgments of her own.

  Rule: R1. A reference is a kind, a marker where its kind has one, and an id
    A reference is written, in lower case and as the whole text, as

        reference  =  kind [ "@" marker ] ":" id
        kind       =  one of R2's words: lower-case letters, in words joined by hyphens
        marker     =  "r" | "v" | "e"
        id         =  12 characters of 0-9 and a-f

    A marker is written exactly where R2 says its kind takes one. Anything round a reference, a space or a line break
    included, is not part of it. tests/vectors/references/vectors.json lists references that are valid and texts that
    are not, each with its reason.

    Example: a record, one of its versions and its entry are each cited by the kind, a marker and an id
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      Then these are referred to:
        | thing                           | name                                                                               | reference                |
        | allergy "Peanut"                | urn:uuid:25a4876c-740b-8654-81ef-adf78e45f6d2                                      | allergy@r:25a4876c740b   |
        | version 1 of allergy "Peanut"   | ni:///sha-256;mlP4M3MU6FDEoeHJF6GRr-LuhBzOMUoqUdvgpoWlI18                          | allergy@v:9a53f8337314   |
        | the entry of allergy "Peanut"   | urn:cascade:entry:41376997974dcb3777b31b01497c40fec8733df5237ad4ea7bf48473c007f06d | allergy@e:41376997974d   |
        | condition "Asthma"              | urn:uuid:58858af9-286c-8630-9711-c04ea178bf2e                                      | condition@r:58858af9286c |
        | version 1 of condition "Asthma" | ni:///sha-256;yxMHROzm5nKt316d0UTtdz7zZREMPszlUlDd1guPhes                          | condition@v:cb130744ece6 |

  Rule: R2. A kind is the word of a class a pod cites, and only a clinical record's kind takes a marker
    A class's word is its cascade:refKind in ontologies/cascade.ttl. A clinical record is one of the sixteen classes of
    queries/derivations/records.rq. Each such kind takes a marker, and is cited with one: `@r` for the record, one
    source's account of one thing, `@v` for one version of it, `@e` for its entry, the records the pod groups as one
    thing. The words are allergy (cascade:AllergyOrIntolerance), condition (cascade:ProblemOrDiagnosis), immunization
    (cascade:Vaccination), procedure (cascade:MedicalProcedure), medication (cascade:PrescribedOrReportedMedication),
    lab-result (cascade:LaboratoryTestResult), observation (cascade:Observation), variant
    (cascade:GeneticVariantFinding), variant-interpretation (cascade:VariantInterpretation), report
    (cascade:DiagnosticReport), note (cascade:ClinicalNoteOrDocument), dispense (cascade:MedicationDispense), specimen
    (cascade:Specimen), family-history (cascade:FamilyMemberHistory), encounter (cascade:HealthcareEncounter) and
    practitioner (cascade:HealthcarePractitioner).

    The word is of the class the record is stored as, and never of what a read works out: a C-CDA result whose source
    gives no category is a cascade:Observation, so it is cited as observation@r even where its LOINC code's class says it
    is a laboratory's (currency.feature, C11), and its citation does not change when a table does. An entry that holds a
    lab result and an observation (matcher.feature, M3) is cited as lab-result@e, since one of its records is one.

    A thing that is never revised takes no marker: judgment (cascade:Judgment), annotation (oa:Annotation, the free text
    a person or a model adds, never `note`, which is the clinical kind), person (cascade:Subject and cascade:RelatedPerson,
    one word for both), patient-profile (cascade:PatientProfile, a source's description of the person, which About and
    NotAbout take as their member), organization (cascade:Organization), revision (cascade:Revision, an arrival of a
    record, which Before takes) and doc. A patient profile and an organization are cited whole, never by one of their
    versions, and a revision is never itself revised. A doc is a source
    document: a prov:Entity named by cascade:DocumentNamingRule (N5) and filed in provenance/documents/ (pod-layout.ttl).
    It has no class of its own, so it has no cascade:refKind, and no other thing is cited as one. A server has
    no kind, and no reference.

    Example: a note a person filed, a judgment and the people carry a kind and an id, and no marker
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "family" on 2026-02-01 at 08:40
      And Ben files the note "question-for-the-visit" on 2026-02-03 at 09:00
      And Sally runs Ben's pod
      When Sally files the judgment "sally-agrees-with-the-peanut-allergy" on 2026-02-04 at 18:00
      Then these are referred to:
        | thing                                  | name                                          | reference               |
        | the note "question-for-the-visit"      | urn:uuid:0b664034-d65f-4afe-bfba-06def43af1a6 | annotation:0b664034d65f |
        | "sally-agrees-with-the-peanut-allergy" | urn:uuid:d356363e-e8cb-4420-93f8-1846894d87f2 | judgment:d356363ee8cb   |
        | Ben                                    | urn:uuid:7c2d9e41-5a8b-4f36-b0e2-9d1a4c6f8e53 | person:7c2d9e415a8b     |
        | Sally                                  | urn:uuid:143730b3-312d-8238-842b-750e73ed9da6 | person:143730b3312d     |

    Example: a patient profile and a revision carry a kind and an id, and no marker
      Cleo's export names a patient profile as the patient of each allergy it holds. The profile is named as its source
      names it, by a `urn:uuid:`. A revision is named from its own triples (N4), by a hash that depends on the run through
      the import's ID, so its row gives its kind and no name: its id is the one R3 works out of whatever name it has.

      Given a new pod for Cleo on 2026-03-01 at 09:00
      When the export "first-export" is imported on 2026-03-02 at 10:00
      Then these are referred to:
        | thing                                                     | name                                          | reference                    |
        | the patient profile of allergy RxNorm 2670 from codeine-1 | urn:uuid:dccb6776-d640-88e5-a7b3-7e2e1b860abe | patient-profile:dccb6776d640 |
      And these are referred to by the id of their names:
        | thing                                            | kind     |
        | revision 1 of allergy RxNorm 2670 from codeine-1 | revision |

  Rule: R3. An id is the first 12 characters of the hex of the thing's own name
    The name is read in one of three forms, and a thing named otherwise has no reference:
    - `urn:uuid:` and a UUID, as a record, a patient profile (named as a record is: its source's adapter names it, N1), a
      judgment, a note and a person are named: the UUID's 32 hex digits, without its hyphens.
    - `ni:///sha-256;` and 43 characters of base64url, as a version (N3), a revision (N4) and a document (N5) are named:
      the 32 bytes the characters decode to, as hex. The id is not the first characters of the text.
    - `urn:cascade:entry:` and 64 hex digits (N13): the digits, as they are.
    Hex is written in lower case, so a UUID written in capitals gives the id of the same UUID in lower case. A name of
    one of these forms that is not written exactly so (a UUID of 31 digits, a padded or a 42-character hash, an entry's
    hash in capitals) has no reference. The id is worked out from the name, never made up: one thing has the same
    reference in every runtime and on every run. tests/vectors/references/vectors.json holds names and the id of each.

    Example: a record's id is its UUID's first digits, and a document's the first bytes of its hash, not the first characters of its name
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      Then these are referred to:
        | thing                            | name                                                      | reference              |
        | allergy "Peanut"                 | urn:uuid:beaefb13-def8-8f7f-882d-eff4a1ee11d9             | allergy@r:beaefb13def8 |
        | the document of allergy "Peanut" | ni:///sha-256;K96dQ7NMCx_qaokgjdYAocBi7_dSJVtKQmYSfWR4rRc | doc:2bde9d43b34c       |
        | the document of allergy "Mango"  | ni:///sha-256;BMVJZrtTlT-XS2y6CvRWFW3r9Pi9GmNMlC-jzs1doZs | doc:04c54966bb53       |

  Rule: R4. A reference is text only
    A pod holds full names. A reference is what an app, a prompt or an answer carries, and it never appears in a file of
    the pod, in Turtle or in a SPARQL query.

    No example can show this rule, because what it forbids is in no file an example reads.

  Rule: R5. An entry's reference can go stale
    An entry's name follows its least member (N13), so when entries split or merge, a reference with `@e` stops pointing
    at anything. A reference that has to last is a record's, `@r`, or a version's, `@v`.

    No example can show this rule, because an example names an entry by a record it holds, never by a name that no
    longer is one.

  Rule: R6. Two things of one kind that share an id are a clash, and neither reference points at anything
    A clash is two things with one kind, one marker where the kind has one, and one id, whose names differ: the
    subject and a related person, both person, are two things of one kind. A reference made of an id under two kinds,
    or under two markers of one kind, is no clash. Both references of a clash point at nothing, and a runtime reports
    the clash as a fault. A clash never refuses an import or a step: the name its source or its app gave a thing is
    fixed, and the thing is written under it.

    No example can show this rule, because the step that reads references reads what the pod holds of each thing, and
    a pair of names with one id is a fault of the pod as a whole. tests/vectors/references/vectors.json holds pairs of
    names that clash and references that do not.
