Feature: Priya Natarajan's pod
  Priya Natarajan is a patient whose records reach her pod from Kestrel Harbor Hospital as FHIR and as a C-CDA, and from
  Fernhill Family Clinic as a C-CDA alone. Her pod shows how an app joins the same medication or lab result across the
  two formats, although the copies differ in dates, units and where the code sits.

  The second scenario every runtime must pass, https://github.com/the-cascade-protocol/cascade-runtime-js/issues/70: one pod built
  from FHIR and C-CDA together, medications and lab results included. Kestrel Harbor Hospital sends Priya's records as
  FHIR, through Apple Health, and as a C-CDA from its patient portal; Fernhill Family Clinic sends only a C-CDA. Each
  planted case P1 to P18 is a rule, and each example under it is one thing that happens in it, named by what happened,
  reading the pod at the smallest set of steps and lenses at which it can fail for its own reason. A record, a profile and a person's judgment are named by the handle expected/handles.json
  gives it: KHF is Kestrel Harbor's FHIR, KHC its C-CDA, FFC Fernhill's C-CDA and APP Priya's own entry. Her app opens
  her pod as it creates it, with the vocabulary's rule list version 21 and the drug products table her medications are
  in (app-drug-products), so every matcher run of her story is the app's.

  Background: Priya's story
    Given a new pod for Priya on 2025-03-29 at 18:40 (E1)
    And the pod is opened with the tables "app-drug-products" on 2025-03-29 at 18:41
    And the export "x-e2" is imported on 2025-03-29 at 18:45:04 (E2)
    And Priya files the judgment "J1" on 2025-03-29 at 18:45:30
    And the matcher runs on the records of "E2" on 2025-03-29 at 18:46 (M1)
    And the download "kestrel-harbor-health-summary.xml" is imported on 2025-04-03 at 09:20:04 (E3)
    And Priya files the judgment "J2" on 2025-04-03 at 09:20:30
    And the matcher runs on the records of "E3" on 2025-04-03 at 09:21 (M2)
    And the download "kestrel-harbor-health-summary-2.xml" is imported on 2025-04-20 at 08:15:04 (E4)
    And the matcher runs on the records of "E4" on 2025-04-20 at 08:15:04 (M3)
    And the download "kestrel-harbor-health-summary-3.xml" is imported on 2025-05-05 at 17:45:04 (E5)
    And the matcher runs on the records of "E5" on 2025-05-05 at 17:45:04 (M4)
    And the download "fernhill-family-clinic-summary.xml" is imported on 2025-05-20 at 18:50:04 (E6)
    And Priya files the judgment "J3" on 2025-05-20 at 18:50:30
    And the matcher runs on the records of "E6" on 2025-05-20 at 18:51 (M5)
    And Priya enters "a1" on 2025-05-20 at 19:30 (E7)
    And the matcher runs on the records of "E7" on 2025-05-20 at 19:30 (M6)
    And Priya files the judgment "J4" on 2025-05-20 at 19:35
    And the export "x-e8" is imported on 2025-06-15 at 08:05:04 (E8)
    And the matcher runs on the records of "E8" on 2025-06-15 at 08:05:04 (M7)
    And the download "fernhill-family-clinic-summary-2.xml" is imported on 2025-08-12 at 19:05:04 (E9)
    And the matcher runs on the records of "E9" on 2025-08-12 at 19:05:04 (M8)
    And Priya files the judgment "J5" on 2025-08-12 at 19:08
    And the download "export_cda.xml" is imported on 2025-08-12 at 19:10 (E10)
    And the download "kestrel-harbor-health-summary-4.xml" is imported on 2025-08-12 at 19:12 (E11)
    And the download "fernhill-family-clinic-summary-3.xml" is imported on 2025-08-12 at 19:20:04 (E12)
    And the matcher runs on the records of "E12" on 2025-08-12 at 19:20:04 (M9)

  Rule: P1. The same allergy from FHIR and from C-CDA
    Aspirin is KHF-ALG-ASPIRIN in Kestrel Harbor's FHIR and KHC-ALG-ASPIRIN in its C-CDA, both RxNorm 1191: the matcher
    joins them by the same code (M2), and Fernhill's FFC-ALG-ASPIRIN joins them when it arrives (M5).

    Example: Kestrel Harbor's aspirin allergy in its FHIR and in its C-CDA is joined by the same code
      When the pod is read as it stood after "M2"
      Then the matcher's judgments holding KHF-ALG-ASPIRIN are:
        | justification | members                          |
        | same code     | KHF-ALG-ASPIRIN, KHC-ALG-ASPIRIN |

    Example: Fernhill's aspirin allergy, arriving later, joins the other two in one entry
      Then the allergy entries include these:
        | members                                           |
        | KHF-ALG-ASPIRIN, KHC-ALG-ASPIRIN, FFC-ALG-ASPIRIN |

  Rule: P2. The same medication from FHIR and from C-CDA
    Lisinopril is a prescription in Kestrel Harbor's FHIR, KHF-MED-LISINOPRIL, RxNorm 314076 in its coding, and an entry
    on the list of what Priya takes in its C-CDA, KHC-MED-LISINOPRIL, whose code is the portal's own with RxNorm 314076
    in a translation. The drug products table her app holds names 314076 a clinical drug, one product, so the matcher
    joins them by the same product code (M16).

    Example: the FHIR prescription of lisinopril and the C-CDA's list entry of it are joined by the same product code
      When the pod is read as it stood after "M2"
      Then the matcher's judgments holding KHF-MED-LISINOPRIL are:
        | justification     | members                                |
        | same product code | KHF-MED-LISINOPRIL, KHC-MED-LISINOPRIL |

    Example: the FHIR prescription of lisinopril and the C-CDA's list entry of it are one entry
      When the pod is read as it stood after "M2"
      Then the medication entries include these:
        | members                                |
        | KHC-MED-LISINOPRIL, KHF-MED-LISINOPRIL |

  Rule: P3. The same lab result from FHIR and from C-CDA
    Potassium on 2025-03-27 is KHF-LAB-K-0327, at 2025-03-27T12:00:00Z, 4.1 in mmol/L, and KHC-LAB-K-0327, at
    20250327120000+0000, 4.1 in mmol/l: the matcher joins them by the same result, a LOINC code, an instant, a value
    and a unit, the litre's two symbols being one unit to UCUM.

    Example: March's potassium, in mmol/L in the FHIR and in mmol/l in the C-CDA, is joined as the same result
      When the pod is read as it stood after "M2"
      Then the matcher's judgments holding KHF-LAB-K-0327 are:
        | justification | members                        |
        | same result   | KHF-LAB-K-0327, KHC-LAB-K-0327 |

  Rule: P4. A medication only the C-CDA has, until the FHIR has it too
    Amlodipine, started on 2025-04-01, is in Kestrel Harbor's C-CDA from E3 and in its FHIR only from x-e8 (E8).

    Example: until x-e8, amlodipine is an entry of the C-CDA's record alone
      When the pod is read as it stood after "M4"
      Then the medication entries include these:
        | members            |
        | KHC-MED-AMLODIPINE |

    Example: x-e8's FHIR prescription of amlodipine joins the C-CDA's record in one entry
      When the pod is read as it stood after "M7"
      Then the medication entries include these:
        | members                                |
        | KHC-MED-AMLODIPINE, KHF-MED-AMLODIPINE |

  Rule: P5. A lab result of another time stays apart
    Potassium on 2025-06-10, KHF-LAB-K-0610, has the same code as the March results and another time and value.

    Example: June's potassium, the same test at another time, is an entry of its own
      Then the lab-result entries include these:
        | members        |
        | KHF-LAB-K-0610 |

  Rule: P6. A record only a C-CDA has
    Fernhill's flu shot, FFC-IMM-FLU, is in no other source.

    No example: P4 shows a record only a C-CDA has as an entry of its own until another source sends it, and P9 reads
    Fernhill's flu shot.

  Rule: P7. A download again, with new bytes and narrative IDs that moved, adds no record and no version of an entry
    kestrel-harbor-health-summary-2.xml (E4) has a new document id and time, and every narrative ID renamed and two rows
    reordered; its entries say what the first download's said.

    Example: Kestrel Harbor's download again, its bytes and narrative IDs changed but not its entries, revises no record
      When the pod is read as it stood after "M3"
      Then the records have these revisions:
        | record             | arrived                | version | after |
        | KHC-ALG-ASPIRIN    | 2025-04-03 at 09:20:04 | 1       |       |
        | KHC-CON-HTN        | 2025-04-03 at 09:20:04 | 1       |       |
        | KHC-MED-LISINOPRIL | 2025-04-03 at 09:20:04 | 1       |       |
        | KHC-MED-AMLODIPINE | 2025-04-03 at 09:20:04 | 1       |       |
        | KHC-LAB-K-0327     | 2025-04-03 at 09:20:04 | 1       |       |

  Rule: P8. A download again with one entry changed adds one version of that record
    kestrel-harbor-health-summary-3.xml (E5) is the second download with the aspirin reaction's severity moderate, not
    mild. The severity is the reaction's own, as the Severity Observation under the Reaction Observation says it, so the
    column names a path: the reaction a version links (cascade:reaction), then its severity.

    Example: the aspirin allergy, its reaction's severity changed in the third download, gets a second version after its first
      When the pod is read as it stood after "M4"
      Then the records have these revisions:
        | record          | arrived                | version | reaction / reaction severity | after                  |
        | KHC-ALG-ASPIRIN | 2025-04-03 at 09:20:04 | 1       | mild                         |                        |
        | KHC-ALG-ASPIRIN | 2025-05-05 at 17:45:04 | 2       | moderate                     | 2025-04-03 at 09:20:04 |

  Rule: P9. An entry with no id, downloaded twice, keeps its name
    Fernhill's flu shot has <id nullFlavor="NI"/>: it is named from a key of its fields, the same in both downloads.

    Example: Fernhill's flu shot, which has no id, is one record with one revision through the second download
      Then the records have these revisions:
        | record      | arrived                | version | after |
        | FFC-IMM-FLU | 2025-05-20 at 18:50:04 | 1       |       |

  Rule: P10. An entry whose id repeats in its document is named by its document and its place in it
    Fernhill writes one id for Claritin and fluticasone, so each is named by its download and its place, and the adapter
    says the source broke its own definition. Claritin in the second download, FFC-MED-CLARITIN-2, is a record of its
    own. Neither Claritin states a start (P13), and a record with no start joins no other medication (M15), so under the
    rule list's version 21 the matcher keeps the two apart, although they share a product code. The review lists the
    pair as possibly the same medication (M16), and Priya joins it with a Same, J5, which outranks the matcher
    (P15).

    Example: Claritin, under an id Fernhill repeats, is a new record in the second download
      Then the records have these revisions:
        | record             | arrived                | version | after |
        | FFC-MED-CLARITIN   | 2025-05-20 at 18:50:04 | 1       |       |
        | FFC-MED-CLARITIN-2 | 2025-08-12 at 19:05:04 | 1       |       |

    Example: the matcher keeps the second Claritin apart from the first, since neither states a start
      When the pod is read as it stood after "M8"
      Then the medication entries include these:
        | members                              |
        | APP-MED-LORATADINE, FFC-MED-CLARITIN |
        | FFC-MED-CLARITIN-2                   |

    Example: the review lists the two Claritin records as possibly the same medication
      When the pod is read as it stood after "M8"
      Then the review lists:
        | needs                    | records                              |
        | possibly-same-medication | FFC-MED-CLARITIN, FFC-MED-CLARITIN-2 |

  Rule: P11. A repeated id with its status changed is a new record, joined to the old one
    In the second Fernhill download fluticasone's status is completed, and, named by its download as P10 says,
    FFC-MED-FLUTICASONE-2 is a record of its own. Both state the same start, 2024-10-15, so their periods share that
    day, and the matcher joins it to FFC-MED-FLUTICASONE-1 by the same product code (M15, M16).

    It gives no stop, so completed does not say that taking it ended. C-CDA's general guidance says that "most acts in the
    EVN mood usually have a statusCode of "completed"", and C-CDA R2.1's Medication Activity that "Ongoing medications will
    not have a stop date". So the C-CDA adapter writes no status for it and reports the word, and the entry shows the one
    its first download states, active.

    Example: fluticasone, completed in the second download, is a new record joined to the first in one entry, which it leads and still shows active
      Then the medication entries include these:
        | members                                      |
        | FFC-MED-FLUTICASONE-1, FFC-MED-FLUTICASONE-2 |
      And the entry of FFC-MED-FLUTICASONE-2 shows:
        | field         | value                 |
        | status        | active                |
        | lead member   | FFC-MED-FLUTICASONE-2 |

  Rule: P12. A name read through an originalText reference
    Fernhill's problem is coded SNOMED 367498001 with no display name; its name is the narrative's text, Hay fever.

    No example: a name read through a narrative reference is one field the C-CDA adapter maps, and its own tests show
    it.

  Rule: P13. A nullFlavor where a value would be
    Claritin's start is <low nullFlavor="UNK"/>: its version states no start, where fluticasone's states one.

    No example: a nullFlavor is one field the C-CDA adapter maps, and its own tests show it; P10 shows what the missing
    start does here.

  Rule: P14. A vital signs organizer is a panel of observations, and a smoking status a coded observation
    Kestrel Harbor's C-CDA sends its vital signs as a Vital Signs Organizer, KHC-VS-0327 (SNOMED CT 46680005, LOINC
    74728-7), of two Vital Sign Observations at 2025-03-27 11:40 UTC: a systolic blood pressure of 148 mm[Hg],
    KHC-VS-SYSTOLIC-0327 (LOINC 8480-6), and a diastolic of 92 mm[Hg], KHC-VS-DIASTOLIC-0327 (8462-4). Each observation is
    a cascade:Observation record of its own, and the organizer is one too, a panel naming each by its record
    (obo:RO_0002351). Its social history sends a Smoking Status, KHC-SH-SMOKING (LOINC 72166-2), a cascade:Observation
    whose value is coded, its answer SNOMED CT 266919005, never smoked tobacco. Neither section is a note. Its download
    again (E4) says the same in each of those entries, so, as P7 says of the others, it revises none of them, and the
    document is kept though it revises nothing (A10).

    Example: Kestrel Harbor's vital signs organizer is a panel naming its two observations
      When the pod is read as it stood after "E3"
      And the query is:
        """
        PREFIX obo: <http://purl.obolibrary.org/obo/>
        SELECT ?panel ?member ?code ?value ?unit WHERE {
          ?panel a cascade:Observation .
          ?panelVersion prov:specializationOf ?panel ; obo:RO_0002351 ?member .
          ?memberVersion prov:specializationOf ?member ; cascade:testCode ?code ; cascade:resultQuantity ?quantity .
          ?quantity cascade:writtenValue ?value ; cascade:ucumUnit ?unit .
        }
        """
      Then it answers:
        | panel       | member                | code                          | value | unit     |
        | KHC-VS-0327 | KHC-VS-SYSTOLIC-0327  | <http://loinc.org/rdf/8480-6> | "148" | "mm[Hg]" |
        | KHC-VS-0327 | KHC-VS-DIASTOLIC-0327 | <http://loinc.org/rdf/8462-4> | "92"  | "mm[Hg]" |

    Example: Kestrel Harbor's smoking status is an observation whose value is coded
      When the pod is read as it stood after "E3"
      And the query is:
        """
        SELECT ?record ?kind ?answer WHERE {
          ?version prov:specializationOf ?record ; cascade:testCode <http://loinc.org/rdf/72166-2> ;
            cascade:resultValueKind ?kind ; cascade:resultValueCode ?answer .
          ?record a cascade:Observation .
        }
        """
      Then it answers:
        | record         | kind                     | answer                            |
        | KHC-SH-SMOKING | cascade:CodedResultValue | <http://snomed.info/id/266919005> |

    Example: Kestrel Harbor's download again revises none of its entries, and is kept
      When the pod is read as it stood after "E4"
      And the query is:
        """
        SELECT (COUNT(DISTINCT ?revision) AS ?revisions) (COUNT(DISTINCT ?document) AS ?documents) WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:E4> prov:generated ?file }
          GRAPH ?file {
            { ?revision a cascade:Revision }
            UNION
            { ?document a prov:Entity }
          }
        }
        """
      Then it answers:
        | revisions | documents |
        | 0         | 1         |

  Rule: P15. A person joins what the matcher does not
    Priya enters loratadine she takes, APP-MED-LORATADINE (RxNorm 311372); Fernhill lists its brand, FFC-MED-CLARITIN
    (RxNorm 206805). The matcher finds no same code; her Same, J4, joins them. The matcher keeps the second download's
    Claritin apart from the first (P10), and her Same, J5, joins it to them. Her own record leads the entry, as a record
    the person entered leads any it is in (C6).

    Example: the matcher does not join the loratadine Priya entered with Fernhill's Claritin, coded otherwise
      When the pod is read as it stood after "M6"
      Then the matcher has no judgment holding APP-MED-LORATADINE

    Example: her two Sames join her loratadine and both of Fernhill's Claritin records in one entry
      Then the medication entries include these:
        | members                                                  |
        | APP-MED-LORATADINE, FFC-MED-CLARITIN, FFC-MED-CLARITIN-2 |

    Example: with J5, the review lists the Claritin pair no more
      Then the review lists no "possibly-same-medication"

    Example: her loratadine leads that entry, since she entered it
      Then the entry of APP-MED-LORATADINE shows:
        | field       | value              |
        | lead member | APP-MED-LORATADINE |

  Rule: P16. A file that is not well-formed is refused
    kestrel-harbor-health-summary-4.xml (E11) stops inside an element, as a download cut off does.

    Example: the cut-off download is refused and writes nothing
      When the pod is read as it stood after "E11"
      Then that step is refused
      And "E11" wrote no file

  Rule: P17. A CDA that is not a C-CDA is refused
    export_cda.xml (E10) is Apple's CDA of HealthKit samples, whose header claims no US Realm Header: no adapter of its
    media type accepts it.

    Example: Apple's CDA of HealthKit samples is refused and writes nothing
      When the pod is read as it stood after "E10"
      Then that step is refused
      And "E10" wrote no file

  Rule: P18. Two hospitals state the same potassium and the same lisinopril, with a flag and a dose text of their own
    fernhill-family-clinic-summary-3.xml (E12) is Fernhill's third download. It states the potassium of 2025-03-27 as
    FFC-LAB-K-0327, 4.1 mmol/l at 20250327120000+0000 as Kestrel Harbor's two copies do, but with interpretationCode H
    where Kestrel Harbor's C-CDA states N; and Priya's lisinopril as FFC-MED-LISINOPRIL, RxNorm 314076 from 2023-06-15,
    whose narrative reads as Kestrel Harbor's, with "(Historical Med)" after it. A flag or a dose text is not part of
    what makes a result or a product the same, so the matcher joins each across the two hospitals.

    "(Historical Med)" stays on an active medicine on purpose. Epic's C-CDA exports put that suffix on current medicines
    the patient reported, which is the case behind Full Picture's #580; so the entry's statusCode stays active, with an
    open-ended period from 2023-06-15, and only the dose text carries the suffix. The potassium's H is likewise not
    checked against the range: 4.1 mmol/l is inside the stated 3.5 to 5.1, and Fernhill flags it H where Kestrel Harbor
    flags it N. Fernhill's third download lists only the lisinopril. The examples below read the joined entries'
    members, then the flag (interpretation, cascade:resultInterpretationCode) and the dose text (cascade:dosageText, the text of each dosage) of
    the records in them: a runtime that joins but drops either fails them. A runtime's tables need to read those two fields of a record (cascade-runtime-js#1425 adds them).

    Example: Fernhill's potassium, flagged high where Kestrel Harbor's says normal, is one entry with Kestrel Harbor's two
      When the pod is read as it stood after "M9"
      Then the lab-result entries include these:
        | members                                        |
        | KHF-LAB-K-0327, KHC-LAB-K-0327, FFC-LAB-K-0327 |
      And these records have:
        | record          | field          | value |
        | FFC-LAB-K-0327  | interpretation | H     |
        | KHC-LAB-K-0327  | interpretation | N     |

    Example: Fernhill's lisinopril, its dose text suffixed "(Historical Med)", is one entry with Kestrel Harbor's two
      When the pod is read as it stood after "M9"
      Then the medication entries include these:
        | members                                                    |
        | KHF-MED-LISINOPRIL, KHC-MED-LISINOPRIL, FFC-MED-LISINOPRIL |
      And these records have:
        | record             | field     | value                                                        |
        | FFC-MED-LISINOPRIL | dose text | Take 1 tablet by mouth once daily. (Historical Med)          |
        | KHC-MED-LISINOPRIL | dose text | Take 1 tablet by mouth once daily.                           |

  Rule: She claims three profiles as hers
    J1 to J3 each claim the profile one source names for her: KHF-PAT, KHC-PAT and FFC-PAT.

    No example: each example above that reads entries reads records these claims put in them, and Alex's P8 shows the
    profiles a person claims joined in one patient entry.

  Rule: The tables an app holds name her potassium and class her lisinopril
    An app opens her pod with tables of its own (app-names-classes): the published LOINC names, RxNorm product
    ingredients, MED-RT drug classes and MED-RT names, each only the rows her potassium and her lisinopril need, and the
    vocabulary's rule list version 21. Which names an app shows is its own choice, so the example asks only that her
    potassium's code, LOINC 2823-3, joins the held names version. Lisinopril 10 MG Oral Tablet (RxNorm 314076) bears no
    class row: it maps to lisinopril (29046), and FDA classes lisinopril anhydrous (1546022), which maps to lisinopril
    too, as an angiotensin converting enzyme inhibitor (N0000175562) acting by that mechanism (N0000000181).
    That class is not shown here: `tables/medication-classes.rq` reads each entry's lead member and lifecycle, which the
    vocabulary's derivations give and a kit's replay does not derive, so its fixture `medication-classes` holds this case.

    Example: her potassium's code joins the names version the app holds
      When the pod is opened with the tables "app-names-classes" on 2025-08-13 at 09:00
      And the query is:
        """
        PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        SELECT DISTINCT ?record ?name ?version WHERE {
          ?held prov:specializationOf ?record ; cascade:testCode ?code .
          ?version prov:specializationOf/cascade:tableKind cascade:CodeNames .
          GRAPH ?version { ?code skos:prefLabel ?name }
        }
        """
      Then it answers:
        | record         | name                                          | version                                                         |
        | KHF-LAB-K-0327 | "Potassium [Moles/volume] in Serum or Plasma" | Regenstrief LOINC names subset for Priya Natarajan version 2.83 |
        | KHC-LAB-K-0327 | "Potassium [Moles/volume] in Serum or Plasma" | Regenstrief LOINC names subset for Priya Natarajan version 2.83 |
        | KHF-LAB-K-0610 | "Potassium [Moles/volume] in Serum or Plasma" | Regenstrief LOINC names subset for Priya Natarajan version 2.83 |
        | FFC-LAB-K-0327 | "Potassium [Moles/volume] in Serum or Plasma" | Regenstrief LOINC names subset for Priya Natarajan version 2.83 |

  Rule: Her lab results in a LOINC panel she names
    An app opens her pod with tables of its own (app-panels): the published LOINC panel members rows of the Electrolytes
    1998 panel (24326-1), and the vocabulary's rule list version 21. LOINC lists sodium (2951-2), potassium (2823-3) and
    chloride (2075-0) in it, in that order and required (R), bicarbonate (1963-8) and carbon dioxide (2028-9) as
    alternatives (R-a), and the anion gap (33037-3) as optional. Her two potassium entries are in it, and she has no
    sodium and no chloride: the panel is hers to pick, and nothing says her potassium was drawn in it.

    No example: `tables/panel-results.rq` reads each entry's lead member, which the vocabulary's derivations give and a
    kit's replay does not derive; its fixture `panel-results` holds this case.

  Rule: An estradiol tablet is an estrogen, told from a product of fluoroestradiol F-18 by its precise ingredient
    Priya enters estradiol 1 MG Oral Tablet (RxNorm 197658) she takes. An app opens her pod with tables of its own
    (app-precise): RxNorm product ingredients that state precise ingredients, MED-RT drug classes and MED-RT names, each
    only the rows her estradiol needs, and the vocabulary's rule list version 21. Estradiol (4083) and its precise
    ingredient fluoroestradiol F-18 (2372221) are classed differently: FDA gives estradiol Estrogen [EPC] (N0000175825)
    and Estrogen Receptor Agonists [MoA] (N0000000100), and fluoroestradiol F-18 Radioactive Diagnostic Agent [EPC] and
    Positron Emitting Activity [MoA]. The version gives her tablet no precise ingredient, and it states precise
    ingredients (estradiol valerate 10 MG/ML Injectable Solution, 310189, has one), so her tablet holds estradiol itself
    and is in estradiol's own classes. Asked the published tables/medication-classes.rq, which cannot tell the two
    apart, it is in neither.

    No example: `tables/medication-classes-through-precise-ingredients.rq` reads each entry's lead member, which the
    vocabulary's derivations give and a kit's replay does not derive; its fixture
    `medication-classes-through-precise-ingredients` holds this case.
