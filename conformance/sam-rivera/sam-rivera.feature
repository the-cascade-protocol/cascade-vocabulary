Feature: Sam Rivera's pod
  Sam Rivera is 11, and his mother, Alex, runs his pod. This spring two things worry the family: Sam gets short of
  breath and wheezy when he runs, and his left knee hurts after football. His grandmother, his coach, an AI assistant
  and his clinic each have something to say about them, and the clinic's own records arrive as FHIR, twice. Sam's pod
  shows how an app keeps every one of those voices apart: who said each thing, how they knew it and who wrote it down,
  and what became of it, whether someone agreed, declined, linked it to something else, noted a question, or took it
  back. Nothing anyone said is deleted.

  The scenario, https://github.com/the-cascade-protocol/cascade-vocabulary/issues/623: Sam's story, steps S1 to S15, and
  under each thing it plants what happens in it. A record, a profile, a judgment and a note are named by the handle
  expected/handles.json gives it: LV is Larkspur Valley Health's FHIR, APP an entry made in Sam's pod. Sam's family is
  named as his pod is created, in an entry of his own, and Alex runs the pod from then on. Her app opens the pod with the vocabulary's rule list version
  19 and the drug products table Sam's inhaler is in (app-drug-products). The AI assistant's suggestion (S11) is an entry
  that names the assistant as the one who asserts it, which Alex lets it write: the one it would make through a door that
  asks her is hers, not the assistant's (consent.feature, Y3).

  Background: Sam's story
    Given a new pod for Sam on 2026-03-01 at 08:00
    And the pod is opened with the tables "app-drug-products" on 2026-03-01 at 08:01
    And Sam enters "family" on 2026-03-01 at 08:05
    And Alex runs Sam's pod
    And Alex enters "S1" on 2026-03-01 at 19:30
    And Alex files the judgment "J1" on 2026-03-01 at 19:31
    And the export "x-s2" is imported on 2026-03-02 at 19:00:04 (S2)
    And Alex files the judgment "J2" on 2026-03-02 at 19:00:30
    And the matcher runs on the records of "S2" on 2026-03-02 at 19:01 (M1)
    And Alex enters "S3" on 2026-03-03 at 17:45
    And Alex enters "S4" on 2026-03-05 at 18:20
    And Alex enters "S5" on 2026-03-06 at 07:10
    And Alex enters "S6" on 2026-03-08 at 16:00
    And Alex files the judgment "J3" on 2026-03-12 at 20:00 (S7)
    And Alex files the judgment "J4" on 2026-03-12 at 20:15 (S8)
    And Alex files the note "N1" on 2026-03-12 at 20:16
    And Alex files the note "N2" on 2026-03-15 at 21:00 (S9)
    And Alex enters "S10" on 2026-03-21 at 09:00
    And Alex enters "S11" on 2026-03-22 at 19:00
    And Alex files the judgment "J5" on 2026-03-23 at 08:00 (S12)
    And Alex files the judgment "J6" on 2026-03-23 at 08:05
    And the export "x-s13" is imported on 2026-03-24 at 09:00:04 (S13)
    And the matcher runs on the records of "S13" on 2026-03-24 at 09:01 (M2)
    And Alex files the judgment "J7" on 2026-03-25 at 18:00 (S14)
    And Alex files the judgment "J8" on 2026-03-26 at 20:00 (S15)
    And Alex files the judgment "J9" on 2026-03-26 at 20:01

  Rule: W1. Four kinds of maker, how each knew, and who wrote it down
    The subject (S3), a related person (S1, S4, S5, S6), a model (S11) and an organisation (S2, S13) each make claims.
    Each person or model says how they know, by five of the six bases, and Alex writes down every entry, so in S3, S6 and
    S11 the one who asserts is not the one who records; a record from a FHIR download is the clinic's, by its document.

    Example: every first claim about Sam names its maker, how the maker knew it, and who wrote it down
      When the pod is read as it stood after "S13"
      And the query is:
        """
        SELECT ?record ?maker ?basis ?recorder WHERE {
          ?revision a cascade:Revision ; cascade:revisionOf ?record ; prov:wasGeneratedBy ?act .
          FILTER NOT EXISTS { ?revision prov:wasRevisionOf ?earlier }
          FILTER NOT EXISTS { ?record a ?kind FILTER (?kind IN (cascade:RelatedPerson, cascade:PatientProfile)) }
          { ?act prov:qualifiedAssociation ?asserting .
            ?asserting prov:hadRole cascade:AuthorRole ; prov:agent ?maker .
            OPTIONAL { ?asserting cascade:basis ?basis }
            ?act prov:qualifiedAssociation [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] }
          UNION
          { ?revision prov:wasDerivedFrom/prov:wasAttributedTo/rdfs:label ?maker }
        }
        """
      Then it answers:
        | record              | maker                                           | basis                               | recorder |
        | APP-MED-ALBUTEROL   | Alex                                            | cascade:RemembersIt                 | Alex     |
        | LV-CON-ASTHMA       | "Larkspur Valley Health"                        |                                     |          |
        | LV-MED-ALBUTEROL    | "Larkspur Valley Health"                        |                                     |          |
        | APP-CON-KNEE        | Sam                                             |                                     | Alex     |
        | APP-OBS-LIMP        | Alex                                            | cascade:WasToldIt                   | Alex     |
        | APP-OBS-TEMPERATURE | Alex                                            | cascade:MeasuredIt                  | Alex     |
        | APP-CON-WHEEZING    | Rosa                                            | cascade:SawItHappen                 | Alex     |
        | APP-CON-EIA         | <urn:uuid:8a1506aa-e35d-4e10-990d-42fb7c5c158b> | cascade:WorkedItOutFromOtherRecords | Alex     |
        | LV-CON-OSGOOD       | "Larkspur Valley Health"                        |                                     |          |

    Example: the limp is an observation in words and the temperature one with a quantity
      When the query is:
        """
        SELECT ?record ?test ?kind ?text ?value ?unit WHERE {
          ?record a cascade:Observation .
          ?version prov:specializationOf ?record ; cascade:testName ?test ; cascade:resultValueKind ?kind .
          OPTIONAL { ?version cascade:resultValueText ?text }
          OPTIONAL { ?version cascade:resultQuantity ?quantity . ?quantity cascade:decimalValue ?value ; cascade:ucumUnit ?unit }
        }
        """
      Then it answers:
        | record              | test               | kind                        | text                        | value | unit  |
        | APP-OBS-LIMP        | "Limp"             | cascade:TextResultValue     | "Sam limped after practice" |       |       |
        | APP-OBS-TEMPERATURE | "Body temperature" | cascade:QuantityResultValue |                             | 38.5  | "Cel" |

    Example: the AI assistant that made a claim is a model, named with its version
      When the query is:
        """
        SELECT ?name ?version WHERE {
          <urn:uuid:8a1506aa-e35d-4e10-990d-42fb7c5c158b> a prov:SoftwareAgent ; rdfs:label ?name ; pav:version ?version
        }
        """
      Then it answers:
        | name           | version   |
        | "AI assistant" | "2026-11" |

  Rule: W2. Words as typed, kept on their version, and kept across an edit
    Sam's own words (S3) and Rosa's (S6) are kept on the versions that say them. When Alex corrects Sam's concern to the
    left knee (S10), the correction is a second version of the same record, after the first, and the first version,
    with Sam's words, is still the record's.

    Example: Sam's knee concern has his words on its first version and Alex's correction as its second
      Then the records have these revisions:
        | record           | arrived             | version | condition name | narrative text                  | after               |
        | APP-CON-KNEE     | 2026-03-03 at 17:45 | 1       | Knee pain      | my knee hurts after football    |                     |
        | APP-CON-KNEE     | 2026-03-21 at 09:00 | 2       | Left knee pain |                                 | 2026-03-03 at 17:45 |
        | APP-CON-WHEEZING | 2026-03-08 at 16:00 | 1       | Wheezing       | I saw Sam wheezing in my garden |                     |

    Example: the correction is Alex's, and the first version is still Sam's
      When the query is:
        """
        SELECT ?record ?at ?maker ?recorder WHERE {
          ?revision a cascade:Revision ; cascade:revisionOf ?record ; prov:generatedAtTime ?at ; prov:wasGeneratedBy ?act .
          { ?revision prov:wasRevisionOf ?other } UNION { ?other prov:wasRevisionOf ?revision }
          ?act prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole ; prov:agent ?maker ] ,
                                         [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
        }
        """
      Then it answers:
        | record       | at                                   | maker | recorder |
        | APP-CON-KNEE | "2026-03-03T17:45:00Z"^^xsd:dateTime | Sam   | Alex     |
        | APP-CON-KNEE | "2026-03-21T09:00:00Z"^^xsd:dateTime | Alex  | Alex     |

  Rule: W3. Two FHIR downloads from his clinic, the second adding one record
    The first download (S2) brings the asthma diagnosis and the albuterol prescription, and Alex says the clinic's
    profile is Sam's (J2). The prescription and the inhaler Alex entered (S1) name one drug product, which the table
    lists, and their periods share a day, so the matcher joins them (M1). The second download (S13) brings the visit's
    diagnosis, provisional; its two unchanged records write nothing, and the matcher's run on it joins nothing (M2).

    Example: the clinic's prescription and the inhaler Alex entered are one medication, and the clinic's records are Sam's
      When the pod is read as it stood after "M1"
      Then the matcher's judgments holding APP-MED-ALBUTEROL are:
        | justification     | members                             |
        | same product code | APP-MED-ALBUTEROL, LV-MED-ALBUTEROL |
      And the medications view holds these entries:
        | members                             |
        | APP-MED-ALBUTEROL, LV-MED-ALBUTEROL |
      And these records have:
        | record        | field   | value |
        | LV-CON-ASTHMA | subject | Sam   |

    Example: the second download writes only the visit's diagnosis
      Then no file that "S13" wrote names LV-CON-ASTHMA
      And no file that "S13" wrote names LV-MED-ALBUTEROL
      And LV-CON-OSGOOD has these revisions:
        | arrived                | version | verification status | after |
        | 2026-03-24 at 09:00:04 | 1       | provisional         |       |

    Example: the matcher's run on the second download joins nothing
      Then "M2" wrote these matcher judgments:
        | justification | members |

  Rule: W4. Verdicts: still taking, not sure, agreed and declined
    Alex says Sam is taking the inhaler (J1), and when it runs out she is not sure (J3), which replaces her first answer;
    both are kept. Alex agrees with the AI assistant's suggestion (J5) and Sam declines it (J6), which Alex writes down.
    A decline removes nothing: the suggestion is still in the conditions view.

    Example: each verdict names its author, who wrote it down, its claim and any answer it replaces
      When the query is:
        """
        SELECT ?judgment ?verdict ?author ?recorder ?claim ?replaces WHERE {
          ?judgment a cascade:Judgment ; cascade:verdict ?verdict ; prov:wasAttributedTo ?author ; prov:hadMember ?claim ;
            prov:wasGeneratedBy/prov:qualifiedAssociation [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
          FILTER (?verdict IN (cascade:Taking, cascade:NotSureIfTaking, cascade:Agreed, cascade:Declined))
          OPTIONAL { ?judgment dct:replaces ?replaces }
        }
        """
      Then it answers:
        | judgment | verdict                 | author | recorder | claim             | replaces |
        | J1       | cascade:Taking          | Alex   | Alex     | APP-MED-ALBUTEROL |          |
        | J3       | cascade:NotSureIfTaking | Alex   | Alex     | APP-MED-ALBUTEROL | J1       |
        | J5       | cascade:Agreed          | Alex   | Alex     | APP-CON-EIA       |          |
        | J6       | cascade:Declined        | Sam    | Alex     | APP-CON-EIA       |          |

    Example: Alex's agreement counts, and Sam's decline leaves the suggestion in the conditions view
      Then J5 counts
      And the conditions view holds these entries:
        | members     |
        | APP-CON-EIA |

  Rule: W5. Links from one claim to another
    Alex links the limp to the knee pain it supports (J4, S8), and her knee concern to the clinic's diagnosis it is about
    (J8, S15). A link changes neither record.

    Example: each link names the claim it is from and the claim it is to
      When the query is:
        """
        SELECT ?judgment ?verdict ?from ?to ?author WHERE {
          ?judgment cascade:verdict ?verdict ; cascade:fromMember ?from ; prov:hadMember ?to ; prov:wasAttributedTo ?author .
          FILTER (?to != ?from)
        }
        """
      Then it answers:
        | judgment | verdict              | from         | to            | author |
        | J4       | cascade:SupportsLink | APP-OBS-LIMP | APP-CON-KNEE  | Alex   |
        | J8       | cascade:IsAboutLink  | APP-CON-KNEE | LV-CON-OSGOOD | Alex   |

  Rule: W6. A note and a question, and the question withdrawn
    Alex adds a note to the knee concern (N1, S8) and writes a question to ask at the visit (N2, S9). The visit answers
    it, and she withdraws it (J9, S15): the question is still in the pod, beside its withdrawal.

    Example: the note and the question name their target and author, and the question its withdrawal
      When the query is:
        """
        SELECT ?note ?motivation ?target ?author ?withdrawnBy WHERE {
          ?note a oa:Annotation ; oa:motivatedBy ?motivation ; oa:hasTarget ?target ; prov:wasAttributedTo ?author .
          OPTIONAL { ?withdrawal prov:invalidated ?note ; prov:wasAssociatedWith ?withdrawnBy }
        }
        """
      Then it answers:
        | note | motivation     | target       | author | withdrawnBy |
        | N1   | oa:commenting  | APP-CON-KNEE | Alex   |             |
        | N2   | oa:questioning | APP-CON-KNEE | Alex   | Alex        |

  Rule: W7. A claim withdrawn by its maker, written down by the one who runs the pod
    Rosa thinks again: it was his hay fever. She asks Alex to take her claim back (J7, S14), so the withdrawal is Rosa's,
    with her reason, and Alex records it. The claim stays in the pod and in its view.

    Example: Rosa's withdrawal names her, her reason and Alex as its recorder
      When the query is:
        """
        SELECT ?withdrawn ?by ?role ?recorder ?reason WHERE {
          ?withdrawal prov:invalidated ?withdrawn ; prov:wasAssociatedWith ?by ; dct:description ?reason ;
            prov:qualifiedAssociation [ prov:agent ?by ; prov:hadRole ?role ] ,
                                      [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
          FILTER (?role != cascade:EntererRole)
        }
        """
      Then it answers:
        | withdrawn        | by   | role                      | recorder | reason                    |
        | APP-CON-WHEEZING | Rosa | cascade:RelatedPersonRole | Alex     | "it was his hay fever"@en |

    Example: the claim Rosa withdrew is still in the conditions view
      Then the conditions view holds these entries:
        | members          |
        | APP-CON-WHEEZING |
