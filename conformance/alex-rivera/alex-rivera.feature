Feature: Alex Rivera's pod
  Alex Rivera is a patient whose records come from two hospitals, Meridian Health System and Larkspur Valley Health, in
  the Apple Health exports she imports into her own pod. Her pod shows how an app builds one account of her allergies,
  conditions, immunizations and procedures from FHIR records, joins the same fact across sources, keeps her own
  judgments apart from a matcher's, and carries on when a hospital moves to a new server.

  The scenario every runtime must pass, https://github.com/the-cascade-protocol/cascade-vocabulary/issues/4: Alex's story,
  and under each of the planted cases P1 to P25 what happens in it, each example one thing, named by what happened.
  Each example reads the pod at the smallest set of steps and lenses at which it can fail for its own reason, and names
  only the records it is about. A record, a profile and a person's judgment are named by the handle
  expected/handles.json gives it. The scenario's events E8 and E14 are Alex's judgments J8 to J10 and J19 to J24, and
  the story names those steps by the judgments.

  Background: Alex's story
    Given a new pod for Alex on 2026-09-01 at 09:55 (E1)
    And the export "x-e2" is imported on 2026-09-01 at 10:00:04 (E2)
    And the matcher runs on the records of "E2" on 2026-09-01 at 10:00:04 (M5)
    And Alex files the judgment "J1" on 2026-09-01 at 10:00:30
    And Alex enters "a1" on 2026-09-01 at 18:30 (E3)
    And the matcher runs on the records of "E3" on 2026-09-01 at 18:30 (M6)
    And the export "x-e4" is imported on 2026-10-14 at 15:42 (E4)
    And Alex files the judgment "J2" on 2026-10-14 at 15:42:30
    And the matcher runs on the records of "E4" on 2026-10-14 at 15:43 (E5)
    And the export "x-e6" is imported on 2026-11-20 at 09:00:04 (E6)
    And the matcher runs on the records of "E6" on 2026-11-20 at 09:00:04 (M7)
    And the export "x-e6" is imported on 2026-11-21 at 20:10 (E7)
    And Alex files the judgment "J8" on 2026-12-02 at 19:00
    And Alex files the judgment "J9" on 2026-12-02 at 19:00
    And Alex files the judgment "J10" on 2026-12-02 at 19:00
    And the matcher rechecks on 2027-01-15 at 06:00 (M2)
    And the export "x-e10" is imported on 2027-02-10 at 17:21 (E10)
    And the matcher runs on the records of "E10" on 2027-02-10 at 17:21 (M3)
    And Alex files the judgment "J22" on 2027-02-10 at 17:21:30
    And the export "x-e12" is imported on 2027-03-18 at 12:00:04 (E12)
    And Alex files the judgment "J12" on 2027-03-18 at 12:00:30
    And the matcher runs on the records of "E12" on 2027-03-18 at 12:01 (E13)
    And Alex files the judgment "J19" on 2027-04-02 at 20:00
    And Alex files the judgment "J20" on 2027-04-02 at 20:00
    And Alex files the judgment "J21" on 2027-04-02 at 20:00
    And Alex files the judgment "J23" on 2027-04-02 at 20:00
    And Alex files the judgment "J24" on 2027-04-02 at 20:00
    And the export "x-e15" is imported on 2027-08-20 at 08:00:04 (E15)
    And the matcher runs on the records of "E15" on 2027-08-20 at 08:00:04 (M8)

  Rule: P1. The same allergy at both hospitals, under different ids and code systems
    Penicillin is H1-ALG-PCN (RxNorm 7980) at Meridian, and H2O-ALG-PCN and H2F-ALG-PCN (SNOMED 373270004) at
    Larkspur's old and new servers: three records. Version 19 of the rule list joins no SNOMED CT code with an RxNorm
    code, so the matcher never joins H1-ALG-PCN, J14 joins the two Larkspur records by their one code, and Alex joins
    all three (J21).

    Example: Meridian's penicillin, coded in RxNorm, is not joined with Larkspur's, coded in SNOMED CT
      When the pod is read as it stood after "E13"
      Then the allergies view holds these entries:
        | members    |
        | H1-ALG-PCN |

    Example: Alex's Same joins the three penicillin records in one entry, even under export
      When the pod is read as it stood after "J24", under the export lens
      Then the allergies view holds these entries:
        | members                              |
        | H1-ALG-PCN, H2O-ALG-PCN, H2F-ALG-PCN |

  Rule: P2. A record revised between two exports
    H1-ALG-LATEX and H1-ALG-SULFA, E2 then E6: a new version and a revision after the first; the new version current.

    Example: the sulfa allergy, revised between two exports, gets a second version after its first
      When the pod is read as it stood after "M7"
      Then H1-ALG-SULFA has these revisions:
        | arrived                | version | reaction manifestation text | after                  |
        | 2026-09-01 at 10:00:04 | 1       | Rash                        |                        |
        | 2026-11-20 at 09:00:04 | 2       | Itching, Rash               | 2026-09-01 at 10:00:04 |

  Rule: P3. A condition resolved
    H1-CON-BRONCH, E6: its second version is resolved and current, and its entry shows it resolved.

    Example: bronchitis, resolved in a later export, has an entry that shows it resolved
      When the pod is read as it stood after "M7"
      Then the entry of H1-CON-BRONCH shows:
        | field          | value      |
        | status         | resolved   |
        | abatement date | 2026-09-20 |

  Rule: P4. A criticality disagreement between hospitals
    Sulfamethoxazole is low at Meridian and high at Larkspur: from E5 the entry shows high, the most severe, and the
    disagreement is listed for review.

    Example: sulfamethoxazole is low at Meridian and high at Larkspur, and their joined entry shows high
      When the pod is read as it stood after "E5"
      Then the allergies view holds these entries:
        | members                     |
        | H1-ALG-SULFA, H2O-ALG-SULFA |
      And the entry of H1-ALG-SULFA shows:
        | field       | value |
        | criticality | high  |
      And these records have:
        | record        | field       | value |
        | H1-ALG-SULFA  | criticality | low   |
        | H2O-ALG-SULFA | criticality | high  |

  Rule: P5. A record missing from a later export
    H1-ALG-LATEX is absent from x-e15: nothing is written, and latex stays in the view with its second version.

    Example: latex, missing from the last export, has nothing written for it and is still an entry of its own
      Then no file that "E15" or "M8" wrote names H1-ALG-LATEX
      And the allergies view holds these entries:
        | members      |
        | H1-ALG-LATEX |

  Rule: P6. Entered in error at the source
    H1-ALG-CODEINE's second version, E6: left out of every view, and still in the pod.

    Example: codeine, which Meridian later marks entered in error, is in no view, and both its versions are still in the pod
      Then these records are in no view, for these reasons:
        | record         | reason                         | because |
        | H1-ALG-CODEINE | entered-in-error at its source |         |
      And H1-ALG-CODEINE has these revisions:
        | arrived                | version | verification status | after                  |
        | 2026-09-01 at 10:00:04 | 1       | unconfirmed         |                        |
        | 2026-11-20 at 09:00:04 | 2       | entered-in-error    | 2026-09-01 at 10:00:04 |

  Rule: P7. The same flu shot at both hospitals
    H1-IMM-FLU25 and H2O-IMM-FLU25, joined by J6 at E5: one entry.

    Example: the same flu shot from both hospitals is one entry
      When the pod is read as it stood after "E5"
      Then the immunizations view holds these entries:
        | members                     |
        | H1-IMM-FLU25, H2O-IMM-FLU25 |

  Rule: P8. Several patient profiles of one person, each made the subject's by an About
    H1-PAT (J1, E2), H2O-PAT (J2, E4) and H2F-PAT (J12, E12): every record naming any of them is Alex's, and the patient
    view has one entry whose members are the profiles, and no name or birth date, since no profile has content.

    Example: the three patient profiles Alex claims are one patient entry
      When the pod is read as it stood after "J24"
      Then the patient-profile view holds these entries:
        | members                  |
        | H1-PAT, H2O-PAT, H2F-PAT |

  Rule: P9. A re-import of an identical export
    E7: nothing is written, not even an import.

    Example: the same export imported a second time writes nothing, not even an import
      Then "E7" wrote no file

  Rule: P10. One hospital naming the same allergy twice, because it moved server
    H2O-ALG-SULFA (old server, al-8237462) and H2F-ALG-SULFA (new server, lv-alg-102) are two records, in one entry at
    E13 through J13, which holds H2F-ALG-SULFA and H1-ALG-SULFA, the least record of the entry it matched; likewise
    J14, which joins the two penicillin records.

    Example: Larkspur's old and new servers send one penicillin allergy under two ids, and one entry holds both
      When the pod is read as it stood after "E13"
      Then the allergies view holds these entries:
        | members                  |
        | H2O-ALG-PCN, H2F-ALG-PCN |

  Rule: P11. A Different overriding a machine Same
    J7 is the matcher's Same at E5, and J8 Alex's Different: the colonoscopies are apart from then under both lenses,
    and J7 still counts, though not for that pair.

    Example: Alex's Different keeps apart the two colonoscopies the matcher joined
      When the pod is read as it stood after "J10"
      Then the procedures view holds these entries:
        | members       |
        | H1-PROC-COLO  |
        | H2O-PROC-COLO |

  Rule: P12. A Same chain through two kinds of machine sameness
    The flu shots: J6 (same code and date, E5) and J17 (same mapped code and date, E13). One entry under everyday,
    listed for review; under export J17 does not count.

    Example: the flu shot joined only through the vaccine group table is in the flu entry in everyday use
      When the pod is read as it stood after "E13"
      Then the immunizations view holds these entries:
        | members                                    |
        | H1-IMM-FLU25, H2O-IMM-FLU25, H2F-IMM-FLU25 |

    Example: under export the vaccine group table does not count, so that flu shot is an entry of its own
      When the pod is read as it stood after "E13", under the export lens
      Then the immunizations view holds these entries:
        | members       |
        | H2F-IMM-FLU25 |

    Example: the flu entry names the vaccine group table that joined it
      When the pod is read as it stood after "E13"
      And the query "tables/joined-by.rq" is asked
      Then it answers:
        | entry                     | used                                    |
        | the entry of H1-IMM-FLU25 | CVX vaccine group table version 2026-08 |

    Example: the immunizations view names the rule list and the vaccine group table it was built with
      When the query is:
        """
        SELECT ?used WHERE {
          GRAPH <https://pod.alex-rivera.example/clinical/immunizations.ttl> {
            <https://pod.alex-rivera.example/clinical/immunizations.ttl> a cascade:View ; prov:wasDerivedFrom ?used
          }
        }
        """
      Then it answers:
        | used                                    |
        | Matcher rules version 19                |
        | CVX vaccine group table version 2026-08 |

  Rule: P13. A retracted judgment
    J20 retracts J10: bronchitis and asthma are apart again, and nothing replaces J10.

    Example: once Alex takes back her Same, bronchitis and asthma are apart again, and the asthma entry shows active
      When the pod is read as it stood after "J24"
      Then the conditions view holds these entries:
        | members                        |
        | H1-CON-BRONCH                  |
        | H2O-CON-ASTHMA, H2F-CON-ASTHMA |
      And the entry of H2O-CON-ASTHMA shows:
        | field       | value          |
        | status      | active         |
        | status from | H2F-CON-ASTHMA |

  Rule: P14. A matcher recheck when no reference table has been replaced writes nothing
    M2 rechecks every Same that used a reference version. No table of Alex's is replaced in her story, so it writes
    nothing.

    Example: the matcher's recheck, with no table replaced, writes nothing
      Then "M2" wrote no file

  Rule: P15. A judgment made against versions that later change
    J3 used H1-ALG-SULFA's first version, and its second arrives at E6: J3 still counts and is listed for review, until
    J9, Alex's Same over the same two records, naming the documents she was shown them from, answers it at E8.

    Example: the matcher's Same of the sulfa records still counts once one of them changed, and is listed for review
      When the pod is read as it stood after "M7"
      And the query is:
        """
        SELECT DISTINCT ?judgment WHERE {
          ?judgment cascade:countsUnderLens true ; cascade:verdict cascade:Same ; prov:hadMember ?record .
          ?record pav:hasCurrentVersion ?now .
          FILTER NOT EXISTS { ?judgment prov:wasDerivedFrom ?now }
        }
        """
      Then it answers:
        | judgment                                                  |
        | the matcher's same code of H1-ALG-SULFA and H2O-ALG-SULFA |

    Example: once Alex's own Same answers it, nothing is listed for review
      When the pod is read as it stood after "J10"
      When the query "questions/judgment/What needs review.rq" is asked
      Then it answers nothing

  Rule: P16. An entry the patient adds, the owner's own act
    APP-ALG-PEANUT, E3: the subject's without any About; its criticality counts, and it supplies no status.

    Example: the peanut allergy Alex entered herself is hers with no claim, and its entry shows its criticality and no status
      When the pod is read as it stood after "M6"
      Then these records have:
        | record         | field   | value |
        | APP-ALG-PEANUT | subject | Alex  |
      And the entry of APP-ALG-PEANUT shows:
        | field       | value |
        | criticality | high  |
        | status      |       |
        | status from |       |

  Rule: P17. A server version changes and the content does not
    H1-CON-HTN, versionId 3 then 4, E6: no record, version or revision is written, and the file is kept as a document (A10).

    Example: hypertension sent again under new server versions with its content unchanged writes nothing and keeps its one revision
      Then no file that "E6" or "E15" wrote names H1-CON-HTN
      And H1-CON-HTN has these revisions:
        | arrived                | version | after |
        | 2026-09-01 at 10:00:04 | 1       |       |

  Rule: P18. A change undone reuses a version
    H1-CON-BACK: active (E2), resolved (E6), active (E15): two versions and three revisions, the third pointing at the
    first version.

    Example: back pain, resolved and then active again, has two versions, not three, and its entry shows it active
      Then H1-CON-BACK has these revisions:
        | arrived                | version | clinical status | after                  |
        | 2026-09-01 at 10:00:04 | 1       | active          |                        |
        | 2026-11-20 at 09:00:04 | 2       | resolved        | 2026-09-01 at 10:00:04 |
        | 2027-08-20 at 08:00:04 | 1       | active          | 2026-11-20 at 09:00:04 |
      And the entry of H1-CON-BACK shows:
        | field          | value  |
        | status         | active |
        | abatement date |        |

  Rule: P19. A record named from its document, not its id
    U-IMM-TDAP has no ClinicalRecord entry in x-e6, and an entry from x-e10 on: it is named from its document's SHA-256
    and "", with a finding; it names no patient, so it is nobody's and in no view; x-e10 and every later export write
    nothing for it.

    Example: the Tdap shot, a file the export's index does not list, names no patient, so it is in no view, and the exports that later list it write nothing for it
      Then these records are in no view, for these reasons:
        | record     | reason              | because |
        | U-IMM-TDAP | it names no patient |         |
      And no file that "E10", "E12" or "E15" wrote names U-IMM-TDAP

  Rule: P20. A Different pair still joined through a third record
    J18 (E13) is a machine Same over all three colonoscopies after J8: one entry of three through H2F-PROC-COLO, listed
    for review, until J19 (E14) separates it.

    Example: a third colonoscopy record joins the two Alex kept apart in one entry, which is listed for review
      When the pod is read as it stood after "E13"
      Then the procedures view holds these entries:
        | members                                    |
        | H1-PROC-COLO, H2O-PROC-COLO, H2F-PROC-COLO |
      When the query is:
        """
        SELECT ?record ?otherRecord WHERE {
          ?record cascade:currentlyDifferent ?otherRecord ; cascade:inEntry ?entry .
          ?otherRecord cascade:inEntry ?entry .
          FILTER (STR(?record) < STR(?otherRecord))
        }
        """
      Then it answers:
        | record        | otherRecord  |
        | H2O-PROC-COLO | H1-PROC-COLO |

    Example: Alex's second Different parts the third colonoscopy record from the first
      When the pod is read as it stood after "J24"
      Then the procedures view holds these entries:
        | members                      |
        | H1-PROC-COLO                 |
        | H2O-PROC-COLO, H2F-PROC-COLO |

  Rule: P21. A person's and a machine's Same overlapping
    J9 (Alex's) and J13 (the matcher's) share a sulfa record: one group of three. H2F-ALG-SULFA matched both records
    J9 joined, so J13 holds it and the least of them, H1-ALG-SULFA (M5).

    Example: Alex's Same and the matcher's share a sulfa record, and make one entry of the three
      When the pod is read as it stood after "E13"
      Then the allergies view holds these entries:
        | members                                    |
        | H1-ALG-SULFA, H2O-ALG-SULFA, H2F-ALG-SULFA |

  Rule: P22. A person's mistaken Same hides a status
    J10 (E8) joins resolved bronchitis with active asthma: the joined entry shows resolved, from the most recent arrival,
    until E13 brings active asthma and J20 retracts J10.

    Example: Alex's mistaken Same joins bronchitis with asthma, and their entry shows bronchitis's resolved status
      When the pod is read as it stood after "J10"
      Then the conditions view holds these entries:
        | members                       |
        | H1-CON-BRONCH, H2O-CON-ASTHMA |
      And the entry of H1-CON-BRONCH shows:
        | field       | value         |
        | status      | resolved      |
        | status from | H1-CON-BRONCH |

    Example: the active asthma Alex's new server sends joins that entry, and the entry now shows active
      When the pod is read as it stood after "E13"
      Then the conditions view holds these entries:
        | members                                       |
        | H1-CON-BRONCH, H2O-CON-ASTHMA, H2F-CON-ASTHMA |
      And the entry of H1-CON-BRONCH shows:
        | field       | value          |
        | status      | active         |
        | status from | H2F-CON-ASTHMA |

  Rule: P23. An unchanged record arriving again is not received again
    H1-ALG-PCN is in x-e4, x-e6, x-e10, x-e12 and x-e15: most recently received still dates it from E2.

    No example: P9 and P17 show it, an export or a record sent again writing nothing.

  Rule: P24. The wrong patient: a family member's records imported as Alex's
    Sam's proxy account is in x-e10; J22 (E10) claims his profile, and J23 retracts J22 (E14). From E10 to E13 H1P-PAT
    is a member of the patient view and Sam's allergy and two conditions are in Alex's views; from E14 none is in any
    view, under both lenses; nothing is changed or deleted, and no judgment names the import E10 wrote.

    Example: Alex's claim of her son's profile puts it in her patient entry and each of his records in her views
      When the pod is read as it stood after "J22"
      Then the patient-profile view holds these entries:
        | members                  |
        | H1-PAT, H2O-PAT, H1P-PAT |
      And the allergies view holds these entries:
        | members      |
        | H1P-ALG-AMOX |
      And the conditions view holds these entries:
        | members        |
        | H1P-CON-ECZEMA |
        | H1P-CON-OTITIS |

    Example: once Alex takes the claim back, none of her son's records is in any view
      When the pod is read as it stood after "J24"
      Then H1P-PAT, H1P-ALG-AMOX, H1P-CON-ECZEMA and H1P-CON-OTITIS are in no view

    Example: once Alex takes the claim back, nothing the import wrote is deleted
      When the pod is read as it stood after "J24"
      And the query is:
        """
        SELECT ?file WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:E10> prov:generated ?file }
          FILTER (!STRSTARTS(STR(?file), "https://pod.alex-rivera.example/attachments/"))
          FILTER NOT EXISTS { GRAPH ?file { ?s ?p ?o } }
        }
        """
      Then it answers nothing

    Example: no judgment names the import E10 wrote
      When the pod is read as it stood after "J24"
      And the query is:
        """
        SELECT ?judgment WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:E10> prov:generated ?file }
          GRAPH ?file { ?import a prov:Activity ; prov:used ?document }
          ?judgment a cascade:Judgment ; ?predicate ?import .
        }
        """
      Then it answers nothing

  Rule: P25. A record the patient says is wrong, which the source never corrects
    H1-PROC-ECHO (E6) is judged Erroneous by J24 (E14), and x-e15 carries it unchanged (E15): out of every view from
    E14, under both lenses; still in the pod; x-e15 writes nothing for it.

    Example: Alex's judgment that the echocardiogram never happened takes it out of every view, and it is still in the pod
      When the pod is read as it stood after "J24"
      Then these records are in no view, for these reasons:
        | record       | reason           | because |
        | H1-PROC-ECHO | judged erroneous | J24     |
      And H1-PROC-ECHO has these revisions:
        | arrived                | version | after |
        | 2026-11-20 at 09:00:04 | 1       |       |
