Feature: Medication lifecycle

  Each pod starts empty, at https://pod.example/, with one person as its subject (scripted-input/people.ttl). Ben
  enters fifteen medications, each named by the status it states: a FHIR code in capitals, an abbreviation, none, a
  blank one, FHIR codes, the HL7 v3 ActStatus codes a C-CDA medication activity carries, a synonym, phrases, run-together text and text
  nothing matches. He also enters five dispenses, each named by the status it states. Gus enters the medications whose
  dates L4 reads.

  Rule: L1. A medication record's status, and so its entry's, is classed active, stopped, paused, unknown or entered-in-error by the first step of this order that holds
    Each record in an entry is classed by the status of its own current version, derived as
    cascade:currentVersionStatusLifecycle, which a rule reads. The entry has the class of the member it takes its status
    from, and is unknown when no member gives one. The class is the concept of cascade:MedicationLifecycle the entry
    shows, derived as cascade:statusLifecycle. The rows each step reads, and the precedence of step 5, are in
    queries/derivations/medication-lifecycles.rq.

    1. The key is the status lower-cased, each run of other characters than a-z and 0-9 made one space, and trimmed. A
       key also equals a row's text when both agree with their spaces removed.
    2. A blank or absent status is FHIR's data-absent-reason unknown: class unknown. The status of a FHIR resource is
       1..1, so an absent one is not known, not ended.
    3. A key equal to a code of FHIR R4's MedicationRequest.status or MedicationStatement.status has that code's class:
       active is active; completed, stopped, cancelled and not-taken are stopped; on-hold is paused; draft, intended and
       unknown are unknown; entered-in-error is entered-in-error.
    4. A key equal to a synonym has the class of the FHIR code the synonym means. A C-CDA's statuses are HL7 v3
       ActStatus codes, which the C-CDA on FHIR ConceptMap CF-MedicationStatus maps to FHIR's: active to active,
       suspended to on-hold, aborted to stopped, completed to completed and nullified to entered-in-error; held, new,
       cancelled, normal and obsolete it leaves unmapped, but held is a synonym of on-hold, cancelled is FHIR's own
       code, and the rest are step 6. The status is not told from where it came: a FHIR code or synonym is that, whoever
       wrote it.
    5. A key that contains fragments has the most conservative class among them, in the order entered-in-error, stopped,
       paused, unknown, active.
    6. Any other status is unknown.

    A negated hold, as "no longer on hold", is not read: no order of fragments reads it right, and it is classed stopped.

    Background:
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "medication-statuses" on 2026-02-01 at 08:30

    Example: step 1, the status is read in lower case without punctuation, and with its spaces removed
      Then these entries have these statuses:
        | record                       | status  |
        | medication "status: ON-HOLD" | paused  |
        | medication "status: d/c"     | stopped |

    Example: step 2, an absent or a blank status is unknown
      Then these entries have these statuses:
        | record                     | status  |
        | medication "status: none"  | unknown |
        | medication "status: blank" | unknown |

    Example: step 3, a FHIR status code has its own class
      Then these entries have these statuses:
        | record                         | status  |
        | medication "status: completed" | stopped |
        | medication "status: draft"     | unknown |

    Example: step 4, a synonym has its code's class, as does a C-CDA status the ConceptMap maps
      Then these entries have these statuses:
        | record                            | status           |
        | medication "status: discontinued" | stopped          |
        | medication "status: aborted"      | stopped          |
        | medication "status: nullified"    | entered-in-error |
        | medication "status: suspended"    | paused           |

    Example: step 5, a fragment gives the most conservative class, so a medication no longer taken is stopped, however its words are run together
      Then these entries have these statuses:
        | record                                | status  |
        | medication "status: no longer taking" | stopped |
        | medication "status: NotActive"        | stopped |
        | medication "status: currently taking" | active  |

    Example: step 6, text nothing matches is unknown, as is a C-CDA status the ConceptMap leaves unmapped
      Then these entries have these statuses:
        | record                            | status  |
        | medication "status: see pharmacy" | unknown |
        | medication "status: new"          | unknown |

  Rule: L2. A pharmacy's dispense is classed completed, in progress, not completed, unknown or entered-in-error by its own status, and never by L1
    Each dispense in an entry is classed by the status of its own current version, derived as
    cascade:currentVersionStatusLifecycle, and the entry has the class of the member it takes its status from, or unknown
    when no member gives one, as cascade:statusLifecycle. The classes are the
    concepts of cascade:MedicationDispenseLifecycle. The key is the status lower-cased with every character other than
    a-z and 0-9 removed. FHIR R4's MedicationDispense.status codes have these classes: completed is completed;
    preparation, in-progress and on-hold are in progress; cancelled, declined and stopped are not completed;
    entered-in-error is entered-in-error; unknown is unknown. An absent status, and any other, is unknown. A completed
    dispense is a fill picked up: it never reads as a stopped medication, and no course ends by it.

    Background:
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "medication-dispense-statuses" on 2026-02-01 at 08:30

    Example: a FHIR dispense status has its own class, read without case or punctuation, and an absent or other status is unknown
      Then these entries have these statuses:
        | record                           | status        |
        | dispense "dispense: completed"   | completed     |
        | dispense "dispense: In Progress" | in-progress   |
        | dispense "dispense: stopped"     | not-completed |
        | dispense "dispense: none"        | unknown       |
        | dispense "dispense: picked up"   | unknown       |

  Rule: L3. A person's standing answer to "are you taking this?" shows beside the medication entry's status, and never changes it
    A medication's entry shows the answer a person's judgment of the verdict Taking, StoppedTaking or NotSureIfTaking
    gives over any of its members (D4), when one stands: the answer as a word (taking, stoppedTaking, notSureIfTaking),
    who said it, when, and the judgment. queries/reads/entries.rq gives the entry's own answer, and queries/reads/entry.rq
    every answer that stands. An answer stands while its judgment counts under the lens: one taken back, or replaced by
    a judgment that no act has taken back, does not stand, and a judgment taken back replaces nothing, so an answer taken back brings
    back the one it replaced. The entry's own answer is the newest by when it was said; of two said at the same moment,
    the one whose judgment's name is the greater as text. The entry's status is what its sources say, as L1 reads it: an
    answer never changes it, nor the entry's lifecycle class.

    Background:
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      And Ben writes "judge-taking-ventolin" on 2026-02-02 at 09:00
      And Ben writes "judge-stopped-taking-ventolin" on 2026-03-02 at 09:00

    Example: the entry shows the newest answer, with who said it and when, and its status is still what its source says
      Ben's answer that he is taking Ventolin was replaced by the one that he stopped, so only the second stands.

      Then the entry of medication "Ventolin" shows:
        | field                  | value                                        |
        | status                 | unknown                                      |
        | taking answer          | stoppedTaking                                |
        | taking answer said by  | Ben                                          |
        | taking answer at       | 2026-03-02 at 09:00                          |
        | taking answer judgment | the judgment "judge-stopped-taking-ventolin" |

    Example: an answer taken back is gone, and the answer it replaced stands again until that is taken back too
      When Ben writes "retract-the-stopped-taking-answer" on 2026-03-03 at 09:00
      Then the entry of medication "Ventolin" shows:
        | field                  | value                                |
        | status                 | unknown                              |
        | taking answer          | taking                               |
        | taking answer judgment | the judgment "judge-taking-ventolin" |

    Example: when the answer it replaced is taken back too, no answer stands
      When Ben writes "retract-the-stopped-taking-answer" on 2026-03-03 at 09:00
      And Ben writes "retract-the-taking-answer" on 2026-03-04 at 09:00
      Then the entry of medication "Ventolin" shows:
        | field         | value   |
        | status        | unknown |
        | taking answer | none    |

    Example: an answer that Sally, a related person, gave over another member of the entry is the entry's when it is the newest
      Ben's stopped taking of Ventolin stands. Once Ben says the two inhalers are one, Sally's later answer over Albuterol inhaler is the newest answer over any member, whoever said either.

      When Ben enters "family" on 2026-03-03 at 08:00
      And Ben writes "judge-same-inhalers" on 2026-03-03 at 08:30
      And Ben writes "judge-sally-not-sure-of-albuterol" on 2026-03-05 at 09:00
      Then the entry of medication "Ventolin" shows:
        | field                  | value                                            |
        | status                 | unknown                                          |
        | taking answer          | notSureIfTaking                                  |
        | taking answer said by  | Sally                                            |
        | taking answer at       | 2026-03-05 at 09:00                              |
        | taking answer judgment | the judgment "judge-sally-not-sure-of-albuterol" |

  Rule: L4. A medication entry's start and written day are those of the member it takes its date from, else the earliest start and the latest written day any of its members states
    An entry takes its date from the member queries/derivations/date-sources.rq picks, and a medication's date is its
    start of use (cascade:medicationUseStartDate), else the day its prescription was written
    (cascade:prescriptionWrittenDate). The entry's start is that member's start. A prescription states no start, so
    when it is that member, the start is the earliest cascade:medicationUseStartDate any current version of its members
    states: the start of the medicine, not of the newest record of it. The entry's written day is that member's written
    day. A list of what the person takes states none, so when it is that member, the written day is the latest
    cascade:prescriptionWrittenDate any current version of its members states: a newer prescription is the newest
    instruction. Each day is compared as an instant, a year or a month read as its first day and a zone honoured; a
    value that is not a date or a time is skipped; of two at one instant, the lesser as text is taken. Its members are
    the records the entry holds, so a record a Different keeps apart, or one left out, lends the entry none of its
    days. When no member states a start, the entry has none, and when no member states a written day, it has none.

    Gus's clinic and hospital list amlodipine, from 16 September and 1 October 2025; a prescription for it, written on
    14 October and entered last, joins both lists as one product code. Later, two prescriptions for it, written on
    14 October and on 10 September, and a list of it from 16 September, entered last, join as one product code.

    Example: a newer prescription that states no start leaves its entry the earliest start its lists state
      Given a new pod for Gus on 2025-09-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2025-09-01 at 09:01
      And Gus enters "amlodipine-on-two-lists" on 2025-10-02 at 09:00
      And Gus enters "amlodipine-prescription" on 2025-10-15 at 09:00
      When the matcher runs on the records of that entry on 2025-10-15 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, prescription" shows:
        | field       | value                                                    |
        | lead member | medication RxNorm 197361 "amlodipine 5 MG, prescription" |
        | start date  | 2025-09-16                                               |

    Example: a list that states no written day leaves its entry the latest day its prescriptions were written
      Given a new pod for Gus on 2025-09-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2025-09-01 at 09:01
      And Gus enters "amlodipine-prescription" on 2025-10-15 at 09:00
      And Gus enters "amlodipine-older-prescription" on 2025-10-16 at 09:00
      And Gus enters "amlodipine-on-one-list" on 2025-10-17 at 09:00
      When the matcher runs on the records of that entry on 2025-10-17 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, on the clinic's list" shows:
        | field        | value                                                            |
        | lead member  | medication RxNorm 197361 "amlodipine 5 MG, on the clinic's list" |
        | start date   | 2025-09-16                                                       |
        | written date | 2025-10-14                                                       |
