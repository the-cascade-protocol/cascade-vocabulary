Feature: Consent tiers
  What a model may do with a person's pods, and what the person must say first: a runtime or an app offers a model
  tools, and each tool takes one kind of act, at that kind's consent tier. The tools themselves, their names and their
  inputs, are each runtime's own.

  Each pod starts empty, at https://pod.example/, with Ada as its subject (scripted-input/people.ttl).

  Rule: Y1. Each tool a runtime offers a model takes one kind of act and runs at that kind's tier, free or ask
    The kinds are cascade:ModelToolActKinds in ontologies/cascade.ttl, each with its cascade:consentTier. A tool
    declares the one kind it takes and its tier, by the tier's skos:notation, and the tier is its kind's. No tool takes
    a kind whose tier is cascade:ConsentTierNever, so no door offers one, whatever the person says. A runtime that
    offers no tool offers nothing to consent to, and passes.

    Example: no tool the runtime offers a model runs at a tier other than its kind's, or takes a kind whose tier is never
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the tools offered a model are listed
      When the query is:
        """
        PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        SELECT DISTINCT ?tool WHERE {
          GRAPH <urn:cascade:tools> { ?tool rdfs:label ?name }
          FILTER (NOT EXISTS {
            GRAPH <urn:cascade:tools> { ?tool cascade:modelToolActKind ?kind ; cascade:consentTier ?tier }
            GRAPH <urn:cascade:vocabulary> { ?kind skos:inScheme cascade:ModelToolActKinds ; cascade:consentTier ?tier }
            FILTER (?tier != cascade:ConsentTierNever)
          } || EXISTS {
            GRAPH <urn:cascade:tools> { ?tool ?declares ?one , ?other }
            FILTER (?declares IN (cascade:modelToolActKind, cascade:consentTier) && ?one != ?other)
          })
        }
        """
      Then it answers nothing

  Rule: Y2. A tool at ask does nothing until the person says yes to that call
    The door that offers the tool shows the person what this call will do, and runs it only once they say yes to it.
    A no, or a question dismissed or left unanswered, does nothing. A yes is for the one call it answers. A door that
    cannot ask the person offers no tool at cascade:ConsentTierAsk.

    Example: a no writes nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      When a model proposes "asthma" and Ada says no on 2026-01-02 at 09:00
      Then that step wrote no file

    Example: a question dismissed writes nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      When a model proposes "asthma" and Ada dismisses the question on 2026-01-02 at 09:00
      Then that step wrote no file

    Example: a question left unanswered writes nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      When a model proposes "asthma" and Ada leaves the question unanswered on 2026-01-02 at 09:00
      Then that step wrote no file

    Example: a yes is for the one call it answers, so the same proposal is asked again
      Given a new pod for Ada on 2026-01-01 at 09:00
      And a model proposes "asthma" and Ada says yes on 2026-01-02 at 09:00
      When a model proposes "asthma" and Ada says no on 2026-01-02 at 09:05 (asthma-again)
      Then that step wrote no file

    Example: a door that cannot ask offers no tool at ask
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the tools offered a model through a door that cannot ask are listed
      When the query is:
        """
        SELECT ?tool WHERE {
          GRAPH <urn:cascade:tools> { ?tool cascade:consentTier cascade:ConsentTierAsk }
        }
        """
      Then it answers nothing

  Rule: Y3. A write a model proposed names the model as its proposer, and the person who said yes
    The act that wrote it, an entry's session, the act that generated a judgment or a retraction, has one
    prov:qualifiedAssociation in cascade:ModelProposerRole, whose prov:agent is the model, a cascade:AIModel and a
    prov:SoftwareAgent named by an IRI and typed as both in the act's file, never the runtime; and one whose prov:agent is the person who said yes,
    whoever runs the pod, in cascade:PatientRole for the subject and cascade:RelatedPersonRole for anyone else. On an
    entry's session that association is also in cascade:AuthorRole, since the claims are the person's, and the session
    names its recorder as A12 says. A judgment is prov:wasAttributedTo that person, and a retraction
    prov:wasAssociatedWith them, as the person's own are, and the agent of a retraction's association in that role is
    that same person. The door writes the person's prov:Person type in the act's own file, and no
    prov:wasAssociatedWith from the act to the model. Its time is the yes. A write the person makes themselves names no
    model, so a reader tells the two apart by the role alone.

    Example: an entry a model proposed names, on its session, the model and the person who said yes
      Given a new pod for Ada on 2026-01-01 at 09:00
      When a model proposes "asthma" and Ada says yes on 2026-01-02 at 09:00
      When the query is:
        """
        SELECT ?record ?started ?person ?proposedByAModel WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:asthma> prov:generated ?sessionFile , ?revisionFile }
          GRAPH ?sessionFile {
            ?session a cascade:HandEntrySession ; prov:startedAtTime ?started ;
              prov:qualifiedAssociation [ prov:hadRole cascade:PatientRole ; prov:agent ?person ] .
              ?person a prov:Person .
            OPTIONAL {
              ?session prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] .
              ?model a prov:SoftwareAgent
              FILTER NOT EXISTS { ?session prov:wasAssociatedWith ?model }
            }
          }
          GRAPH ?revisionFile { ?revision a cascade:Revision ; cascade:revisionOf ?record ; prov:wasGeneratedBy ?session }
          BIND (BOUND(?model) AS ?proposedByAModel)
        }
        """
      Then it answers:
        | record             | started                              | person | proposedByAModel |
        | condition "Asthma" | "2026-01-02T09:00:00Z"^^xsd:dateTime | Ada    | true             |

    Example: a judgment a model proposed is the person's and names the model, and one the person made names none
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And Ada files the judgment "latex-mango-different" on 2026-01-03 at 09:00
      When a model proposes "peanut-shellfish-different" and Ada says yes on 2026-01-04 at 09:00
      When the query is:
        """
        SELECT ?member ?author ?at ?proposedByAModel WHERE {
          GRAPH <urn:cascade:steps> { ?step prov:generated ?file }
          FILTER (?step IN (<urn:cascade:step:latex-mango-different>, <urn:cascade:step:peanut-shellfish-different>))
          GRAPH ?file {
            ?judgment a cascade:Judgment ; cascade:verdict cascade:Different ; prov:hadMember ?member ;
              prov:wasAttributedTo ?author ; prov:generatedAtTime ?at ; prov:wasGeneratedBy ?act .
            ?act prov:qualifiedAssociation [ prov:hadRole cascade:PatientRole ; prov:agent ?author ] .
            ?author a prov:Person .
            OPTIONAL {
              ?act prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] .
              ?model a prov:SoftwareAgent
            }
          }
          BIND (BOUND(?model) AS ?proposedByAModel)
        }
        """
      Then it answers:
        | member              | author | at                                   | proposedByAModel |
        | allergy "Latex"     | Ada    | "2026-01-03T09:00:00Z"^^xsd:dateTime | false            |
        | allergy "Mango"     | Ada    | "2026-01-03T09:00:00Z"^^xsd:dateTime | false            |
        | allergy "Peanut"    | Ada    | "2026-01-04T09:00:00Z"^^xsd:dateTime | true             |
        | allergy "Shellfish" | Ada    | "2026-01-04T09:00:00Z"^^xsd:dateTime | true             |

    Example: a retraction a model proposed names, on itself, the model and the person who said yes
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And Ada files the judgment "latex-mango-different" on 2026-01-03 at 09:00
      When a model proposes "retract-latex-mango-different" and Ada says yes on 2026-01-04 at 09:00
      When the query is:
        """
        SELECT ?retracted ?person ?at ?proposedByAModel WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:retract-latex-mango-different> prov:generated ?file }
          GRAPH ?file {
            ?retraction prov:invalidated ?retracted ; prov:wasAssociatedWith ?person ; prov:startedAtTime ?at ;
              prov:qualifiedAssociation [ prov:hadRole cascade:PatientRole ; prov:agent ?person ] .
              ?person a prov:Person .
            OPTIONAL {
              ?retraction prov:qualifiedAssociation [ prov:hadRole cascade:ModelProposerRole ; prov:agent ?model ] .
              ?model a prov:SoftwareAgent
            }
          }
          BIND (BOUND(?model) AS ?proposedByAModel)
        }
        """
      Then it answers:
        | retracted                                       | person | at                                   | proposedByAModel |
        | <urn:uuid:5e068021-5ff8-4580-8246-4f28453ace64> | Ada    | "2026-01-04T09:00:00Z"^^xsd:dateTime | true             |

  Rule: Y4. What an AI model took part in says whether it is AI-generated or AI-assisted, by the part the model played
    A model that says or claims something in its own name is its author: a cascade:AIModel in cascade:AuthorRole on the
    act that wrote it, or the one a message is attributed to. What it wrote is AI-generated (cascade:AIGenerated). A
    person who asserts what a model helped them record is its author, and the model is named in the part it played on
    the same act: cascade:InformantRole when it reported what helped the person put it into words and fields, as in a
    guided conversation, and the person confirmed the result; cascade:ModelProposerRole when it proposed the write
    through a tool and the person said yes (Y3); cascade:EntererRole when it wrote down what the person said (A12). What
    was written is AI-assisted (cascade:AIAssisted). A model in cascade:AuthorRole makes it AI-generated whatever other
    part it also played. The app, or the runtime on its behalf, names the model's part as it was, and the pod
    never works it out later. An app is a
    plain prov:SoftwareAgent and takes none of these parts as a model: a question it asks on its own is no model's.
    queries/reads/ai-involvement.rq names each statement's involvement from these parts; an export labels each with HL7
    AI Transparency on FHIR's AIAST.

    Example: a concern a model helped Ben put into words names Ben as its author and the model as its informant
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "concern-shaped-in-a-conversation" on 2026-02-04 at 18:01
      When the query is:
        """
        SELECT ?author ?model ?role WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:concern-shaped-in-a-conversation> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole ; prov:agent ?author ] ,
                                        [ prov:hadRole ?role ; prov:agent ?model ] .
            ?author a prov:Person .
            ?model a cascade:AIModel .
          }
        }
        """
      Then it answers:
        | author | model                                           | role                 |
        | Ben    | <urn:uuid:b8d3f512-0c47-4e69-a1d5-7f2e9c4a6b38> | cascade:InformantRole |

    Example: a claim a model makes in its own name names the model as its author
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "model-asserts" on 2026-02-04 at 18:01
      When the query is:
        """
        SELECT ?model ?version WHERE {
          GRAPH <urn:cascade:steps> { <urn:cascade:step:model-asserts> prov:generated ?file }
          GRAPH ?file {
            ?session a cascade:HandEntrySession ;
              prov:qualifiedAssociation [ prov:hadRole cascade:AuthorRole ; prov:agent ?model ] .
            ?model a cascade:AIModel ; pav:version ?version .
          }
        }
        """
      Then it answers:
        | model                                           | version   |
        | <urn:uuid:b8d3f512-0c47-4e69-a1d5-7f2e9c4a6b38> | "2026-11" |
