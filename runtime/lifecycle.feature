Feature: Medication lifecycle

  Each pod starts empty, at https://pod.example/, with one person as its subject (scripted-input/people.ttl). Ben
  enters twenty-three medications, each named by the status it states: a FHIR code in capitals, an abbreviation, none, a
  blank one, FHIR codes, the HL7 v3 ActStatus codes a C-CDA medication activity carries, a synonym, phrases, run-together text and text
  nothing matches, and as requests a completed one, an active one, three that the medication not be taken (active, active
  as C-CDA's INT mood states it, and stopped) and a proposal. He also enters five dispenses, each named by the
  status it states, and eight medications whose exposure L5 reads. Gus enters the medications whose dates L4 reads.

  Rule: L1. A medication record's status, and so its entry's, is classed active, do-not-take, stopped, not-taken, paused, unknown or entered-in-error by what it asks and the first step of this order that holds
    Each record in an entry is classed by the status of its own current version, derived as
    cascade:currentVersionStatusLifecycle, which a rule reads. The entry has the class of the member it takes its status
    from, and is unknown when no member gives one. The class is the concept of cascade:MedicationLifecycle the entry
    shows, derived as cascade:statusLifecycle (queries/derivations/medication-and-medication-dispense-entry-lifecycles.rq).
    The rows each step reads, and the precedence of step 5, are in queries/derivations/medication-lifecycles.rq.

    What a record is decides which FHIR list reads its status. It is a request when its current version states a
    cascade:medicationRequestIntent, which FHIR R4 requires of every MedicationRequest, one marked reported included, or
    states cascade:prescribedOrReported "prescribed", as a C-CDA Medication Activity in INT mood does, which states no
    intent. Every other record is a statement. A record is never a statement for being second-hand.

    1. The key is the status lower-cased, each run of other characters than a-z and 0-9 made one space, and trimmed. A
       key also equals a row's text when both agree with their spaces removed.
    2. A blank or absent status is FHIR's data-absent-reason unknown: class unknown. The status of a FHIR resource is
       1..1, so an absent one is not known, not ended.
    3. A key equal to a code of the record's own list has that code's class there. Of both FHIR R4's
       MedicationRequest.status (http://hl7.org/fhir/CodeSystem/medicationrequest-status) and MedicationStatement.status
       (http://hl7.org/fhir/CodeSystem/medication-statement-status): active is active; stopped is stopped; on-hold is
       paused; unknown is unknown; entered-in-error is entered-in-error. Of a request's alone: cancelled ("withdrawn
       before any administrations have occurred") is not-taken; draft is unknown; and completed ("All actions that are
       implied by the prescription have occurred.") is unknown, since the medication may still be taken. Of a
       statement's alone: not-taken is not-taken; intended is unknown; and completed ("The medication is no longer being
       taken.") is stopped.
    4. A code only the other list holds has the class it has there. A key equal to a synonym has the class of the FHIR
       code the synonym means. A C-CDA's statuses are HL7 v3 ActStatus codes, which the C-CDA on FHIR ConceptMap
       CF-MedicationStatus maps to FHIR's: active to active, suspended to on-hold, aborted to stopped, completed to
       completed and nullified to entered-in-error; held, new, cancelled, normal and obsolete it leaves unmapped, but held
       is a synonym of on-hold, cancelled is FHIR's own code, and the rest are step 6.
    5. A key that contains fragments has the most conservative class among them, in the order entered-in-error, stopped,
       paused, not-taken, unknown, active. A completed fragment of a request is unknown, as its code is. An expired
       request is unknown too: its validity period is about filling it ("Dispenses must not be made against the
       prescription outside of this period"), not about use ending; an expired statement is stopped. The fragments
       that say a medication was never taken or is not being taken (never started, never taken, not started, did not
       start, not taking, cancel) are not-taken; one that says taking ended, as no longer or discontinu, is stopped.
    6. Any other status is unknown.

    What a request asks comes before these steps, but where they class its status entered-in-error: that says only that
    the record is void, whatever it asked.

    - A version that states cascade:doNotPerform true is do-not-take. FHIR R4: "If true indicates that the provider is
      asking for the medication request not to occur." Its status active says that the request is in force, and never
      that the medication is being taken, which is what the class active says: "A status of 'active' when doNotPerform is
      true means that the request to not perform is currently in force" (FHIR R4, Request.status). A C-CDA Medication
      Activity in INT mood that its entry negates states the same (C-CDA on FHIR: "set .doNotPerform=true").
    - But one whose status says that the request does not stand is unknown. On hold, it "has been temporarily withdrawn";
      a draft is "not yet complete or ready for action" (FHIR R4, RequestStatus); and "A status of completed for a
      "doNotPerform" request indicates that the period of non-performance is now satisfied and the request no longer
      holds" (Request.status). Stopped or cancelled (C-CDA's aborted too), the source ended or withdrew its request: it
      never says that taking the medication ended, or that it was not taken, which are what stopped and not-taken say. Completed is read so only of a request that states an intent, as every FHIR one does: in
      C-CDA it may mean that "the prescription writing has been completed" (C-CDA on FHIR).
    - A status that is unknown, not read or not stated, and that C-CDA completed, say neither. They are do-not-take by
      our choice, so that a warning is not lost, and no source says that such a request is in force.
    - Else, one that states cascade:medicationRequestIntent "proposal" is unknown, as a draft is, one stopped or cancelled
      included: a suggestion withdrawn says nothing of whether the medication was taken. FHIR R4 calls it "a
      suggestion made by someone/something that doesn't have an intention to ensure it occurs and without providing an
      authorization to act": no evidence either way.

    The version's cascade:workflowStatus stays as its source wrote it. A version that states cascade:doNotPerform true
    states a status by itself, so an entry of one that states no workflow status is do-not-take. An entry takes no status from a
    proposal while another member states one (currency.feature, C6): a suggestion never hides that the medication is
    active, or that it is not to be taken. A proposal that is itself do-not-take is no such suggestion.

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

    Example: step 3, a statement's completed is stopped, and a request's is unknown
      Then these entries have these statuses:
        | record                          | status  |
        | medication "status: completed"  | stopped |
        | medication "request: completed" | unknown |

    Example: step 3, a request's active is active, and a draft is unknown
      Then these entries have these statuses:
        | record                       | status  |
        | medication "request: active" | active  |
        | medication "status: draft"   | unknown |

    Example: steps 4 and 5, a medication cancelled before use or never started is not taken, not stopped
      Then these entries have these statuses:
        | record                                | status    |
        | medication "status: cancelled"        | not-taken |
        | medication "status: never started"    | not-taken |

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

    Example: a request that the medication not be taken reads do-not-take and never active, from FHIR and from C-CDA, and once stopped unknown
      Then these entries have these statuses:
        | record                                       | status      |
        | medication "do not take: active"             | do-not-take |
        | medication "do not take, INT mood: active"   | do-not-take |
        | medication "do not take: stopped"            | unknown     |

    Example: a proposal is unknown, never active
      Then these entries have these statuses:
        | record                        | status  |
        | medication "proposal: active" | unknown |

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
    back the one it replaced. The entry's own answer is the newest by when it was said, not by when the pod was told (D1a);
    one said on a day no one knows gives way to any whose day is known, and shows no day; of two said at the same moment, or both
    on unknown days, the one whose judgment's name is the greater as text. The entry's status is what its sources say, as L1 reads it: an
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

    Scenario Outline: of an answer said in January and one said in February, put into a new pod <order>, the later said is the entry's
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "<first>" on 2026-04-01 at 09:00
      And Ben writes "<second>" on 2026-04-01 at 09:01
      Then the entry of medication "Ventolin" shows:
        | field                  | value                                                         |
        | taking answer          | stoppedTaking                                                 |
        | taking answer at       | 2026-02-15 at 09:00                                           |
        | taking answer judgment | the judgment "judge-stopped-taking-ventolin-said-in-february" |

      Examples:
        | order                   | first                                          | second                                         |
        | in the order said       | judge-taking-ventolin-said-in-january          | judge-stopped-taking-ventolin-said-in-february |
        | the later one first     | judge-stopped-taking-ventolin-said-in-february | judge-taking-ventolin-said-in-january          |
        | after an undated one    | judge-taking-ventolin-said-on-an-unknown-day   | judge-stopped-taking-ventolin-said-in-february |
        | before an undated one   | judge-stopped-taking-ventolin-said-in-february | judge-taking-ventolin-said-on-an-unknown-day   |

    Example: an answer said on a day no one knows stands where no other does, and shows no day
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "judge-taking-ventolin-said-on-an-unknown-day" on 2026-04-01 at 09:00
      Then the entry of medication "Ventolin" shows:
        | field                  | value                                                       |
        | taking answer          | taking                                                      |
        | taking answer at       | none                                                        |
        | taking answer judgment | the judgment "judge-taking-ventolin-said-on-an-unknown-day" |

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

  Rule: L4. A medication entry's start and written day are those of the member it takes its date from, else the earliest start and the latest written day any of its members not passed over states
    An entry takes its date from the member queries/derivations/entry-picks.rq picks, and a medication's date is its
    start of use (cascade:medicationUseStartDate), else a time its statement is about (cascade:medicationUseTime, named
    use-time), else the day its prescription was written (cascade:prescriptionWrittenDate). A point is no start, so the
    entry's start is never read from it. The entry's start is that member's start. A prescription states no start, so
    when it is that member, the start is the earliest cascade:medicationUseStartDate any current version of its members
    states: the start of the medicine, not of the newest record of it. The entry's written day is that member's written
    day. A list of what the person takes states none, so when it is that member, the written day is the latest
    cascade:prescriptionWrittenDate any current version of its members states: a newer prescription is the newest
    instruction. Each day is compared as an instant, a year or a month read as its first day and a zone honoured; a
    value that is not a date or a time is skipped; of two at one instant, the lesser as text is taken. Its members are
    the records the entry holds, so a record a Different keeps apart, or one left out, lends the entry none of its
    days, and nor does one passed over as entered in error (currency.feature, C6). When no member states a start, the
    entry has none, and when no member states a written day, it has none.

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

    Example: a prescription in error lends its written day to no entry that holds one that is not
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-once-a-day-in-june" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-twice-a-day-in-november-nullified" on 2026-12-03 at 09:00
      And Gus enters "amlodipine-once-a-day-on-a-list" on 2026-12-04 at 09:00
      When the matcher runs on the records of that entry on 2026-12-04 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, November, nullified" shows:
        | field        | value                                                 |
        | lead member  | medication RxNorm 197361 "amlodipine 5 MG, on a list" |
        | start date   | 2026-06-01                                            |
        | written date | 2026-06-01                                            |

    Example: a list in error lends its start to no entry that holds a member that is not
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-once-a-day-on-a-list" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-on-a-list-from-march-nullified" on 2026-12-03 at 09:00
      And Gus enters "amlodipine-once-a-day-in-june" on 2026-12-04 at 09:00
      When the matcher runs on the records of that entry on 2026-12-04 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, on a list from March, nullified" shows:
        | field        | value                                            |
        | lead member  | medication RxNorm 197361 "amlodipine 5 MG, June" |
        | start date   | 2026-06-01                                       |
        | written date | 2026-06-01                                       |

  Rule: L5. A read of exposure leaves out a negative member, one not taken and a proposal
    Every medication record with a start has an exposure, the span its current version's dates and supply cover
    (queries/derivations/medication-exposure-periods.rq), whatever the version says, and the matcher compares those spans
    (M15). The span is never a claim that the medication was taken. A read that shows a person a record's exposure gives
    none for a record whose current version is negative (cascade:NegativeStatements, M26: a workflow status not-taken,
    not-done, cancelled or entered-in-error, or cascade:doNotPerform true), whose lifecycle is not-taken (L1, as a request's
    cancelled, "withdrawn before any administrations have occurred", or words saying it was never started), or that is a
    proposal (cascade:medicationRequestIntent "proposal", FHIR R4's "a suggestion made by someone/something that doesn't
    have an intention to ensure it occurs and without providing an authorization to act"). The exposure it does give says
    what each date was read from: startBasis is use-start, use-time, planned-start or written-date, and endBasis is use-end,
    supply-end or planned-end.

    Background:
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "exposure-reads" on 2026-02-01 at 08:30

    Example: an active statement's exposure is its span, ongoing
      Then these records have these exposures:
        | record                 | exposure                             |
        | medication "Metformin" | from 2026-01-05 (use-start), ongoing |

    Example: a prescription with no start of use says its start is read from the written date
      Then these records have these exposures:
        | record                  | exposure                                |
        | medication "Sertraline" | from 2026-01-05 (written-date), ongoing |

    Example: a statement that states only a time it is about says its start is read from that time
      Then these records have these exposures:
        | record                 | exposure                           |
        | medication "Ibuprofen" | from 2026-01-05 (use-time), ongoing |

    Example: a statement that states its end of use says so
      Then these records have these exposures:
        | record                   | exposure                                          |
        | medication "Amoxicillin" | from 2026-01-05 (use-start) to 2026-01-15 (use-end) |

    Example: a statement that it was not taken, a request not to give it and a proposal have no exposure
      Then these records have these exposures:
        | record                    | exposure |
        | medication "Lisinopril"   | none     |
        | medication "Aspirin"      | none     |
        | medication "Atorvastatin" | none     |

    Example: a cancelled request and a statement that it was never started have no exposure
      Then these records have these exposures:
        | record                   | exposure |
        | medication "Simvastatin" | none     |
        | medication "Omeprazole"  | none     |
