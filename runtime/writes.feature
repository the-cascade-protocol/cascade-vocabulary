Feature: The calls that write
  An app writes to a pod with six calls, four of which take a JSON body: enter, judge, annotate and retract (import and
  connect take files, U1). Each of the four is the POST of one JSON object, the
  body, to /api/<call> (POST /api/annotate), on a session the host binds: the request carries no requesting person,
  which the host's session for the caller supplies, and the body names no pod, which a host serving several says as it
  does for its reads. Each call answers, in JSON, the references of what it wrote, or writes nothing and answers why.
  What the pod holds after each is what the rules already say of an entry (A12), a judgment, a note and a retraction
  (N10, N16); these rules say what each call takes, answers and refuses. Every call, written or refused, also makes
  one audit record, as V2's every-write rule says; no example here reads it.

  Ben's entry holds his peanut allergy and his asthma, his family entry his mother Sally, and his inhalers entry two
  medicines he takes. Dev's pairs hold allergies, procedures and shots, and his references/ the matcher's tables.
  Each body is scripted-input/<person>/writes/<name>.json, and the name's first word is its call.

  Rule: D1. A write is one JSON body on a session, and answers the references of what it wrote, or writes nothing and says why
    The body holds only the keys its call takes, each rule below naming them, and always id (D2). Every call takes
    draftedByModel, the model that drafted what is said (D7), saidAt, when it was said (D1a), and saidBy, who said it: the person:<id> reference, or the full name, of the pod's subject or a related person the pod
    holds. Left out, it is the session's requesting person. With neither, the write is refused: every entry, judgment,
    note and retraction names who said it. That person is named as A12 and N10 name an author, in cascade:PatientRole
    for the subject and cascade:RelatedPersonRole for a related person, and whoever runs the pod is its recorder, in
    cascade:EntererRole, as they say: a body never names the recorder. A session for no one has no recorder, so a
    write on it is refused even when its body names who said it.

    A thing a body names, a member, a target, what is retracted, a field's record or who said it, is named by its
    short reference (short-references.feature) or by its full name. A call writes the full name.

    A call that wrote answers 200 and an object of references, each rule below naming its keys. A call that wrote
    nothing answers 400, as every refusal of a pod's API does, and one of two objects:
    - { "written": false, "invalid": [...] }, listing its references that are not valid: badly written, naming nothing
      the pod holds, or naming a thing of another kind than their kind word. Each is { "key", "ref" }: the key the body
      wrote it under (the name of the field, for a reference in an entered record) and the reference as the body wrote
      it, once for each key it was in, in the order the body gave them within each key. The call's audit record says why in the same
      words, each as its key and reference, then "is no valid reference" or "are no valid reference". A check of
      references on their own answers them with no key.
    - { "written": false, "refused": "<why>" }, when the rules refuse it, why in the runtime's own words.
    A body that is not a JSON object, holds a key its call does not take, lacks one it needs, or holds a value of no
    shape its call takes is refused: an id that is no lower-case urn:uuid:, a list with nothing in it, a text with no
    character, a saidAt that is no time and not unknown, a purpose that is none of its two, and an empty name, saidBy's too (an empty name is no reference
    written badly, it is none). A body of its call's shape with any invalid reference answers invalid. Otherwise the
    rules may refuse it: a valid reference to a thing the call does not take, as an entry where a call takes records,
    is refused, not invalid. A call that wrote nothing is a refused step, and writes nothing but its audit record.

    Example: what Sally said is attributed to her, in her role, and written down by whoever runs the pod
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "family" on 2026-02-01 at 08:40
      When Ben writes "judge-sally-agrees-with-the-peanut-allergy" on 2026-02-02 at 18:00
      And the query is:
        """
        SELECT ?verdict ?member ?asserter ?asserterRole ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-sally-agrees-with-the-peanut-allergy> prov:generated ?file }
          GRAPH ?file {
            ?judgment a cascade:Judgment ; cascade:verdict ?verdict ; prov:hadMember ?member ;
              prov:wasAttributedTo ?asserter ; prov:wasGeneratedBy ?act .
            ?act prov:qualifiedAssociation [ prov:hadRole ?asserterRole ; prov:agent ?asserter ] ,
                                           [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            FILTER (?asserterRole != cascade:EntererRole)
          }
        }
        """
      Then it answers:
        | verdict        | member           | asserter | asserterRole              | recorder |
        | cascade:Agreed | allergy "Peanut" | Sally    | cascade:RelatedPersonRole | Ben      |

    Example: a write on a session for no one, whose body names no one who said it, is refused
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When an app writes "annotate-asthma-comment" with no requesting person on 2026-02-03 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused |
        | false   | true    |

  Rule: D1a. What was said on an earlier day keeps that day, and what was said on a day no one knows states none
    Every call takes saidAt: when the person said it, a time to the second with its zone, or the word unknown. Left out,
    they say it now: the call's own time. So an app that reads the acts out of one pod and puts them into another keeps
    when each was said. It is the time the pod states of the act, prov:generatedAtTime of a judgment or a note,
    prov:startedAtTime of a retraction or an entry's session, which FHIR R4 has as Provenance.occurred[x] ("The period during
    which the activity occurred."), and every reader that ranks by when something was said reads it. When the pod was
    told is another time, Provenance.recorded ("The instant of time at which the activity was recorded."), and never the
    app's to say: the call's audit record states it, by the runtime's own clock (U1). A judgment given a saidAt states it too,
    as pav:createdOn ("The date of creation of the resource representation."): only that, or a day no one knows, says that it
    was put in after it was said. Its time alone never does, since a clock that runs behind gives the same one. A time later than the call's is
    refused: no one has said it yet. So is a day alone or a time with no zone, since the pod would have to make up the
    rest.

    Unknown is for what was said on a day no one knows. The act then states no time but why it has none, as a version
    does of a date its source says is unknown (N3): cascade:valueAbsentForReason, the node <act>#absent-generatedAtTime or
    <act>#absent-startedAtTime, its cascade:absentReasonCode FHIR's code unknown ("The value is expected to exist but is
    not known."). No standard says how such an act ranks beside others, so this is our choice: it never counts as
    later than one whose day is known, and never as said at the call. An answer of an unknown day replaces none, and the
    entry's own answer is one whose day is known (L3), a NotAbout of one outranks no About (M2a), and an entry the person made on a known day ends a Before or an
    Erroneous of an unknown one (C2).

    Scenario Outline: a <what> put in with the day it was said states that day, and says it on no other
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "inhalers" on 2026-02-01 at 08:40
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      When Ben writes "<body>" on 2026-03-02 at 09:00
      And the query is:
        """
        SELECT DISTINCT ?at ?absent ?reason WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:<body>> prov:generated ?file }
          GRAPH ?file {
            ?act prov:qualifiedAssociation|(prov:wasGeneratedBy/prov:qualifiedAssociation) ?association .
            FILTER (isIRI(?act))
            OPTIONAL { ?act prov:generatedAtTime|prov:startedAtTime ?at }
            OPTIONAL { ?act cascade:valueAbsentForReason [ cascade:absentValueProperty ?absent ; cascade:absentReasonCode ?reason ] }
          }
        }
        """
      Then it answers:
        | at   | absent   | reason   |
        | <at> | <absent> | <reason> |

      Examples:
        | what                         | body                                               | at                                   | absent               | reason                                                            |
        | judgment                     | judge-taking-ventolin-said-in-january              | "2026-01-15T09:00:00Z"^^xsd:dateTime |                      |                                                                   |
        | note                         | annotate-asthma-comment-said-in-january            | "2026-01-15T09:00:00Z"^^xsd:dateTime |                      |                                                                   |
        | judgment of an unknown day   | judge-taking-ventolin-said-on-an-unknown-day       |                                      | prov:generatedAtTime | <https://ns.cascadeprotocol.org/codes/data-absent-reason/unknown> |
        | retraction of an unknown day | retract-the-peanut-question-said-on-an-unknown-day |                                      | prov:startedAtTime   | <https://ns.cascadeprotocol.org/codes/data-absent-reason/unknown> |

    Scenario Outline: a judgment <what> <says> that it was put in after it was said
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "<body>" on 2026-03-02 at 09:00
      And the query is:
        """
        SELECT ?putIn WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:<body>> prov:generated ?file }
          GRAPH ?file { ?judgment a cascade:Judgment . BIND (EXISTS { ?judgment pav:createdOn ?on } AS ?putIn) }
        }
        """
      Then it answers:
        | putIn   |
        | <putIn> |

      Examples:
        | what                        | says          | body                                  | putIn |
        | given the day it was said   | says          | judge-taking-ventolin-said-in-january | true  |
        | said now                    | does not say  | judge-taking-ventolin                 | false |

    Scenario Outline: an entry said <when> states that day for its session, and says it on no other
      Given a new pod for Dev on 2026-02-01 at 08:00
      When Dev writes "<body>" on 2026-03-02 at 09:00
      And the query is:
        """
        SELECT ?at ?absent ?reason WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:<body>> prov:generated ?file }
          GRAPH ?file {
            ?act a cascade:HandEntrySession .
            OPTIONAL { ?act prov:startedAtTime ?at }
            OPTIONAL { ?act cascade:valueAbsentForReason [ cascade:absentValueProperty ?absent ; cascade:absentReasonCode ?reason ] }
          }
        }
        """
      Then it answers:
        | at   | absent   | reason   |
        | <at> | <absent> | <reason> |

      Examples:
        | when                         | body                                               | at                                   | absent               | reason                                                            |
        | in January                   | enter-hay-fever-said-in-january                    | "2026-01-15T09:00:00Z"^^xsd:dateTime |                      |                                                                   |
        | on a day no one knows        | enter-hay-fever-said-on-an-unknown-day             |                                      | prov:startedAtTime   | <https://ns.cascadeprotocol.org/codes/data-absent-reason/unknown> |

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
        | taking answer at       |                                                             |
        | taking answer judgment | the judgment "judge-taking-ventolin-said-on-an-unknown-day" |

    Scenario Outline: an answer said <when> is refused, and writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "<body>" on 2026-03-02 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused |
        | false   | true    |

      Examples:
        | when                | body                                      |
        | later than the call | judge-taking-ventolin-said-in-december    |
        | on a day alone      | judge-taking-ventolin-said-on-a-day-alone |

  Rule: D2. A write keeps the id its app minted, and the same id again answers the first write and writes nothing new
    A body's id is a urn:uuid: in lower case that the app mints once: the name of the entry session for enter (N7),
    from which its records are named (N2), and the name of the judgment, the note or the retraction for the others
    (N10). The reference a call answers is worked out from it. A body whose id names what a write of the same call
    and the same body wrote is a retry: it writes nothing new and answers what the first wrote, as it stands now.
    The first write's time, requesting person and app stand, whoever sends it again. Two bodies are the same when
    they are the same JSON value, whatever the order of their keys and their spacing. An id the pod already names
    otherwise, by another body, another call, or a thing no write made, is refused. A write that wrote nothing leaves
    its id free: the same body again is a new write.

    Example: the same body again answers what the first wrote, and writes nothing new
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      When Ben writes "annotate-peanut-question" on 2026-02-04 at 09:00 (retry)
      Then "retry" wrote no file
      And it answers:
        | annotation                          |
        | the note "annotate-peanut-question" |

    Example: a write that wrote nothing leaves its id free, so the same body after the pod holds what it named is a new write
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben writes "judge-same-inhalers" on 2026-02-01 at 08:35 (first)
      And Ben enters "inhalers" on 2026-02-01 at 08:40
      And Ben writes "judge-same-inhalers" on 2026-02-02 at 09:00 (again)
      Then "first" wrote no file
      And it answers:
        | judgment                           |
        | the judgment "judge-same-inhalers" |

  Rule: D3. enter writes new records in one entry session, matches them, and answers each record, its version and its entry
    The body is { id, records, saidBy }: records is a list of at least one { kind, fields }. kind is the word the
    runtime's API names a kind of record by (allergy, condition, medication, lab-result, related-person) or its class's
    IRI; a kind the pod files nowhere is refused (A14). fields holds the version's content, each key the name of a
    property the vocabulary defines in its namespace (conditionName, onsetDate), or, of a related person, a family
    history or a practitioner only, name for
    foaf:name (no other FOAF key is taken; a patient profile's name is cascade:name, a node), and each value:
    - for a property whose values are literals, a JSON string, number or boolean, typed by the property's declared
      range: a string for xsd:string, rdfs:Literal or no range, a whole number for xsd:integer, a number for
      xsd:decimal, true or false for xsd:boolean. A date or a time takes, of the range's types, the one its form shows:
      2019 xsd:gYear, 2019-04 xsd:gYearMonth, 2019-04-12 xsd:date, and 2019-04-12T10:00:00Z xsd:dateTime. A code is
      { "system", "code" }, the literal of the code typed by the system's URI, as cascade:relationshipToSubject holds
      it: "MTH"^^<http://terminology.hl7.org/CodeSystem/v3-RoleCode>;
    - for a property whose values are IRIs, a code's IRI or a record's full name, a reference, or
      { "system", "code" }: the code in the cascade:CodeSystem whose cascade:codingSystemUri is system, its IRI that
      system's void:uriSpace followed by the code encoded as cascade:CodeSystem says;
    - for a property whose range is a node class, a nested value: an object, or a list of them, one for each node, whose
      keys are the local names of the properties of that node's class and whose values are typed as these are, and may
      hold nodes of their own. The classes that take it are cascade:StructuredDosage (a medication's structuredDosage),
      cascade:DispenseRequest (a medication's dispenseRequest), cascade:InitialFill (a dispense request's initialFill),
      cascade:Ingredient and cascade:Batch (a medication's or a dispense's ingredient and batch),
      cascade:RequestedSubstitution (a medication's requestedSubstitution), cascade:DispensedSubstitution (a dispense's
      dispensedSubstitution), cascade:FamilyMemberCondition (a family history's familyMemberCondition),
      cascade:AllergyReaction (an allergy's reaction), cascade:ReferenceRange (a lab result's, an observation's or a
      component's referenceRange), cascade:ObservationComponent (a lab result's or an observation's component),
      cascade:SampledData (a lab result's, an observation's or a component's sampledData), cascade:ReportMedia (a
      report's media), cascade:ConditionStage and cascade:ConditionEvidence (a condition's stage and evidence),
      cascade:VaccinationProtocol and cascade:VaccinationReaction (a vaccination's protocolApplied and
      vaccinationReaction), cascade:FocalDevice (a procedure's focalDevice), cascade:Address and cascade:ContactPoint
      (a related person's, an organization's, a patient profile's or a contact party's address and contactPoint),
      cascade:PersonName (a patient profile's or a contact party's name), cascade:Communication, cascade:Race,
      cascade:Ethnicity, cascade:TribalAffiliation and cascade:ContactParty (a patient profile's communication, race,
      ethnicity, tribalAffiliation and contactParty), cascade:HealthcareParticipant (every property whose range it is: a
      procedure's performer, a visit's encounterParticipant, a dispense request's intendedDispenser and the others) and
      cascade:Quantity (every property whose range it is: a dosage's doseQuantity, a range's referenceRangeLow, a
      vaccination's vaccineDoseQuantity, a lab result's resultQuantity, an ageAtOnset and the others). A node of any other class
      (cascade:Attachment, a padded time, a value absent for a reason) is not entered. Four classes hold properties of
      another vocabulary, whose keys are their local names too: of a name, givenName, familyName and name (FOAF); of a
      participant, name (FOAF); of an
      address, street-address, locality, region, postal-code and country-name (vCard); of a communication, language
      (dct:language). The runtime names each node from its content by N3, so two identical ones in one
      list are one node, and of a reaction, a component, a range or a quantity that merges the answer says nothing:
      two that say the same are one fact said twice, and none of it is lost. Of two dosages that merge it does: a dose
      written twice may be one written by mistake or a second one meant, and only the person can say, so the record's
      item in the answer holds dosagesMerged, each dosage node that more than one value named and how many did;
    - a list of these for several values.
    A key the vocabulary does not define as a property, a value its range cannot hold, a nested value for a property whose
    range is no node class, a nested key that is no property of its node's class, a system no cascade:CodeSystem
    names, and any other object, are refused. Among them, which the schema cannot tell from a node and the pod must: an
    empty object `{}` given as a node, and a `{system, code}` object given as a node (a code is not a node of a range's
    or a dosage's class). A medication's fields say whether
    it is a request for the medication or a report of its use (cascade:prescribedOrReported), the one content every
    version needs. Each
    version of a clinical record names the pod's subject as its cascade:patient unless its fields name one.

    A related person is a record of kind related-person, or of the full name of cascade:RelatedPerson, whose own fields are
    name, relationshipToSubject, relationshipToSubjectText, relationshipToSubjectSince, address and contactPoint, none of them needed; as for
    every kind, any other cascade: property is taken and left to the shapes. It is filed as every other record is, in the entry the session writes (A12); its version names no cascade:patient. The
    shape of a related person takes the relationship as a code of HL7 v3 RoleCode or of HL7 v2 table 0131 and no
    other, and refuses the entry when it is in another system. The person is answered by its person: reference alone,
    { "ref" }: a person has no version or entry reference. That reference then names who said a write (D1) and whose
    session it is, and the pod's people hold the person.

    The pod then holds the entry A12 writes whose session is id, a cascade:HandEntrySession started at the call's
    time, or when the body says it was said (D1a), its author and recorder as D1 says, and whose drafts are the records in the body's order: each record is
    named by N2 from id and its position, from 0, with its version (N3) and a first revision. The call then runs the
    matcher on the session's records (M1), and answers { "records": [{ "ref", "version", "entry" }] }, one item for
    each record in the body's order: the record (@r), its version (@v) and the entry that holds it after the match
    (@e), or, for a related person, { "ref" } with its person: reference.

    No example here shows nested values: no scripted input enters one. tests/test_api_schemas.py shows what the schema
    takes and refuses of them; what the pod refuses is its own rule's.

    Example: an allergy and a condition entered in one call are an entry's records, typed by their ranges, and the allergy joins the one of its code
      Given a new pod for Dev on 2026-04-01 at 09:00
      And Dev enters "pairs" on 2026-04-02 at 09:00
      When Dev writes "enter-asthma-and-codeine" on 2026-04-03 at 09:00
      Then it answers:
        | ref                                     | version                                              | entry                                      |
        | condition "Asthma"                      | version 1 of condition "Asthma"                      | the entry of condition "Asthma"            |
        | allergy RxNorm 2670 "Codeine phosphate" | version 1 of allergy RxNorm 2670 "Codeine phosphate" | the entry of allergy RxNorm 2670 "Codeine" |
      When the query is:
        """
        SELECT ?record ?onset ?code ?patient ?asserter ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:enter-asthma-and-codeine> prov:generated ?sessionFile , ?versionFile }
          GRAPH ?sessionFile {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole , cascade:PatientRole ; prov:agent ?asserter ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
          }
          GRAPH ?versionFile {
            ?version prov:specializationOf ?record ; cascade:onsetDate ?onset ; cascade:patient ?patient .
            OPTIONAL { ?version cascade:allergenCode ?code }
          }
        }
        """
      Then it answers:
        | record                                  | onset                     | code                                               | patient | asserter | recorder |
        | condition "Asthma"                      | "2019"^^xsd:gYear         |                                                    | Dev     | Dev      | Dev      |
        | allergy RxNorm 2670 "Codeine phosphate" | "2019-04"^^xsd:gYearMonth | <https://ns.cascadeprotocol.org/codes/rxnorm/2670> | Dev     | Dev      | Dev      |

    Example: a medication entered as a supplement states it, as a boolean, on its version
      Given a new pod for Dev on 2026-04-01 at 09:00
      When Dev writes "enter-a-supplement" on 2026-04-03 at 09:00
      Then it answers:
        | ref                    | version                             | entry                               |
        | medication "Melatonin" | version 1 of medication "Melatonin" | the entry of medication "Melatonin" |
      When the query is:
        """
        SELECT ?record ?supplement ?source WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:enter-a-supplement> prov:generated ?versionFile }
          GRAPH ?versionFile {
            ?version prov:specializationOf ?record ; cascade:supplement ?supplement ; cascade:prescribedOrReported ?source .
          }
        }
        """
      Then it answers:
        | record                 | supplement | source        |
        | medication "Melatonin" | true       | "reportedUse" |

    Example: a parent entered with a name, a relationship and since when is a related person, answered by a person reference alone
      Given a new pod for Dev on 2026-04-01 at 09:00
      When Dev writes "enter-a-parent" on 2026-04-03 at 09:00
      Then it answers:
        | ref   |
        | Anita |
      When the query is:
        """
        SELECT ?person ?name ?relationship ?since ?patient WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:enter-a-parent> prov:generated ?recordFile , ?versionFile }
          GRAPH ?recordFile { ?person a cascade:RelatedPerson }
          GRAPH ?versionFile {
            ?version prov:specializationOf ?person ; foaf:name ?name ;
              cascade:relationshipToSubject ?relationship ; cascade:relationshipToSubjectSince ?since .
            OPTIONAL { ?version cascade:patient ?patient }
          }
        }
        """
      Then it answers:
        | person | name    | relationship                                               | since             | patient |
        | Anita  | "Anita" | "MTH"^^<http://terminology.hl7.org/CodeSystem/v3-RoleCode> | "2015"^^xsd:gYear |         |

    Scenario Outline: an entry <why> is refused, and writes nothing
      Given a new pod for Dev on 2026-04-01 at 09:00
      And Dev enters "pairs" on 2026-04-02 at 09:00
      When Dev writes "<body>" on 2026-04-03 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                                      | body                              | refused | key               | ref                        |
        | of no record                                             | enter-nothing                     | true    |                   |                            |
        | with a field the vocabulary does not define              | enter-an-unknown-field            | true    |                   |                            |
        | with a date that is no date                              | enter-a-date-that-is-no-date      | true    |                   |                            |
        | of a kind the pod files nowhere                          | enter-a-kind-filed-nowhere        | true    |                   |                            |
        | of a medication that does not say where it came from     | enter-a-medication-from-nowhere   | true    |                   |                            |
        | with a code in a system the vocabulary gives no IRI form | enter-a-code-of-an-unknown-system | true    |                   |                            |
        | with a nested value for a scalar property                | enter-a-nested-value              | true    |                   |                            |
        | naming as its reason a condition the pod does not hold   | enter-a-reason-not-held           |         | "reasonCondition" | "condition@r:000000000000" |
        | with a relationship in a system the shape does not take  | enter-a-relationship-in-snomed    | true    |                   |                            |

  Rule: D4. judge files a person's judgment of a verdict whose members are records, and answers it
    The body is { id, verdict, members, saidBy }. verdict is a verdict's local name, its first letter in lower case,
    one of those whose members are records: same, different, erroneous, agreed, declined, taking, stoppedTaking,
    notSureIfTaking, stillPresent, noLongerPresent and notSureIfPresent, and separate, which takes a from and its to records in place of members (below). about and notAbout, whose member is a patient profile, are D4a's, before, whose members are revisions, is D4b's, and givenForLink and isAboutLink, whose members are a record or a note and the records it is for or about, are D4c's. acknowledged takes a warning too, a word
    of cascade:EntryDisagreements (currency.feature, C6h), do-not-take or says-no, and the two or more records the review's item of that word names; an acknowledged of a
    finding, or with no warning, is refused: a finding is acknowledged another way. Any other,
    or a verdict over an import, is refused: those are written another way. members are records, each named by its @r reference or full name: a Same or a Different
    takes at least two, the others at least one, and a Taking, a StoppedTaking or a NotSureIfTaking takes medications
    only, and a StillPresent, a NoLongerPresent or a NotSureIfPresent allergies only. A version, as an @v names one, an entry, or any other thing as a member is refused (N16).

    A separate takes { id, verdict, from, to, saidBy } and no members: from is one record and to is one or more, none of them the from. The pod
    holds it as D4c holds a link: its from is its cascade:fromMember and one of its members, and each to a member and nothing more. It keeps the from
    apart from each of the to records and none of the to records apart from one another, which a Different over all of them does not. A Different
    keeps its meaning, so a reader that does not know separate ignores it, where it would misread a Different that named the to records as kept apart
    from one another. A separate whose body names members, or no to, or whose from is one of its to, is refused, and so is a Different that names a from or a to.

    The pod then holds the judgment, a cascade:Judgment named id, of that verdict over those members, attributed to
    who said it and generated at the call's time, or when the body says it was said (D1a), by an act naming their role and the recorder, with the documents its
    members were shown from (N16), in the judgments folder (N10). It answers { "judgment": "judgment:<id>" }.

    A body has no replaces key. An answer of a family (taking, stoppedTaking and notSureIfTaking are one, stillPresent,
    noLongerPresent and notSureIfPresent another, agreed and declined a third) over the same members as the standing answer of that family by the same author replaces it: the
    judgment the runtime files then holds dct:replaces to it, and both are kept. The standing answer is the one no
    later answer of that author, family and members replaces; where an answer taken back leaves two, it is the latest. One put
    in with the day it was said (D1a) replaces each that
    stands and was said on a known day no later than it. One of an unknown day replaces none. One said now replaces the
    standing answer and every other that stands and was put in: of an unknown day, no one knows which was said first, so both stand, and where they differ the review asks (L3).
    Put in after the answer that followed it, an answer stands beside that one and is not the newest (L3), so the entry's own
    answer is the one said last in any order. An app that puts in the oldest first leaves the earlier ones replaced, as they were.

    Example: a Same of two medicines Ben takes joins them in one entry
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "judge-same-inhalers" on 2026-02-02 at 09:00
      Then it answers:
        | judgment                           |
        | the judgment "judge-same-inhalers" |
      And the medication entries include these:
        | members                                               |
        | medication "Ventolin", medication "Albuterol inhaler" |

    Example: a second answer about a medicine replaces the first, and both are kept
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      And Ben writes "judge-taking-ventolin" on 2026-02-02 at 09:00
      When Ben writes "judge-stopped-taking-ventolin" on 2026-03-02 at 09:00
      And the query is:
        """
        SELECT ?verdict ?replaced ?replacedStillThere WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-stopped-taking-ventolin> prov:generated ?file }
          GRAPH ?file { ?judgment cascade:verdict ?verdict ; dct:replaces ?replaced }
          BIND (EXISTS { ?replaced a cascade:Judgment } AS ?replacedStillThere)
        }
        """
      Then it answers:
        | verdict                | replaced                              | replacedStillThere |
        | cascade:StoppedTaking  | the judgment "judge-taking-ventolin"  | true               |

    Example: a separate of Ventolin from Albuterol has the medicine as its from member and the other as a member that is not
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "judge-separate-ventolin-from-albuterol" on 2026-02-02 at 09:00
      And the query is:
        """
        SELECT ?verdict ?from ?to WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-separate-ventolin-from-albuterol> prov:generated ?file }
          GRAPH ?file {
            ?judgment cascade:verdict ?verdict ; cascade:fromMember ?from ; prov:hadMember ?from , ?to .
            FILTER (?to != ?from)
          }
        }
        """
      Then it answers:
        | verdict          | from                  | to                             |
        | cascade:Separate | medication "Ventolin" | medication "Albuterol inhaler" |

    Scenario Outline: a judgment <why> is refused, and writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "inhalers" on 2026-02-01 at 08:40
      When Ben writes "<body>" on 2026-02-02 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                   | body                                                 | refused | key       | ref                         |
        | of one medicine the same              | judge-same-over-one-medicine                         | true    |           |                             |
        | over a version                        | judge-a-version                                      | true    |           |                             |
        | over an entry                         | judge-an-entry                                       | true    |           |                             |
        | of About that names no subject        | judge-about-the-peanut-allergy                       | true    |           |                             |
        | of an acknowledged with no warning    | judge-acknowledged-the-peanut-allergy                | true    |           |                             |
        | of a separate that names no to        | judge-separate-with-no-to                            | true    |           |                             |
        | of a separate that names members too  | judge-separate-with-members                          | true    |           |                             |
        | of a separate from one of its to      | judge-separate-from-one-of-its-to                    | true    |           |                             |
        | of a different with a from and a to   | judge-different-with-a-from-and-to                   | true    |           |                             |
        | that Ben is taking an allergy         | judge-taking-the-peanut-allergy                      | true    |           |                             |
        | said by no one                        | judge-said-by-no-one                                 | true    |           |                             |
        | said by an allergy                    | judge-said-by-an-allergy                             | true    |           |                             |
        | over a medicine the pod does not hold | judge-a-medicine-not-held                            |         | "members" | "medication@r:000000000000" |
        | drafted by a model with no label      | judge-drafted-by-a-model-with-no-label               | true    |           |                             |
        | drafted by a model named by no IRI    | judge-drafted-by-a-model-with-an-iri-that-is-no-iri  | true    |           |                             |
        | drafted by a model with a key more    | judge-drafted-by-a-model-with-a-key-it-does-not-take | true    |           |                             |

  Rule: D4a. judge files a person's About or NotAbout of a patient profile for the pod's subject, and answers it
    The body is { id, verdict, subject, members, saidBy }, verdict about or notAbout. subject is the pod's subject, named
    by its person: reference or full name: a related person, or any other thing, is refused. members is one patient
    profile, named by its patient-profile: reference or full name: a record, or a second member, is refused.

    The pod then holds the judgment as D4 says, of that verdict, its cascade:subject the subject and its one member the
    profile. An About also holds cascade:basis cascade:OwnerStatement, the person's own statement; a NotAbout holds
    no basis. What each does to the records naming the profile is M2 and M2a's:
    an About makes them the subject's, and a NotAbout leaves them out. It answers { "judgment": "judgment:<id>" }.

    The review (api/review.schema.json) lists a profile no About or NotAbout answers as an item of kind
    profile-unanswered, and carries on it the two bodies that answer it, answers.isMe and answers.notMe: the body of
    this rule's About and of its NotAbout, over the pod's subject and that profile, by their references, with no id. A
    screen adds a fresh id to one and sends it, so the review page and a bring-in's claim are the same write. A related
    person a record names as its patient is no patient profile to answer for: a body of this rule over a person:
    reference is refused, so the review lists no item for them.

    Example: the review item of the profile her Latex gloves allergy names carries her About and her NotAbout, each of which she sends with an id
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "second-entry" on 2026-03-04 at 08:00
      Then the review's one profile-unanswered item answers with the bodies of "judge-about-the-latex-gloves-profile" and "judge-not-about-the-latex-gloves-profile", each but for its id

    Example: Cleo's About over the profile her Latex gloves allergy names is her own statement, and makes the allergy hers
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "second-entry" on 2026-03-04 at 08:00
      When Cleo writes "judge-about-the-latex-gloves-profile" on 2026-03-04 at 09:00
      And the query is:
        """
        SELECT ?verdict ?subject ?basis ?member ?asserter WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-about-the-latex-gloves-profile> prov:generated ?file }
          GRAPH ?file {
            ?judgment cascade:verdict ?verdict ; cascade:subject ?subject ; cascade:basis ?basis ;
              prov:hadMember ?member ; prov:wasAttributedTo ?asserter .
          }
        }
        """
      Then it answers:
        | verdict       | subject | basis                  | member                                          | asserter |
        | cascade:About | Cleo    | cascade:OwnerStatement | <urn:uuid:428ff610-55f5-8b55-8661-4540e8cb2517> | Cleo     |
      And the allergy entries include these:
        | members                            |
        | allergy RxNorm 8591 "Latex gloves" |

    Example: Cleo's NotAbout over that profile leaves the allergy out, because of the NotAbout
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "second-entry" on 2026-03-04 at 08:00
      When Cleo writes "judge-not-about-the-latex-gloves-profile" on 2026-03-04 at 09:00
      Then it answers:
        | judgment                                                |
        | the judgment "judge-not-about-the-latex-gloves-profile" |
      And these records are in no entry, for these reasons:
        | record                             | reason                                      | because                                         |
        | allergy RxNorm 8591 "Latex gloves" | its patient profile has a counting NotAbout | <urn:uuid:428ff610-55f5-8b55-8661-4540e8cb2517> |

    Example: her brother, a related person his allergy names as its patient, is no unanswered profile in the review
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "family" on 2026-03-04 at 08:30
      And Cleo enters "theos-allergy" on 2026-03-04 at 08:40
      Then these records have:
        | record                                | field   | value |
        | allergy RxNorm 7980 "Penicillin"      | patient | Theo  |
      And the review's profile-unanswered items leave out "Theo"

    Scenario Outline: an About <why> is refused, and writes nothing
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "second-entry" on 2026-03-04 at 08:00
      And Cleo enters "family" on 2026-03-04 at 08:30
      When Cleo writes "<body>" on 2026-03-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                     | body                                          | refused | key       | ref                   |
        | for her brother, a related person       | judge-about-the-latex-gloves-profile-for-theo | true    |           |                       |
        | over her Latex gloves allergy, a record | judge-about-the-latex-gloves-allergy          | true    |           |                       |
        | of two members                          | judge-about-two-members                       | true    |           |                       |
        | for a person the pod does not hold      | judge-about-someone-not-held                  |         | "subject" | "person:000000000000" |

    Example: an About for a person and over a profile the pod does not hold says which key each was in, and writes nothing
      Given a new pod for Cleo on 2026-03-01 at 09:00
      And Cleo enters "second-entry" on 2026-03-04 at 08:00
      When Cleo writes "judge-about-nothing-held" on 2026-03-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | key       | ref                            |
        | false   | "subject" | "person:000000000000"          |
        | false   | "members" | "patient-profile:000000000000" |

  Rule: D4b. judge files a person's Before of two revisions, the one it names first the earlier state, and answers it
    The body is { id, verdict, earlier, later, saidBy }, verdict before. earlier and later are each one revision, named by
    its revision: reference or full name: a record, a profile or any other thing is refused, and so is one revision
    named as both. Both are the judgment's members, and earlier is also its cascade:earlierMember; later is not. It
    answers { "judgment": "judgment:<id>" }.

    The pod files a Before of revisions of two records no Same joins as it files one of a record's: neither the
    shapes nor the derivations refuse it, so this rule does not. What a Before does to the records is C3 and C6's.

    Background:
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00

    Example: Ada's Before of the peanut allergy's two states makes the older current, though the clocks pick the newer
      When Ada writes "judge-before-new-content-and-first-export" on 2026-01-10 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |

    Example: a Before holds both revisions as members and only the earlier as its earlier member
      When Ada writes "judge-before-new-content-and-first-export" on 2026-01-10 at 09:00
      And the query is:
        """
        SELECT ?earlier ?later WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-before-new-content-and-first-export> prov:generated ?file }
          GRAPH ?file {
            ?judgment cascade:verdict cascade:Before ; cascade:earlierMember ?earlier ; prov:hadMember ?earlier , ?later .
            FILTER (?later != ?earlier)
          }
        }
        """
      Then it answers:
        | earlier                            | later                              |
        | revision 2 of allergy "Peanut"     | revision 1 of allergy "Peanut"     |

    Example: a Before of two records a Same joins puts the earlier one's current state before the other's, and the other leads their entry
      Given Ada writes "judge-about-the-allergies-profile" on 2026-01-07 at 09:00
      And Ada writes "judge-same-peanut-and-shellfish" on 2026-01-08 at 09:00
      When Ada writes "judge-before-peanut-and-shellfish" on 2026-01-10 at 09:00
      Then the entry of allergy "Peanut" shows:
        | field       | value              |
        | lead member | allergy "Shellfish" |

    Example: a Before of revisions of two records no Same joins is filed
      When Ada writes "judge-before-peanut-and-shellfish" on 2026-01-10 at 09:00
      Then it answers:
        | judgment                                       |
        | the judgment "judge-before-peanut-and-shellfish" |

    Scenario Outline: a Before <why> is refused, and writes nothing
      When Ada writes "<body>" on 2026-01-10 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                       | body                              | refused | key | ref |
        | that names no earlier     | judge-before-with-no-earlier      | true    |     |     |
        | that names no later       | judge-before-with-no-later        | true    |     |     |
        | of one revision as both   | judge-before-one-revision-as-both | true    |     |     |
        | whose earlier is a record | judge-before-a-record-as-earlier  | true    |     |     |

  Rule: D4c. judge files a person's GivenForLink or IsAboutLink from one record or note to the records it is for or about, and answers it
    The body is { id, verdict, from, to, saidBy }, verdict givenForLink or isAboutLink. from is one record, named by
    its @r reference or full name; an IsAboutLink's from may also be a note, named by its annotation: reference or full
    name. to is one or more records, named the same way, none of them the from. A version, an entry, a patient profile,
    a revision or any other thing is refused, in either verdict. A note among the to is refused in either, and a note as the from is refused for a GivenForLink only: an IsAboutLink takes it.

    The pod then holds the judgment as D4 says, of that verdict: its from is its cascade:fromMember and one of its
    members, and each of its to is a member and nothing more. It stands beside the records it names and changes none of
    them. It answers { "judgment": "judgment:<id>" }. A note's about (D5) and an IsAboutLink from that note mean the same
    to a reader: the note is about those records.

    Background:
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "inhalers" on 2026-02-01 at 08:40
      And Ben writes "annotate-asthma-comment" on 2026-02-03 at 09:00

    Example: a GivenForLink is filed
      When Ben writes "judge-given-for-ventolin-for-asthma" on 2026-02-04 at 09:00
      Then it answers:
        | judgment                                           |
        | the judgment "judge-given-for-ventolin-for-asthma" |

    Example: a GivenForLink from Ventolin to Asthma has the medicine as its from member and the condition as a member that is not
      When Ben writes "judge-given-for-ventolin-for-asthma" on 2026-02-04 at 09:00
      And the query is:
        """
        SELECT ?verdict ?from ?to WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-given-for-ventolin-for-asthma> prov:generated ?file }
          GRAPH ?file {
            ?judgment cascade:verdict ?verdict ; cascade:fromMember ?from ; prov:hadMember ?from , ?to .
            FILTER (?to != ?from)
          }
        }
        """
      Then it answers:
        | verdict              | from                  | to                 |
        | cascade:GivenForLink | medication "Ventolin" | condition "Asthma" |

    Example: an IsAboutLink from Ben's comment is from the note, and each of its to, a medicine and a condition, is a member that is not
      When Ben writes "judge-is-about-the-asthma-comment-for-ventolin-and-asthma" on 2026-02-04 at 09:00
      And the query is:
        """
        SELECT ?verdict ?from ?to WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-is-about-the-asthma-comment-for-ventolin-and-asthma> prov:generated ?file }
          GRAPH ?file {
            ?judgment cascade:verdict ?verdict ; cascade:fromMember ?from ; prov:hadMember ?from , ?to .
            FILTER (?to != ?from)
          }
        }
        """
      Then it answers:
        | verdict             | from                               | to                    |
        | cascade:IsAboutLink | the note "annotate-asthma-comment" | medication "Ventolin" |
        | cascade:IsAboutLink | the note "annotate-asthma-comment" | condition "Asthma"    |

    Scenario Outline: a link <why> is refused, and writes nothing
      When Ben writes "<body>" on 2026-02-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                | body                               | refused | key | ref |
        | that names no from                 | judge-given-for-with-no-from       | true    |     |     |
        | that names no to                   | judge-given-for-with-no-to         | true    |     |     |
        | to nothing                         | judge-given-for-to-nothing         | true    |     |     |
        | from one of the records it is to   | judge-given-for-from-one-of-its-to | true    |     |     |
        | that is a GivenForLink from a note | judge-given-for-from-a-note        | true    |     |     |
        | that is an IsAboutLink to a note   | judge-is-about-to-a-note           | true    |     |     |

  Rule: D5. annotate files a person's note or question about records, and answers it
    The body is { id, text, about, purpose, saidBy }. text is the note, at least one character. about is at least one
    thing the pod keeps, a record, a document or a note, each named by its reference or full name (cascade:KeptThingShape).
    A version, as an @v names one, is accepted and the note is about its record, as N16 stores a cited version; an
    entry, which can go stale, a judgment or any other thing is refused. purpose is "question", written oa:questioning, or "comment", written oa:commenting; any other is refused.

    The pod then holds the note, an oa:Annotation named id, oa:motivatedBy its purpose, with oa:hasTarget each thing
    it is about and one oa:TextualBody whose rdf:value is the text, attributed to who said it and generated at the
    call's time by an act naming their role and the recorder, in the folder pod-layout.ttl gives it (N10). It answers
    { "annotation": "annotation:<id>" }.

    Scenario Outline: a <purpose> is a Web Annotation motivated by <motivation>, about what it names, in the annotations folder
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben writes "<body>" on 2026-02-03 at 09:00
      Then it answers:
        | annotation        |
        | the note "<body>" |
      When the query is:
        """
        SELECT ?motivation ?target ?text ?asserter ?recorder ?folder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:<body>> prov:generated ?file }
          GRAPH ?file {
            ?note a oa:Annotation ; oa:motivatedBy ?motivation ; oa:hasTarget ?target ; oa:hasBody [ rdf:value ?text ] ;
              prov:wasGeneratedBy ?act .
            ?act prov:qualifiedAssociation [ prov:hadRole cascade:PatientRole ; prov:agent ?asserter ] ,
                                           [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
          }
          BIND (STRBEFORE(STRAFTER(STR(?file), "https://pod.example/"), "/") AS ?folder)
        }
        """
      Then it answers:
        | motivation   | target   | text   | asserter | recorder | folder        |
        | <motivation> | <target> | <text> | Ben      | Ben      | "annotations" |

      Examples:
        | purpose  | body                     | motivation     | target             | text                                 |
        | question | annotate-peanut-question | oa:questioning | allergy "Peanut"   | "Should I carry an epinephrine pen?" |
        | comment  | annotate-asthma-comment  | oa:commenting  | condition "Asthma" | "It comes back every spring."        |

    Example: a question about a document is about the document, in the annotations folder
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      When Ada writes "annotate-about-a-document" on 2026-01-03 at 09:00
      And the query is:
        """
        SELECT ?motivation ?target ?folder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:annotate-about-a-document> prov:generated ?file }
          GRAPH ?file { ?note a oa:Annotation ; oa:motivatedBy ?motivation ; oa:hasTarget ?target }
          BIND (STRBEFORE(STRAFTER(STR(?file), "https://pod.example/"), "/") AS ?folder)
        }
        """
      Then it answers:
        | motivation     | target                           | folder        |
        | oa:questioning | the document of allergy "Peanut" | "annotations" |

    Scenario Outline: a note <why> is refused, and writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      When Ben writes "<body>" on 2026-02-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                          | body                              | refused | key     | ref                      |
        | under the id of another body                 | annotate-peanut-question-reworded | true    |         |                          |
        | with an id in upper case                     | annotate-with-an-uppercase-id     | true    |         |                          |
        | about nothing                                | annotate-about-nothing            | true    |         |                          |
        | with no text                                 | annotate-with-no-text             | true    |         |                          |
        | for a purpose that is no question or comment | annotate-for-a-reminder           | true    |         |                          |
        | about an entry                               | annotate-about-an-entry           | true    |         |                          |
        | about a record the pod does not hold         | annotate-about-a-record-not-held  |         | "about" | "allergy@r:000000000000" |

  Rule: D6. retract takes back a judgment, a note or a record, leaving it where it is, and answers what it took back
    The body is { id, what, saidBy }. what is a person's judgment, a note or a record, named by its reference or full
    name. A record's retraction withdraws it, and it stays shown in its entry; a judgment of it as erroneous (D4) takes
    it out of what the pod shows. A version, an entry, a matcher's judgment (N16), or any other thing is refused.

    The pod then holds the retraction, a prov:Activity named id that prov:invalidated what, prov:wasAssociatedWith who
    said it, started at the call's time, naming their role and the recorder on its associations, in the folder
    pod-layout.ttl gives what states prov:invalidated (N10). What it took back stays in every file. It answers
    { "retracted": "<what>" }, the reference of what it took back.

    Scenario Outline: a retraction of <thing> is filed apart from it, and leaves it where it is
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben enters "family" on 2026-02-01 at 08:40
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      And Ben writes "judge-sally-agrees-with-the-peanut-allergy" on 2026-02-03 at 18:00
      When Ben writes "<body>" on 2026-02-04 at 09:00
      Then it answers:
        | retracted   |
        | <retracted> |
      When the query is:
        """
        SELECT ?retracted ?retractedBy ?folder ?stillThere WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:<body>> prov:generated ?file }
          GRAPH ?file { ?retraction prov:invalidated ?retracted ; prov:wasAssociatedWith ?retractedBy }
          BIND (REPLACE(STRAFTER(STR(?file), "https://pod.example/"), "^([^/]+/[^/]+)/.*$", "$1") AS ?folder)
          BIND (EXISTS { ?retracted a ?type } AS ?stillThere)
        }
        """
      Then it answers:
        | retracted   | retractedBy | folder                  | stillThere |
        | <retracted> | Ben         | "judgments/retractions" | true       |

      Examples:
        | thing      | body                        | retracted                                                 |
        | a question | retract-the-peanut-question | the note "annotate-peanut-question"                       |
        | a record   | retract-the-peanut-allergy  | allergy "Peanut"                                          |
        | a judgment | retract-sallys-agreement    | the judgment "judge-sally-agrees-with-the-peanut-allergy" |

    Scenario Outline: a retraction <why> is refused, and writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      When Ben writes "<body>" on 2026-02-04 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused   | key   | ref   |
        | false   | <refused> | <key> | <ref> |

      Examples:
        | why                                 | body                        | refused | key    | ref                       |
        | of nothing named                    | retract-nothing-named       | true    |        |                           |
        | of a version                        | retract-a-version           | true    |        |                           |
        | of an entry                         | retract-an-entry            | true    |        |                           |
        | of a question the pod does not hold | retract-a-question-not-held |         | "what" | "annotation:000000000000" |

    Example: a retraction of the matcher's judgment is refused, and writes nothing
      Given a new pod for Gus on 2026-09-01 at 09:00
      And the pod is opened with the tables "app-drugs" on 2026-09-01 at 09:01
      And Gus enters "earlier-sames" on 2026-09-02 at 09:00
      And the matcher runs on the records of that entry on 2026-09-02 at 09:05
      When Gus writes "retract-a-matcher-judgment" on 2026-09-02 at 12:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused |
        | false   | true    |

  Rule: D7. A write a model drafted names the model on the act that filed it, as Y3 does for a write a model proposed
    Every call takes draftedByModel, the model that drafted what the person said yes to: { iri, label, version }. iri is
    the model's full name, which the app chooses and the runtime never mints, and which is written in full, never as a
    short reference (R1); label is what it is called, at least one character that is not a space; version, which may
    be left out, is how the app states its version. No other key is taken: a draftedByModel with no iri or label, an iri that is no IRI or is a short reference, a label of no character but spaces, an empty
    version, or another key is a value of no shape its call takes, which D1 refuses. The pod then
    names the model in the file of the act the call writes, as Y3 states it for a write a model proposed: a
    prov:SoftwareAgent named iri, with its rdfs:label and, when given, its pav:version, the agent of one
    prov:qualifiedAssociation in cascade:ModelProposerRole of that act. The act is an entry's session, the act that
    generated a judgment or a note, or a retraction itself. Who said it and who wrote it down are as D1 says: the
    person's associations and the attribution are the same with the key as without it, and a body without it names no
    model. The audit record (U1) holds the digest of the body and names no model.

    An iri names a model and nothing else: one the pod holds as anything but a prov:SoftwareAgent, a record or a person,
    is refused, and so is the iri of a model the pod holds under another label or version, since the pod keeps one label
    and one version for an iri: a model that changes either is named by another iri. An iri that is the call's own id,
    or on enter a name the call's records get, names what the call writes and no model, and is refused. Nothing is
    written.

    Example: an entry a model drafted names the model on its session, and the person still said it
      Given a new pod for Dev on 2026-04-01 at 09:00
      When Dev writes "enter-a-condition-drafted-by-a-model" on 2026-04-03 at 09:00
      And the query is:
        """
        SELECT ?model ?label ?version ?asserter ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:enter-a-condition-drafted-by-a-model> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] ,
                                        [ prov:hadRole cascade:AuthorRole , cascade:PatientRole ; prov:agent ?asserter ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            ?model a prov:SoftwareAgent ; rdfs:label ?label ; pav:version ?version .
          }
        }
        """
      Then it answers:
        | model                                  | label     | version   | asserter | recorder |
        | <https://app.example/models/drafter>   | "Drafter" | "2026-11" | Dev      | Dev      |

    Example: a judgment a model drafted is the person's and names the model on the act that generated it
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      When Ben writes "judge-same-inhalers-drafted-by-a-model" on 2026-02-02 at 09:00
      And the query is:
        """
        SELECT ?model ?label ?version ?asserter ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:judge-same-inhalers-drafted-by-a-model> prov:generated ?file }
          GRAPH ?file {
            ?judgment a cascade:Judgment ; prov:wasAttributedTo ?asserter ; prov:wasGeneratedBy ?act .
            ?act prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] ,
                                           [ prov:hadRole cascade:PatientRole ; prov:agent ?asserter ] ,
                                           [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            ?model a prov:SoftwareAgent ; rdfs:label ?label ; pav:version ?version .
          }
        }
        """
      Then it answers:
        | model                                  | label     | version   | asserter | recorder |
        | <https://app.example/models/drafter>   | "Drafter" | "2026-11" | Ben      | Ben      |

    Example: a note a model drafted is the person's and names the model on the act that generated it
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      When Ben writes "annotate-asthma-comment-drafted-by-a-model" on 2026-02-03 at 09:00
      And the query is:
        """
        SELECT ?model ?label ?version ?asserter ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:annotate-asthma-comment-drafted-by-a-model> prov:generated ?file }
          GRAPH ?file {
            ?note a oa:Annotation ; prov:wasAttributedTo ?asserter ; prov:wasGeneratedBy ?act .
            ?act prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] ,
                                           [ prov:hadRole cascade:PatientRole ; prov:agent ?asserter ] ,
                                           [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            ?model a prov:SoftwareAgent ; rdfs:label ?label ; pav:version ?version .
          }
        }
        """
      Then it answers:
        | model                                  | label     | version   | asserter | recorder |
        | <https://app.example/models/drafter>   | "Drafter" | "2026-11" | Ben      | Ben      |

    Example: a retraction a model drafted is associated with the person and names the model on itself
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "entry" on 2026-02-01 at 08:30
      And Ben writes "annotate-peanut-question" on 2026-02-03 at 09:00
      When Ben writes "retract-the-peanut-question-drafted-by-a-model" on 2026-02-04 at 09:00
      And the query is:
        """
        SELECT ?model ?label ?version ?asserter ?recorder WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:retract-the-peanut-question-drafted-by-a-model> prov:generated ?file }
          GRAPH ?file {
            ?retraction prov:invalidated [] ; prov:wasAssociatedWith ?asserter ;
              prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] ,
                                        [ prov:hadRole cascade:PatientRole ; prov:agent ?asserter ] ,
                                        [ prov:hadRole cascade:EntererRole ; prov:agent ?recorder ] .
            ?model a prov:SoftwareAgent ; rdfs:label ?label ; pav:version ?version .
          }
        }
        """
      Then it answers:
        | model                                  | label     | version   | asserter | recorder |
        | <https://app.example/models/drafter>   | "Drafter" | "2026-11" | Ben      | Ben      |

    Scenario Outline: a write <why> is refused, and writes nothing
      Given a new pod for Ben on 2026-02-01 at 08:00
      And Ben enters "inhalers" on 2026-02-01 at 08:30
      And Ben writes "judge-same-inhalers-drafted-by-a-model" on 2026-02-02 at 09:00
      When Ben writes "<body>" on 2026-02-03 at 09:00
      Then that step is refused
      And that step wrote no file
      And it answers:
        | written | refused |
        | false   | true    |

      Examples:
        | why                                                    | body                                                       |
        | drafted by a model named like a record                 | judge-drafted-by-a-model-named-like-a-record               |
        | drafted by a model the pod holds under another version | judge-drafted-by-a-model-with-another-version              |
        | drafted by a model named like the call itself          | judge-drafted-by-a-model-named-like-the-call-itself        |
        | drafted by a model named by a short reference          | judge-drafted-by-a-model-named-by-a-short-reference        |
        | drafted by a model with a label of spaces              | judge-drafted-by-a-model-with-a-label-of-spaces            |
        | of an entry drafted by a model named like its record   | enter-a-condition-drafted-by-a-model-named-like-the-record |

