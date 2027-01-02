Feature: Currency
  Which revision of a record is current, and which member of an entry leads it: derived, never stored, by the ladder
  over the person's Befores and Erroneous judgments, then the dates the sources gave, and only then the order a record was
  pulled in. The day a file was brought in never beats a date a source gave.

  Each pod starts empty, at https://pod.example/, with Ada as its subject (scripted-input/people.ttl). Ada imports
  Apple Health exports of four allergies, each stamped by its source (pav:lastUpdateOn): first-export, all stamped
  1 December 2025; new-content, the peanut allergy inactive, stamped 5 January; stale-copy, exported on 8 January, a
  copy of the peanut allergy active as its source stamped it on 4 January: an older state, imported later.

  Rule: C1. A revision carries when its source is taken to have said its state, and names what that rests on
    Its cascade:observedAsOf is the first there is of these, and its cascade:observedAsOfBasis names which, one of
    cascade:ObservedAsOfBases. First a date the source gave: its document's dct:created, else the source's own change time
    it carries as pav:lastUpdateOn. Then the date it was pulled or gathered: its document's cascade:answeredAsOf, else
    cascade:gatheredOn, else pav:retrievedOn. Then the day a file was brought in: its document's cascade:receivedOn, else
    the start of the import. A revision a hand entry session or a connect generated has that act's start: the person, or
    the server, said it then, which for an entry may be before the pod was told (D1a). One of an entry whose day no one knows has
    when it was written, on the basis of a file with no date (cascade:ObservedFromImportStarted), so it ranks below any
    other. Both are the revision's own triples (N4), beside prov:generatedAtTime, when the pod wrote it.

    A FHIR collection Bundle's timestamp is its document's cascade:gatheredOn, when whoever put it together did, never its
    dct:created, which a document, searchset or history Bundle's timestamp is. The time an app says a person received a
    file is its cascade:receivedOn, never a pav:retrievedOn.

    cascade:observedAsOf is a ranking key, one xsd:dateTime, not a time a source said. A creation time given only to the
    year, month or day is ranked as that period's first instant at -12:00, or in the zone it states: a day with no time so
    ranks after every time on an earlier day, wherever each was written. One with no time zone is ranked as UTC. A reader
    shows the basis, and the document's dct:created as written.

    Another program can write a time that is no time, as "garbage"^^xsd:dateTime. It says nothing: a source change time
    that is none is no change time, a document's that is none is passed over for the next there is, and a
    cascade:observedAsOf that is none ranks before every other.

    Example: the peanut allergy's revision was observed when its source says it changed, not when its document was retrieved
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      When the query is:
        """
        SELECT ?retrieved ?observed ?basis WHERE {
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis ;
                    prov:wasDerivedFrom ?document .
          ?document pav:retrievedOn ?retrieved .
          FILTER (?record = <urn:uuid:beaefb13-def8-8f7f-882d-eff4a1ee11d9>)
        }
        """
      Then it answers:
        | retrieved                            | observed                             | basis                             |
        | "2026-01-02T10:00:00Z"^^xsd:dateTime | "2025-12-01T00:00:00Z"^^xsd:dateTime | cascade:ObservedFromSourceChanged |

    Example: a document made in a year is ranked at the year's first instant at -12:00
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-in-a-year.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-01-01T00:00:00-12:00"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023"^^xsd:gYear |

    Example: a document made in a month is ranked at the month's first instant at -12:00
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-in-a-month.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-05-01T00:00:00-12:00"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023-05"^^xsd:gYearMonth |

    Example: a document made on a day is ranked at the day's first instant at -12:00
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-on-a-day.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-05-31T00:00:00-12:00"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023-05-31"^^xsd:date |

    Example: a document made on a day that states a zone is ranked at the day's first instant in that zone
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-on-a-day-with-a-zone.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-05-31T00:00:00-05:00"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023-05-31-05:00"^^xsd:date |

    Example: a document made at a time with no zone is ranked at that time in UTC
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-with-no-zone.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-05-31T14:30:00Z"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023-05-31T14:30:00"^^xsd:dateTime |

    Example: a document made at a time with a zone is ranked at that time, as written
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "allergy-made-with-a-zone.xml" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis ?created WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ;
                    cascade:observedAsOfBasis ?basis ; prov:wasDerivedFrom ?document .
          ?document dct:created ?created .
        }
        """
      Then it answers:
        | observed | basis | created |
        | "2023-05-31T14:30:00-05:00"^^xsd:dateTime | cascade:ObservedFromDocumentCreated | "2023-05-31T14:30:00-05:00"^^xsd:dateTime |

    Example: a pull that says as of when its source answered was observed then
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the pull "allergy-pull-answered" is imported on 2026-06-08 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:AllergyOrIntolerance .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-06-08T08:00:00Z"^^xsd:dateTime | cascade:ObservedFromAnswered |

    Example: a download stating no time it was made was observed when its source says the record last changed
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "tdap-shot-changed.json" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:Vaccination .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-05-30T12:00:00Z"^^xsd:dateTime | cascade:ObservedFromSourceChanged |

    Example: a file of records gathered on a day was observed when they were gathered
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "tdap-shot-gathered.json" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:Vaccination .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-06-05T10:00:00Z"^^xsd:dateTime | cascade:ObservedFromGathered |

    Example: a download stating no time at all was observed when its import started
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the download "tdap-shot.json" is imported on 2026-06-07 at 09:00
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:Vaccination .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-06-07T09:00:00Z"^^xsd:dateTime | cascade:ObservedFromImportStarted |

    Example: an entry was observed when its session started
      Given a new pod for Ben on 2026-02-01 at 08:00
      When Ben enters "entry" on 2026-02-01 at 08:30
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:ProblemOrDiagnosis .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-02-01T08:30:00Z"^^xsd:dateTime | cascade:ObservedFromEntrySessionStarted |

    Example: a connect's revision was observed when the connect started
      Given a new pod for Finn on 2026-06-01 at 09:00
      When the connect "hospital" is made on 2026-06-08 at 08:55
      When the query is:
        """
        SELECT ?observed ?basis WHERE {
          ?record a cascade:Server .
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; cascade:observedAsOfBasis ?basis .
        }
        """
      Then it answers:
        | observed | basis |
        | "2026-06-08T08:55:00Z"^^xsd:dateTime | cascade:ObservedFromConnectStarted |

  Rule: C2. A record's current revision is the ladder's pick
    The date the source gave decides which state is newest, never the order files were imported or documents were
    downloaded in. The ladder ranks sightings: each time a source gave a state, which is the arrival that wrote a revision
    and each later one that repeated its state and wrote none (A1, A3, A4), each with its own time and basis by C1 and the
    change time it carried. So a state counts as last seen in the newest document that gives it. Whatever revises what:

    1. remove each revision an Erroneous names, and every sighting in a document of the same version of the record,
       whatever change time it carries; what the person enters themselves counts;
    2. remove each a Before places before another still present, unless Befores form a cycle (C4), and with it every
       sighting in a document of another revision at its version, but where the state was given again since: the
       sighting, or that revision, carries a source change time later than any the pod held for the removed ones when
       the last such Before was made and than any entry of that state by the person, or, where there was neither, later
       than when they were last observed; and later than the state they were placed before: the latest change time the pod
       held for that state then, or, where it held none, when it was last observed, and what the person entered of it by
       their entry. Something said before the medicine was stopped is no restart. So one started again counts, with each document that gives the state and no
       change time, whichever wrote the revision placed; and a document that says nothing new does not undo the Before,
       also where the source's change time had moved and the state had not. The state is placed, whichever of its
       revisions the person named, since which document wrote one depends on the order of import. They judged with what the
       pod held then in front of them, so what counts as changed since is read from that. A Before that
       says it was put into the pod after it was said (D1a) was said elsewhere, also where this pod held the files by that day,
       so it is read by the days of the documents and not by the order of the imports or the revision named: below. One that
       does not say so was said when it was written, whatever the clocks say. A revision they placed as the
       later of two stays;
    2b. where a state by which the source took the record back is known from files with no date alone, so that it rests on
       the day its file was brought in, remove every other state of the record, but for one that is provably newer than
       the first such file: its document was made, or its source changed it, after that file came in; or its source gave
       it since, in a live pull, whatever change time the record carries, or in a gathering that gives no change time.
       A document that says when it was made is of that time, whenever it was pulled, and a creation date counts from the
       earliest instant it can mean. The day a file was brought in proves nothing, nor does a time a ClockDiscounted
       discounts. Where one discounts the clock of a live pull or of the withdrawal's import, their times do not order
       them: the pull is newer where its act's snapshot descends from that import's, and the day the withdrawal was
       brought in is removed; no date then beats a withdrawal all of whose imports are discounted. What the person
       entered stays;
    2c. of a vaccination, a procedure or a visit, remove every state that says it is planned, or is not to be done, where
       these steps would pick one and would without them pick a state that says it was done; and so where such a plan was
       seen as late as what was done, and only its name came second. What was done so stays done, whatever the dates. A
       plan the person entered stays, and one marked as entered in error is a withdrawal, no plan. A visit whose source
       states the status planned is none either: that is a status, and the source's later word on it stands;
    3. keep the sightings at the latest source change time, and those carrying none;
    4. of those, remove each resting on the day a file was brought in (cascade:ObservedFromReceived,
       cascade:ObservedFromImportStarted) when one resting on another time that stands is left, whatever its time; and
       each whose time a ClockDiscounted discounts (C7) when a date a source gave is left, but not a person's entry;
    5. between two live pulls of one source that give no date, so that each rests on when it was retrieved, remove the one
       whose act's snapshot the other's descends from, whatever their clocks say;
    6. keep the greatest time, with each revision whose times a ClockDiscounted all discounts (C7);
    7. the least version IRI, then the least revision IRI: a version is named from what it says (N3), so the state is the
       same whatever the order of import.

    A Before put into this pod later (cascade:saidBeforeImport) is read by what each document that gives the state placed first
    is dated: the source change time it gives, else when it was made, answered, gathered or pulled. An import's start is no
    day, nor is the day a file was received where that is after the person spoke. queries/derivations/befores-put-in-later.rq
    works out which holds:
    - a document gives the state a source change time after the day they spoke, and another gives it no later than that day, or
      with no day: its source said so again since. The Before orders
      nothing, and the dates rank the two, as in the pod where that document came in after they spoke;
    - no one can tell whether its source gave it again since: they spoke on a day no one knows and the state has more than one
      date; or on a known day, and a change time of the state is later than the other state and than another date of its own,
      since its document may have come in before they spoke or after; or a document that gives no change time, or all that give
      the state, are dated after they spoke; or one has no day, and another gave the state
      too. Not where the other state is the later by every date. Nor can anyone tell, whatever the dates, where another Before
      put in later orders the two the other way. Where the state placed first is active (a clinical or
      workflow status of active, recurrence or relapse, and not refuted) and the other is not, the active one is shown: the Before orders
      nothing and the documents of the other are removed. Otherwise the person's word stands. Either way the review asks (C5);
    - else the person's word stands, and every document's sighting of the state placed first is removed.
    That the active one is shown is this rule's choice, no source's word: to hide an active allergy is the worse mistake. Once
    the person has said in this pod which of the two came first, on a later day, one in doubt orders nothing.
    tests/fixtures/a-state-given-again-around-a-before-put-back shows each.

    A source took a record back where a version states one of the entered-in-error statements of cascade:NegativeStatements,
    or a medicine or a dispense has a status of the class entered-in-error (L1, L2). FHIR R4 has it follow what it withdraws:
    of an observation, "The observation has been withdrawn following previous final release"
    (valueset-observation-status.html), and of every kind, that the data "is subsequently found to be an erroneous entry",
    a record that "should be ignored" (lifecycle.html, 2.2.7). It does not say which of two states with no date is the
    later: showing the withdrawn one is this rule's choice, no source's word, so the review lists it. Where both
    states have a date a source gave, or a pull's, the dates rank them as any two, and a record withdrawn and then given
    again by a later document counts again.

    That a plan is no newer state of what was done is the standards' word. HL7's RIM, which CDA R2 is made of
    (https://hl7.org/cda/stds/online-navigation/infrastructure/rim/rim.htm), calls Act.id "A unique identifier for the Act",
    and says of Act.moodCode: "The moodCode of a single Act-instance never changes. Mood is not state. To describe the
    progression of a business activity from defined to planned to executed, etc. one must instantiate different
    Act-instances in the different moods". So a source that gives one number to an event and to a plan has named two acts
    by it. The plan may be the one that was then carried out, and else is another, as the next dose is.
    So the step is for a plan told by the form of its entry alone, as CDA's mood tells it. A status is state, and can go
    back. Of a visit alone FHIR R4 has one record go from plan to event: "Typically these are in order or the organization's
    workflow: planned, in-progress, finished/cancelled" (encounter.html, 8.11.1.1). That is the typical order and not the
    only one: "additional transitions may be supported, including from terminal nodes (e.g. from "completed" back to
    "in-progress")" (event.html, 12.4.6). So a visit its source states as planned after it stated it as finished reads as
    planned, as any later status does.
    A state says that the act was done where it states no plan, no other negative, nor a status by which nothing was: not-done, cancelled, preparation
    ("The core event has not started yet"), unknown or entered-in-error. So one under way, and one stopped "after at least
    some of the 'main' activity (beyond preparation) has occurred" (codesystem-event-status.html), count as done. So do one on
    hold, which "has been temporarily stopped", and one that states no status, which is an act in the mood of an event.
    A source that took back what was done, or has since said that it was not, leaves none: without the plan, that is the pick. A plan
    that is the older was carried out, and nothing more is said of it. The plan set aside is kept as a state of the record,
    and its entry says that the number names one (C6h). A medication keeps its own rules (L1): an order is no state of its use.
    tests/fixtures/done-and-planned-under-one-number shows it.

    A live pull is its source's answer, and FHIR R4 says what that is: a read "accesses the current contents of a resource"
    (http.html#read), and a search's results are "only guaranteed to be current at the instant the operation is executed"
    (search.html#currency). So a record a live pull gives after the withdrawal came in is not withdrawn at its source then.
    Its meta.lastUpdated is "When the resource last changed" (resource-definitions.html#Meta.lastUpdated), not when the source
    last said so, and may be long before. That is so for step 2b alone: the other steps rank such a sighting by its change
    time. A document's own date is of that document: a searchset's is "the time that the search set was assembled"
    (bundle-definitions.html#Bundle.timestamp). tests/fixtures/a-withdrawn-record-with-no-date-stays-withdrawn shows step 2b.

    A live pull is a document that states pav:retrievedBy, which a file never does, or an import that retrieved a kept
    document again (cascade:retrievedAgainOn, A1). Two are of one source when both name one transmitter, the same agent,
    or neither names one and both state one cascade:serverBaseUrl; two that name neither are not. A file is never ordered
    by when it was imported.

    What the person says last counts. Once they enter a state after judging it, the entry's cascade:observedAsOf later
    than the judgment's prov:generatedAtTime, an Erroneous over that version removes nothing and a Before places nothing
    at it earlier: every document that gives it counts again, the judged revision's own too, so which of them was
    imported first, and so named by the judgment, decides nothing. An entry that an Erroneous itself names is out
    whatever the clocks say, and ends no Erroneous: only another entry of the state does.

    queries/derivations/sightings.rq to current-revisions.rq derive it, and a record's current
    version is its current revision's. A record with nothing left has no current state and is in no entry.

    Example: a copy of an older state, imported later, does not undo the newer one
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When the export "stale-copy" is imported on 2026-01-08 at 10:00
      Then allergy "Peanut" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-01-02 at 10:00 | 1       | active          |                     |
        | 2026-01-06 at 10:00 | 2       | inactive        | 2026-01-02 at 10:00 |
        | 2026-01-08 at 10:00 | 1       | active          | 2026-01-06 at 10:00 |
      And these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 2     |

    Example: a state given again by a newer document is current, whichever was imported last, and adds no revision
      The document made in March says what January's said, and February's, which says otherwise, is imported after both.

      Given a new pod for Finn on 2026-06-01 at 09:00
      And the download "allergy-active-in-january.xml" is imported on 2026-06-07 at 09:00
      And the download "allergy-active-in-march.xml" is imported on 2026-06-08 at 09:00
      When the download "allergy-inactive-in-february.xml" is imported on 2026-06-09 at 09:00
      Then allergy "Peanut" has these revisions:
        | arrived             | version | clinical status | after               |
        | 2026-06-07 at 09:00 | 1       | active          |                     |
        | 2026-06-09 at 09:00 | 2       | inactive        | 2026-06-07 at 09:00 |
      And these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |

    Example: imported in the order they were made, the three documents leave the same state current
      Given a new pod for Finn on 2026-06-01 at 09:00
      And the download "allergy-active-in-january.xml" is imported on 2026-06-07 at 09:00
      And the download "allergy-inactive-in-february.xml" is imported on 2026-06-08 at 09:00
      When the download "allergy-active-in-march.xml" is imported on 2026-06-09 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |

    Example: a 2023 document outranks a record last changed in 2020, though it was pulled today
      The hospital's record of the allergy, inactive, is pulled today and says it last changed in 2020; the document that
      calls the allergy active was made in 2023, the later of the two dates the sources gave. Gus says both are
      his: the pull holds no Patient, and the summary's profile is his clinic's, which his About of the summaries names.

      Given a new pod for Gus on 2026-06-01 at 09:00
      And the pull "allergy-changed-2020" is imported on 2026-06-10 at 09:00
      And Gus files the judgment "allergy-changed-2020-is-for-gus" on 2026-06-10 at 09:01
      And the download "allergy-summary-2023.xml" is imported on 2026-06-11 at 09:00
      And Gus files the judgment "about-the-summaries" on 2026-06-11 at 09:00
      And the matcher runs on the records of "allergy-summary-2023.xml" on 2026-06-11 at 09:01
      Then these entries have these statuses:
        | record            | status |
        | allergy "Peanuts" | active |

    Example: a document made on a day outranks one made at 08:00 in Sydney that day
      The precise time, 08:00 at +10:00 on 31 May, is still 30 May in UTC, and is imported first; the day alone, 31 May,
      is ranked at its first instant at -12:00, noon in UTC, after every time on 30 May anywhere.

      Given a new pod for Gus on 2026-06-01 at 09:00
      And the download "allergy-made-at-a-precise-time.xml" is imported on 2026-06-10 at 09:00
      When the download "allergy-made-on-that-day.xml" is imported on 2026-06-11 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 2     |

  Rule: C3. A person's Before outranks every clock
    A cascade:Judgment with the verdict cascade:Before, by a person, of two
    revisions of one record or of two records a Same joins, names the one it places before the other as
    cascade:earlierMember. The ladder removes the earlier before the clocks rank, so they cannot re-admit it.

    Example: Ada places the newer state before the older, and the older is current
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When Ada files the judgment "new-content-before-first-export" on 2026-01-10 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |

  Rule: C4. Befores that form a cycle remove nothing, and the record is listed for review
    Two Befores ordering two revisions both ways, directly or through others, remove neither, and the record waits on
    the person with each such Before, as tests/fixtures/a-cycle-of-befores-removes-nothing shows.

    Example: two Befores ordering the two states both ways leave the clocks' pick
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      And Ada files the judgment "new-content-before-first-export" on 2026-01-10 at 09:00
      When Ada files the judgment "first-export-before-new-content" on 2026-01-11 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 2     |

  Rule: C5. The review page lists every pick the sources' own dates did not decide
    The review lists each record whose current state was picked over another by the time each was last seen,
    cascade:lastObservedAsOf ("observed later"), or by the least version IRI ("no basis"), beside the state shown and
    each state not shown. It does not list, or name, a state whose time and the shown state's are both dates a source
    gave (cascade:ObservedFromDocumentCreated, cascade:ObservedFromSourceChanged) and differ: those dates settled it. So
    it lists a pick that rests on when a record was pulled, entered or brought in, and a tie. A state is named once, and
    compared by the last time it was seen, and by a revision of it that is left with no time (C7), which stood beside
    the pick: which of its documents wrote a revision of its own decides nothing. A state C2's first five steps removed
    is no candidate: so not one resting on the day a file was brought in beside one that does not, and not the earlier
    of two live pulls of one source that give no date. Two exports, a file and a pull, two transmitters or two servers
    are never ordered by ancestry.

    A document the person had not seen is one imported after the last thing they said of the state. They had seen the revision
    their judgment names whenever they said it, so one that says it was put into the pod later (D1a) asks nothing of the import
    that brought that revision.
    Of a Before put into the pod later, only the question below asks.

    Seven picks are listed with "no basis" though two dates differ or the state is no candidate:
    - two dates a source gave that can mean one time: the way C1 ranks such a date picked, not a date. A day, a month or a
      year can be any time in it, and a date or time with no zone can be in any, from +14:00 to -12:00, but two that both
      lack one are taken to be in the same, whichever it is. So a month and a day in it are listed, and a day and a time
      just after midnight far to the east, and not two days that follow each other;
    - a state a live pull gave, that gave way to a date the source gave because a ClockDiscounted discounts the pull (C7),
      unless a later pull of that source follows it;
    - a state a withdrawal set aside (C2, step 2b): no date shows when it was withdrawn. Beside a state shown that is not
      that withdrawal, only one that would be listed without it: not one resting on the day a file was brought in, nor where
      both dates are ones a source gave, nor one a later pull of its source follows;
    - a withdrawal that gave way to the state shown, newer than the first file with no date that gave it, where another
      such file gives it again and nothing shows, as step 2b asks it, that the state shown is newer than that file too: the
      source may have withdrawn the record a second time;
    - a state an Erroneous removed that a document the person had not seen gives as changed since: with a source change time
      later than any the pod held for that state then, or, where it held none, later than when it was last observed. It may
      have become true;
    - a state a Before removed that a document the person had not seen gives as changed since, in that same way, but
      before the state it was placed before did, so that it is no restart; or gives with no change time: such a source cannot
      say that a medicine was started again, so each newer document asks again. A live pull that gives no date asks only where
      its source's answer changed: the pull of that source before it that gave the record gave another state. One that
      says only when its source answered (cascade:answeredAsOf) does not ask. A withdrawal known from files with no date
      alone asks too where such a file the person had not seen gives it again and nothing shows, as step 2b asks it, that the
      state shown is newer than that file. Where the state shown is such a withdrawal, the first live pull that gives the
      removed state after it, as step 2b counts that, asks too, whatever change time the record carries: its source may
      never have withdrawn the record, or given it again. The person's word stands, and once they have answered, later pulls
      that give the same state ask nothing new.
    - the state not shown of the two a Before put into the pod later orders, where no one can tell whether the source of the
      state placed first gave it again after the person spoke (C2). Where that is the state placed first and a third state is
      shown, it is listed too, unless a Before whose order is not in doubt places it earlier as well. A Before between the two
      said now answers it.
    A document the person had not seen is one imported after the last they said of that state, whenever it was made: a Before
    that places it earlier, an Erroneous over it, or an entry of it or of the state shown. So each of those, made after the
    import, answers either of the last two. But for such a withdrawal and such a pull,
    neither is listed unless, by the dates alone, such a document is the newest:
    among the sightings steps 1 and 2 leave and every one of that state, steps 3 to 5 leave it and none has a later time. An
    older document asks nothing. With no current state, the removed one is named alone.

    No example shows this rule: every export the scripted input holds is stamped by its source, so its change time
    decides. The fixtures under tests/fixtures/ named for ancestry, two writers, a tie, picks no date settles and documents
    imported after a judgment show it.

  Rule: C6. An entry shows every member, its lead's first
    An entry's cascade:leadMember is a record the person entered when it holds one; otherwise the member left once a
    Before outside a cycle has placed the others' current states before its own, directly or through others, and an active prescription written later has
    put the earlier ones aside (C6e), ranked by C2's steps 3, 4 and 6 over all
    those members' sightings together, then by the least member IRI. Where steps 3 and 4 leave no sighting of any of them,
    as in a pod whose writer put a change time beside the day a file was brought in, the least member IRI is taken among them
    all (of a medication's, after C6e's order): a name says nothing of which is newer, but an entry always has a lead.
    The sightings are pooled, not one time taken from each member:
    a document that only confirms a member's state, in the same words or others, must never hand the entry to another
    member's older state. So the latest change time, and whether any date it leaves is better than the day a file was
    brought in, are read from every sighting each record's own ladder left, and a member is ranked by those of any revision at its
    current version. The entry's status and dates are taken the same way, a person's Before included,
    from the members that state one (queries/derivations/entry-sightings.rq, entry-picks.rq), but for the status of a lab
    result or an observation, which goes with its value (C6g). Befores that place A before X
    and X before B place A before B, whatever X says: one that is passed over as below, or that states no status, still
    orders the two around it.

    The status and the dates, but not a result's status, which goes with its value (C6g), come from the members of the
    first of these that the entry holds any of, those passed over left out (cascade:speakingMember, queries/derivations/speaking-members.rq): those that make no negative statement (M26)
    and are no proposal; those of the class do-not-take (L1); the others that make a negative statement; and the proposals
    of a medication (cascade:medicationRequestIntent "proposal"). So one clinic's request not to take it that is on hold,
    over or withdrawn never hides another clinic's that is not. No source says which of two records an entry shows: this
    order is a choice, so that the status does not change with the order of import, or with which of a request to take it and
    a request not to take it is newer. What the records disagree on is said beside the status (C6h).

    A medicine or a dispense its source says was entered in error stays in its entry, since the person may have taken it
    (FHIR R4, MedicationRequest.status: "Some of the actions that are implied by the medication request may have
    occurred."), and gives the entry neither its lead, its status nor its dates (L4's too) while another member is not in
    error. It is passed over (cascade:passedOverMember, queries/derivations/members-passed-over.rq) before the members
    left are ranked, so what the person entered leads those, a person's Befores order those, also through one passed over, and bring back none passed
    over, and where they state no status or no date the entry has none. A member is in error when its current version is of the class
    entered-in-error (L1, L2), whichever words say so. An entry whose every member is in error passes none over. A
    member of any other class, not taken among them, is never passed over. A record of another kind whose status
    is the exact code entered-in-error is in no entry (queries/derivations/excluded-at-source.rq); in other words, it is
    an entry's member as any other.

    A vaccination or a procedure whose records are joined reads as completed where one that makes no negative statement says
    so, whichever record is newer: another that says it was broken off, is on hold or is under way gives the entry no status.
    FHIR R4's EventStatus has completed as "The event has now concluded.", and no standard says which of two sources' records
    to show, so this is a choice, and each member still shows what it says. It adds no word and asks nothing. A later state
    of one record from its own source stands (C2), and so does a person's Before that places the completed state first.
    tests/fixtures/one-given-beside-one-broken-off shows it.

    A Before between two records orders their states, as one within a record does (C2), and not the revisions it names. The
    person said that one record's state is older than the other's, and only news of that record ends it: it changes to
    another state; a document gives the state placed first with a source change time later than what each of the two was dated
    when the person judged, which is the latest change time the pod held for it then, what the person entered of it dated by
    their entry, or, where it held none, when it was last observed; or the person enters that state after they judged it.
    News of the other record does not end it, whatever its date: what that record says now is newer still than the state
    they named, so an old edit of it never brings back what they called older. Two things the person says of the other do.
    Once they call the state they named wrong (Erroneous), and the record is in another, nothing is left to be older than.
    And where they place the state it is in now before the one placed first, that Before holds and not this one
    (queries/derivations/current-revisions-judged-before.rq).
    tests/fixtures/a-before-orders-states-not-revisions shows it.

    An illness comes back. A condition record that says it is over and gives the day it ended says nothing of one that began
    later, so it gives the entry neither its status nor its dates while another member began on a later day
    (cascade:overBefore, queries/derivations/conditions-over-before-another-began.rq): one that is not negative and states no
    end. Each day is read as the days its precision covers, and an end before its own onset is none (M14). The entry reads as
    the members left say: active where the later one does, and with no status where none of them states one, as a visit's
    diagnosis often does not; never resolved for an episode that ended before. It is so whichever file is the newer, and of
    what the person entered too, but not where their Before places the later one's state before the other's.

    Records under one broad code may be of two sides of the body. SNOMED CT 239873007 is an arthritis of a knee, left or right.
    The records stay one entry (M27), but one that says it is over ends none that says it is active, recurring or relapsed when
    their names state opposite sides: the cascade:conditionName of one has the word "left" and not "right", and that of the other
    "right" and not "left", each as a whole word in any letter case. Then the one that is over gives the entry neither its lead,
    its status nor its dates (cascade:putAsideBy, queries/derivations/conditions-put-aside-by-one-of-the-other-side.rq), whichever
    file is the newer: the entry is active, and its name, its first codes and its dates are the active one's. FHIR R4's
    clinicalStatus is "The clinical status of the condition"
    (https://hl7.org/fhir/R4/condition-definitions.html#Condition.clinicalStatus), the record's own, so it states nothing of the
    other side's. That the entry shows the active one is our choice, and no source's word, and where it is mistaken, an illness
    that is over is still listed and none that is active is missed. Names that state no side, or both, or one alone, change nothing,
    and nor do two codes: an illness is often coded anew as it goes on, a pregnancy by its trimester, and its end is its end. No
    side is read from a code, whose own name the pod does not keep, and the words are read in English alone. A record's own next state ends it,
    whatever its name (C2). What a person said stands above this: a Before that places an active one's state before that of the
    one that is over, and their own entry of the condition as over.

    An entry takes its name and codes from its lead, and shows
    each member's current values, the lead's first, then those of the member that would lead the rest, and so on, so a
    reader orders members by the sources' dates and never by when each arrived. No merged record is stored, and no triple of a version is copied, so no count over the union sees one twice.

    The review lists an entry whose members' current versions state more than one allergy criticality, naming each
    member (criticality-disagrees): the entry shows the highest, and the person sees which source said less. A negative
    member's criticality counts for neither (M26). It lists
    two records currently different that other Sames still join in one entry, with the least counting Different that
    names both (judged-different-still-joined): a Different keeps no entry apart, so the person sees that their
    Different and the Sames through a third record disagree. tests/fixtures/highest-criticality and
    joined-through-a-third-record show them.

    The example shows a member in error passed over. No scripted input but a kit's joins a record the person entered to an
    imported one: Priya's kit shows that, P15 and P11, and tests/fixtures/the-lead-member and
    tests/test_differing_directions.py show the rest.

    Example: a prescription in error, written and entered later, leads no entry that holds one that is not, nor gives it a status or a date
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-once-a-day-in-june" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-twice-a-day-in-november-nullified" on 2026-12-03 at 09:00
      When the matcher runs on the records of that entry on 2026-12-03 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, November, nullified" shows:
        | field        | value                                            |
        | status       | active                                           |
        | lead member  | medication RxNorm 197361 "amlodipine 5 MG, June" |
        | written date | 2026-06-01                                       |

  Rule: C6b. An allergy entry shows the most severe severity any member states, and says when one could not be ranked
    An allergy states a severity on each of its reactions (cascade:reactionSeverity) and may state one for the allergy
    itself (cascade:severityStatedForAllergy, a Severity Observation C-CDA places directly under the allergy). Each
    member is read from its current version, and the entry's cascade:topSeverity is the most severe of what they state:
    severe over moderate over mild. A severity stated for the allergy is one the source stated, so it counts, and the
    entry shows it as stated for the allergy beside the reactions' own. A reaction is never given the allergy's severity,
    nor one reaction another's. Where one version states a severity for the allergy and on a reaction, the entry keeps
    the most severe of both: C-CDA on FHIR's CF-allergies says "If severity is assigned at both levels, the reaction
    level should be used", and this rule departs from that sentence, because both are severities the source stated and
    the pod does not pick a winner between them (PRINCIPLES.md 4).

    A severity the source stated that no word ranks, a cascade:reactionSeverityCode or cascade:severityCodeStatedForAllergy
    with no word beside it, is never dropped and never read as mild: the entry has cascade:topSeverityNotRanked, and shows
    "mild, and one severity not ranked", or no severity and "one severity not ranked" where nothing else was stated.

    A negative member states none that counts (M26 and cascade-vocabulary#820): a member its source refutes or states as
    absent, or one that says none is known, never raises the entry's severity, however severe a reaction it holds. The review lists an entry
    whose members state severities of more than one rank (severity-disagrees), naming each member that stated a less severe
    one, so the person sees which source said less, as criticality-disagrees does.

    No example here shows this rule: no scripted input holds an allergy whose reactions differ in severity. The fixtures
    tests/fixtures/the-most-severe-reaction, a-severity-that-cannot-be-ranked, a-refuted-allergys-severity-is-not-counted,
    severity-stated-for-the-allergy-counts and severity-at-both-levels-in-one-version show it.

  Rule: C6c. A lab result entry's list row shows one reference range, the one normal range for everyone its source gave, and says how many it states when it has none
    A lab result's version states a cascade:ReferenceRange node for each range its source gave (cascade:referenceRange):
    a normal range, a critical range, a child's range. A row has room for one range's bounds, so the entry's
    cascade:rowRange is the one normal range with no appliesTo and no age that one version states, when it states exactly
    one: the current version of the member its value is from (C6g), or the lead's where the entry has no value and the
    lead states none; and nothing else is ever the row's range. A range is normal when its source states no type (FHIR:
    "If this element is not present then the normal range is assumed") or states a normal code: referencerange-meaning's
    normal, or ObservationInterpretation's N, which a C-CDA range's interpretationCode carries; and it is normal for
    everyone when it also states no population (an appliesTo code or text) and no age. FHIR's rule is that an absent
    appliesTo is the normal population, so a range for females, for pregnancy or for ages 1 to 17 is that population's
    range, and showing it for everyone would be a guess: any such range gives the count, not the row range, even when it
    is the only one. A normal range and a critical one give the normal one; two normal
    ones for everyone, or an adult's and a child's, give none, and the entry has cascade:rangeCount, how many ranges the
    version states, so the row says "2 ranges" and the page lists them all with their type and population. A lone range typed H or HH is no normal
    range: the entry has no row range and a count of one, and the range is carried as a range of its type.

    A type in words alone, cascade:referenceRangeTypeText and no code, is a type that was stated and is not read as
    normal, and neither is a type code in a system the vocabulary lists no IRI for; the fixture
    a-type-in-words-is-not-normal holds two ranges, one of each, in two results. A lone range typed follicular,
    therapeutic or recommended is no normal range either: like one typed H, it gives a count of one. Two ranges of one version that say
    the same in every value are one node and count once.

    No example here shows this rule: no scripted input holds a lab result with more than one range. The fixtures
    tests/fixtures/a-lone-normal-range-is-the-row-range, a-lone-untyped-range-in-words-is-the-row-range,
    a-normal-and-a-critical-range-give-the-normal-one, two-normal-ranges-give-none-and-a-count,
    a-lone-high-range-is-no-row-range, a-range-for-a-population-is-no-row-range and a-type-in-words-is-not-normal show
    it, and queries/derivations/row-ranges.rq reads it.

  Rule: C6g. A lab result's or an observation's value, unit, range and status come from one record, the newest that says anything of the value: it gives a value, or says that there is none
    Two records of one test are often joined while one is still waiting: it has no value, and a newer document makes it the
    lead. So one member decides: the lead where it says anything of the value, and otherwise the member that would lead
    those that do, ranked as C6 ranks the members. A member says something of the value when it states one, or when it says
    more than that it does not have one; one that says only that is passed over. Where the member that decides states a
    value, it is the entry's cascade:valueFrom. The value, its unit, the reference range (C6c) and the status are all that
    member's, and never mixed: a number beside another record's range is judged by the wrong range, and a
    "final" another record states does not say that this number is final. So where that member states no range or no
    status, the entry shows none. Where no member states a value, the range is the lead's and the status is taken as C6
    takes it. The lead, the name, the codes and the dates do not change.

    A version states a value when it states:
    - any of cascade:ResultValueKinds, so a quantity, a coded answer, words, a range, a ratio, a boolean, a date, a time, a
      period and samples alike. A coded answer with no words is a value, so the entry shows its code and no other record's
      number;
    - a cascade:component that states one itself, as a blood pressure's does, or the records a panel names
      (obo:RO_0002351). Its value is in its parts, and another record's words are not put in front of them.

    A reason why there is no value (cascade:valueAbsentForReason) is no value, of a version or of a component. FHIR R4,
    Observation.dataAbsentReason: "Provides a reason why the expected value in the element Observation.value[x] is
    missing."

    Showing another record's value is this rule's choice of what to show first, and nothing a source said. Where the member
    that decides says more than that it does not have the value, the entry has no value and no other record's range, and its
    status is the lead's. So of a final 7.1, a newer record corrected with no value and a newest one that waits, the entry
    shows no number: the waiting one says nothing of the value, and the corrected one is newer than the 7.1. For cancelled,
    error and not-performed the standard says only that this record has no value; that the other, older record's number is not
    shown either is this rule's choice. What a record says is what its code system defines:
    - a workflow status (FHIR R4, https://hl7.org/fhir/R4/codesystem-observation-status.html). cancelled: "The observation is
      unavailable because the measurement was not started or not completed (also sometimes called "aborted")." corrected:
      "Subsequent to being Final, the observation has been modified to correct an error in the test result." amended:
      "Subsequent to being Final, the observation has been modified subsequent. This includes updates/new information and
      corrections." FHIR does not say that a corrected or an amended observation with no value took its value back. It says
      that the result was changed after it was final, so the older number may be the one that was changed, and not showing
      it is a cautious choice;
    - stated as not observed (cascade:statedAbsent, which quotes CDA's negationInd): a value it states is what was not
      observed, so that value and its range are not shown either;
    - a reason for having no value (FHIR R4, https://hl7.org/fhir/R4/codesystem-data-absent-reason.html). error: "Some system
      or workflow process error means that the information is not available", of which Observation.dataAbsentReason says that
      it "could be used when the measurement was not completed"; its narrower codes not-a-number, negative-infinity and
      positive-infinity, a numeric value "undefined or unrepresentable", "excessively low" or "excessively high";
      not-performed: "The value is not available because the observation procedure (test, etc.) was not performed";
      not-applicable: "There is no proper value for this element";
    - a null flavor (HL7 v3, https://terminology.hl7.org/7.0.0/CodeSystem-v3-NullFlavor.html). NA: "Known to have no proper value";
      NINF and PINF: "Negative infinity of numbers", "Positive infinity of numbers"; TRC: "The content is greater than zero,
      but too small to be quantified", which is what the test found.

    A record says only that it does not have the value when it waits, registered ("there is no result yet available") or
    preliminary ("data may be incomplete or unverified"), states no status or the status unknown, or is final with no
    reason, and gives no reason or any other one: unknown is "The value is expected to exist but is not known", and masked,
    unsupported, as-text, not-permitted and the other null flavors say that the value is not given here or not in this form,
    never that there is none. It is then passed over.

    So is a record whose reason has no code, whatever its words ("See comment", "Pending"): FHIR says of such a reason what
    is quoted above, why this record has no value, and nothing of another record's number, and the rule cannot read the
    words. A component's reason is of that component (FHIR R4, Observation.component.dataAbsentReason), not of the result.

    The reason a record gives for having no value is information for the person, who otherwise sees an empty result and not
    that the test has to be done again. An entry with no value gives the reason of the member that decided that it has none;
    where no member did, or that one gives no reason, the lead's; and no other member's, whose reason says why that record has
    no value. An entry with a value gives none for the whole unless the member the value is from states one itself, as of a
    blood pressure whose numbers are its components'. A component with no value gives its own, of that same member alone. So
    a reason never stands beside another record's number. It is given as its source did, in words (cascade:absentReasonText)
    or by a code, and where there are no words, by what HL7 calls the code (its skos:prefLabel). It is no disagreement (C6h)
    and asks nothing of the person.

    A record that says no (M26), one cancelled or stated as not observed, gives no value while another member says none of
    that, whichever leads.

    What the person entered comes before a document's here as it does for the lead (C6), among the members that say anything
    of the value: a number the person entered stays beside a document corrected later, and one the person entered as
    cancelled is not replaced by a document's number. A record the person entered that only waits says nothing of the value,
    so the documents decide, and a newer one of them that says there is none still hides an older one's number.

    The flags go with the value (C6i).

    No example here shows this rule: no scripted input joins a result that waits to one that has its value. The fixture
    tests/fixtures/a-result-takes-its-value-from-the-first-member-that-states-one shows it, and
    queries/derivations/value-member-candidates.rq, value-deciding-candidates.rq and entry-values.rq read it.

  Rule: C6d. A systolic and a diastolic blood pressure are shown as one only inside one observation or one panel, and by their own times where a panel holds more than one of either
    A screen shows a systolic blood pressure (LOINC 8480-6) beside a diastolic (8462-4) as one blood pressure only when one
    observation or one panel holds them both; the pod stores no pairing, and cascade:pairedDiastolic, of the systolic, is
    read. FHIR R4 sends a blood pressure as one Observation (85354-9) with the two as its cascade:component nodes, and its
    current version's one systolic and one diastolic component pair; a component has no time of its own, so a version
    holding two systolics or two diastolics pairs none of them. C-CDA sends them as two Vital Sign Observations in one
    Vital Signs Organizer, a panel naming each as a record (obo:RO_0002351), as FHIR's hasMember does: the panel's current
    version's one systolic and one diastolic pair, whatever their times. Where it names more than one of either, a
    systolic and a diastolic pair only when they are the panel's only systolic and diastolic of one time: the two have
    the same time (cascade:resultClinicallyRelevantTime, of each one's current version), written to the same precision:
    two xsd:dateTime at one instant, whatever offset or form it was written in (07:30:00Z and
    07:30:00+00:00 are one; a time with no offset never pairs with one that has an offset), or two equal xsd:date,
    xsd:gYearMonth or xsd:gYear; a date never pairs with a dateTime. A panel is a record whose current
    version holds any of cascade:testName, cascade:testCode or cascade:testCodeInOtherSystem (a panel's name is not
    guaranteed: C-CDA R2.1 needs no displayName, and a FHIR code may have no display or text), never a report (which holds
    cascade:reportName, cascade:reportCode or cascade:reportCodeInOtherSystem and none of those): a report
    that names a systolic and a diastolic pairs nothing. Otherwise each is shown alone: a systolic and a diastolic in no
    common panel or observation are never paired, at one time or not, two systolics at one time in one panel pair with
    no diastolic of that time, and a member two panels name is paired in neither. A negative version gives no reading
    (matcher.feature, M26): one stated as absent keeps the value that was not observed, so it, its components or its
    panel pair nothing, and it stands against no other pairing.

    No example here shows this rule: it reads cascade:pairedDiastolic, which the vocabulary's derivations give and a kit's replay
    does not derive (P14 shows the panel and its two observations, KHC-VS-0327, 148 over 92, not their pairing). The fixtures
    tests/fixtures/a-blood-pressure-of-two-components-is-one-pair, a-systolic-and-a-diastolic-in-one-panel-are-one-pair,
    two-blood-pressures-in-one-panel-pair-by-their-own-time, two-systolics-at-one-time-in-one-panel-are-each-alone,
    a-systolic-and-a-diastolic-in-no-common-panel-are-each-alone and a-member-two-panels-name-is-paired-in-neither, two-offsets-of-one-instant-are-paired,
    an-offset-and-the-instant-it-names-are-paired and
    a-report-naming-a-systolic-and-a-diastolic-pairs-nothing, a-panel-with-only-a-test-code-pairs-its-systolic-and-diastolic,
    a-panel-with-only-a-test-code-in-another-system-pairs-its-systolic-and-diastolic,
    a-panel-of-readings-timed-by-one-date-is-one-pair, a-panel-of-a-date-and-a-date-time-pairs-nothing,
    a-panel-of-readings-at-two-instants-is-one-pair and two-dates-in-two-offsets-are-not-paired show it, and queries/derivations/blood-pressure-pairs.rq
    reads it.

  Rule: C6e. An entry shows the prescription written last first, unless a person said otherwise
    The day a prescription was written is its own date (FHIR R4, MedicationRequest.authoredOn: "The date (and perhaps
    time) when the prescription was initially written or authored on."); when its record last changed at its source, or the
    date of the document that gave it, is not. So of the prescriptions of one entry, one that another active one puts
    aside gives the entry neither its lead, its status nor its date. An active prescription (cascade:activePrescription)
    is a member whose current version is a request (cascade:prescribedOrReported "prescribed") of the class active (L1),
    which neither a request that it not be taken nor a proposal has. The one put aside is a request too, in
    any status. A list of what the person takes is no request ("reportedUse"): of two that are active it puts nothing aside
    and is never put aside, so it can still come first, and C6f says so when its directions differ. 5 says what one in use
    does to one that is not.

    1. An active prescription written on a later day than another comes after it. Its day is later when the first day its
       cascade:prescriptionWrittenDate can mean is after the last day the other's can: a year is its first day to its last,
       a month too, and a date or a time is the day its source wrote, whatever its time or zone. Two times that both state
       a zone must be in that order as instants as well. So two of one day are in no order, nor a month and a day in it,
       nor one that states no day.
    2. Where 1 puts neither later, one that names the other as its cascade:priorPrescription comes after it. FHIR R4 says no
       more of the other than that it is "earlier" and "related", so this orders the two and never hides that they differ.
    3. One that comes after another puts it aside, but for what a person said:
       - by 1, not where a person's Before, directly or through other Befores, places the other's current state after
         the later one's (C6). Nor where it places it after that of any prescription of the entry that states a written day,
         unless the later one was written on a later day than that prescription. So a Before that shows June's over
         November's shows it over September's as well, and not over one written in December. A Before in a cycle places
         nothing (C4);
       - by 2, not where the other comes after it in turn, through any of 1, 2 and Befores;
       - by either, not a member the person entered, where the later one came from a document.
    4. For each of the lead, the status and the date, a prescription is out while one that puts it aside is in the running
       for the same. The members left are ranked as C6 ranks them. One is always left.

    5. A record that is not in use is put aside by one of the entry that is, whichever is newer, for all three of 4. FHIR R4
       (https://hl7.org/fhir/R4/medicationrequest-definitions.html) says of a prescription's status: "A code specifying the
       current state of the order." So that one order ended says nothing of another that has not. That the entry then reads
       as in use is our choice, and no source's word: to miss a medication that is taken is the worse mistake, and C6h says
       that one was stopped, or is not taken, and asks. In use is a record of the class active, or a report with a start and no stop (C6h). Not
       in use is one of the class stopped, paused or not-taken. Then:
       - an active prescription puts aside each other prescription not in use, and a report that the medication ended or is on
         hold or is not taken;
       - a report in use puts aside each prescription not in use, as no prescription says what the person takes, and a report of
         a course that was over before (C6h), or that stopped before the source of the one in use gave it
         (cascade:stopBeforeReport), and one not known to have been said after it (cascade:notKnownToFollow, C6h), and one by another source
         that it was stopped or is on hold (cascade:stoppedByAnotherSource, C6h). Of two other reports the newer stands (C6): a source's own later word, and a course that ran out;
       - a record of the class unknown, as a completed prescription is, is not put aside, so it can come first and C6f says so
         when its directions differ. But it gives no status while another says more: one of the class active, or, unless it is
         itself a report with a start and no stop, such a report;
       - what a person said comes first: not a record a Before places after one in use, whichever that is, and not one the
         person entered, where the other came from a document. But a completed prescription the person entered, beside an
         active record from a document, leads the entry and gives it no status: completed is "All actions that are implied by
         the prescription have occurred." (https://hl7.org/fhir/R4/valueset-medicationrequest-status.html), which says
         nothing of whether the medicine is taken, so nothing the person said is overruled.
    6. Where nothing above picks one of two records shown at one time, their names would, and a name says nothing. So before the
       name: an active prescription, then another record in use, then the rest; and of those the one written last, one that
       states no written day coming after those that do.

    No order of import changes what 1 to 6 give, as they read nothing of when a file was brought in. A prescription written
    for a later day is shown first before that day comes: a derived value does not depend on today's date.

    The fixture tests/fixtures/the-last-written-prescription-leads and tests/test_differing_directions.py show the rest.

    Example: of two active prescriptions the one written in November leads, though June's was entered later, and the review lists both
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-twice-a-day-in-november" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-once-a-day-in-june" on 2026-12-03 at 09:00
      When the matcher runs on the records of that entry on 2026-12-03 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, June" shows:
        | field        | value                                                |
        | status       | active                                               |
        | lead member  | medication RxNorm 197361 "amlodipine 5 MG, November" |
        | written date | 2026-11-02                                           |
      And the review lists:
        | needs             | records                                                                                              |
        | directions-differ | medication RxNorm 197361 "amlodipine 5 MG, June", medication RxNorm 197361 "amlodipine 5 MG, November" |

  Rule: C6f. An entry says when its members' directions differ, and picks neither
    The members compared (cascade:comparedMedicationMember) are these of a medication entry:
    - each whose current version is of the class active (L1);
    - the entry's lead, when its class is unknown, as that of a list that states no status is, or of a completed request.
      A person reads the lead's directions first, so they count though no source says that they are current. No other
      member of class unknown counts: an old completed prescription behind the lead is no difference to report.
    A request that the medication not be taken (cascade:doNotPerform true) and a proposal
    (cascade:medicationRequestIntent "proposal") never count, nor does a lead that is stopped, paused, not taken or entered
    in error. The lead is picked by C6 to C6e, which read nothing of this rule.

    What cascade:prescribedOrReported says makes no difference: an active prescription (C6e) is compared, and so are a list
    of what the person takes, a medication reported as self-prescribed and what the person entered. So a list whose old
    dose leads its entry is named beside the prescription of the new one.

    Two of them may both be right, as one tablet in the morning and one at noon, or one may
    have taken the other's place without its source saying so. No source says which, so the entry says that they differ:
    its row carries directionsDiffer, and the review lists it (directions-differ), naming each member whose
    directions differ from another's (cascade:directionsDifferFrom). It is derived, and never stored as a source's word.
    That one names the other as its prior prescription, that a Before or C6e shows one first, or that the person entered one,
    takes nothing off the list.

    What is compared is how much to take and when, of each current version's cascade:structuredDosage nodes as a set. So
    the steps of one taper differ from nothing. A dosage that states no amount, no timing and no words is not counted,
    and a member with none that counts differs from nothing.

    The amount of a dosage is its dose and its rate, each a quantity, a range or a ratio. Two quantities are the same when
    their numbers are equal, they have the same comparator, and their units are the same. Where both state a
    cascade:ucumUnit, those are compared as M21 compares a result's: each annotation in braces is dropped, a unit of
    annotations alone is 1, and the litre's l and L are one, so {tbl} is {tablet}. Else the units are the same when any way
    the one writes it, cascade:unitText or cascade:ucumUnit, is one of the other's in lower case. A quantity that states no
    unit has the same one as any other. Nothing is converted. An upper limit on the dose differs only where both state one
    and they are not the same.

    The timing of a dosage is, in elements, its frequency and its period, each with its upper end, its events and offset,
    times of day, days of the week and how long one time lasts. A period is compared as a length of time: 24 h is 1 d. A
    period with no frequency is once in it (FHIR R4: "If no frequency is stated, the assumption is that the event occurs
    once per period"). Once in 12 h is not twice in 1 d: as stated they are two schedules. Whether it is as needed is
    compared too: cascade:dosageAsNeeded true, or a reason for it, on both or on neither. A dosage with a
    timing code and no frequency, period, event, time of day or day of the week states its timing in codes: two are the
    same when they have a code in common and are both as needed or both not. No code is read as elements, since no table
    here says what one means. Where each of the two members' dosages have more than one cascade:dosageSequence, two
    dosages must have the same place in the order of those numbers, whatever the numbers are. How long the course runs, its bounds and its count, is not compared, nor the route, the site, the method or
    any additional instruction.

    A dosage's words are its cascade:dosageText, else its cascade:dosageTimingCodeText, and beside either its
    cascade:dosagePatientInstructionText, each in lower case, with runs of spaces made one, none at either end and no full
    stop at the end.

    The amount and the timing are each compared by how the two members state them:
    1. One of them that either member says nothing of, in elements, codes or words, does not differ.
    2. One that every dosage of both members states in elements, or every one in codes, is compared by those. So is
       one that both say something of when neither member has any words. When both the amount and the timing are,
       they are compared together: the two differ unless each dosage of either has one of the other with the same amount
       and the same timing.
    3. Any other is compared by the words: the two differ unless they have the same words, every dosage's together. So the
       same directions in other words are listed only when there is nothing but words to go on, and a dose in elements
       with its timing in words is not passed over. Where the amount and the timing are
       both compared by 2, a difference in the words, the instructions for the patient among them, is not listed.

    A known limit: a timing code on one side and a timing in elements on the other are compared by the words, so where both
    say the same words and those say no time, as "as directed" beside the code QD and beside twice a day, no difference is
    listed.

    The fixture tests/fixtures/medications-whose-directions-differ and tests/test_differing_directions.py show the rest.

    Example: a list that still says once a day leads its entry, and the review lists it beside the prescription of twice a day
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-twice-a-day-in-november" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-once-a-day-on-a-list" on 2026-12-03 at 09:00
      When the matcher runs on the records of that entry on 2026-12-03 at 09:05
      Then the entry of medication RxNorm 197361 "amlodipine 5 MG, November" shows:
        | field       | value                                                 |
        | lead member | medication RxNorm 197361 "amlodipine 5 MG, on a list" |
      And the review lists:
        | needs             | records                                                                                                 |
        | directions-differ | medication RxNorm 197361 "amlodipine 5 MG, November", medication RxNorm 197361 "amlodipine 5 MG, on a list" |

  Rule: C6h. An entry says what its records disagree on beside its status, and picks neither
    cascade-vocabulary#829. An entry shows one status, and two records of one thing may not agree on it. So beside the
    status an entry carries each word of cascade:EntryDisagreements that holds of it, and the review lists it, by the same
    word, with the records on both sides. A word says what a record states. It never says which record is right, and no
    source said that the two disagree. An entry may also leave open what matters, and then
    one record alone carries the word. The words of a result's value and flags are C6i's, and no item of the review; nor are same-number-plan and status-not-known, which ask nothing. To add a word is to add a concept, the derived property its
    cascade:disagreementProperty names, the derivation that writes it, and its line in the tables of
    queries/reads/disagreements.rq and queries/reads/review.rq.

    - do-not-take: a record asks that the medication not be taken, and another of it does not (cascade:besideDoNotTake).
      FHIR R4's MedicationRequest.doNotPerform: "If true indicates that the provider is asking for the medication request
      not to occur." Which such record counts is the class do-not-take's to say (L1, lifecycle.feature, which quotes FHIR
      R4's Request.status for it): one withdrawn, stopped, on hold, a draft or satisfied does not.
      The other record makes no negative statement and is neither a proposal nor in error. One that was stopped or completed
      is one too, since the entry then shows that and not the request.
      That the two are in one entry is not needed: one in another entry counts when the current versions share an RxNorm code
      or an NDC, as in M16, or when it asks it of an ingredient of the other's product, which is a choice. M26 keeps the matcher from joining the two, so most pairs are of this sort. The
      word is then on the entry of the record that does not ask it; that of the one that does reads do-not-take already. A
      medicine with no code is found only within its entry.
      NLM's RxNorm (https://www.nlm.nih.gov/research/umls/rxnorm/docs/appendix5.html) tells an ingredient (IN), "A compound
      or moiety that gives the drug its distinctive clinical properties.", from a clinical drug (SCD), "Ingredient + Strength +
      Dose Form", and the product ingredients tables say which ingredients a product has (cascade:namesIngredient). A request
      that names nothing narrower than an ingredient is of every strength, form and brand of it, and of a combination that has it
      among others, which is known by its precise ingredients, and by its parts where the table has them
      (cascade:combinesIngredient, RxNorm's has_part, https://www.nlm.nih.gov/research/umls/rxnorm/docs/appendix1.html).
      A request of one strength is not of another that shares no code with it. Where the two share the ingredient's code beside their own it counts all the
      same: a brand and its generic look alike to the table, and to miss a request is the worse mistake.
      Of a vaccination or a procedure the word is on a plan of it (cascade:planned true) beside a record that asks that it not be
      given or done (cascade:doNotPerform true). FHIR R4's ServiceRequest.doNotPerform
      (https://hl7.org/fhir/R4/servicerequest-definitions.html): "Set this to true if the record is saying that the
      service/procedure should NOT be performed." The two are of one entry, or of two that share a code by the matcher's rules for the
      kind (R1, R2 and R4), and no day is asked for: the same page says of it "In general, only the code and timeframe will be present",
      and no term holds that timeframe yet, so what is asked of one season alone is marked beside a plan for another, a known limit. The plan is marked
      whichever was said first: our choice. A record that it was given or done is no plan, and has no word. A person's Different ends the
      word and the question between two entries, as it does a says-no.
      Nor is the day of such a plan the entry's (C6) while another of its records says that it is not to be done, or was not done
      (date-member-candidates.rq): the day a thing was planned for is no day of what its entry then says, and the record keeps it.
    - says-no: a record of the entry does not say no, and another, of the entry or of another one, does: the one makes no negative
      statement, and the other is refuted, stated as absent, not done or says that none is known (cascade:besideSaysNo). These are four statements
      (cascade:NegativeStatements quotes the standards) and each member keeps its own. The entry's status may be either's: a
      result's goes with its value (C6g), so it can be that of the record that says no. A record that no allergy is known,
      joined to one of an allergy, counts, and the entry is that allergy whichever is newer. FHIR R4
      (https://hl7.org/fhir/R4/allergyintolerance.html, 9.1.3.3): "Prior to adding a new allergy/intolerance, a list of
      existing negated and refuted reactions should be reviewed and reconciled." And that the entry is that allergy: "care
      should be used when adding new AllergyIntolerances to a list to ensure that any negation statements that are voided by
      the addition of a new record are removed from the list."
      That the other negative statements do not count is a choice, and no standard's word: an act only planned, a cancelled
      or withdrawn one, a dispense declined, a medication not taken, and a record in error.
      M26 keeps the matcher from joining a record that says no with one that does not. So of an allergy, a vaccination or a procedure
      the other may be in another entry: it is one that the matcher's rules for the kind (R1 to R4) would join, by what the two state now, if it did not say no, and no
      wider. Both keep their entries and their statuses, an active allergy stays listed, and the word is on the entry of the record
      that does not say no. That a record that no allergy is known at all stands beside none is from this: it names no substance. A
      condition is marked within its entry alone.
      Two of two entries have no word where the days say that they are of two times. An allergy ruled out in 2019 and found in 2026
      is no disagreement: FHIR R4 (https://hl7.org/fhir/R4/allergyintolerance-definitions.html) says of onset[x] "Estimated or actual date, date-time, or
      age when allergy or intolerance was identified.", and of lastOccurrence "Represents the date and/or time of the last known occurrence of a
      reaction event." So one that was identified, or had a reaction, after the day the other was said to be ruled out stands unmarked. Not so one that was only recorded since
      (recordedDate), as a clinic that takes on a patient writes down what it is told. A procedure that was called off and done a week
      later is none either, nor one done in March beside another of it that was not done in October: FHIR R4
      (https://hl7.org/fhir/R4/procedure-definitions.html) says of performed[x] "Estimated or actual date, date-time, period, or age when the procedure was performed.",
      and one day's act is not another's. A vaccination's rules ask for one day already. One that says no and gives no day of its own was said
      on the first day its source gave the state it is in now, after any other state of it: a file downloaded each month that lists it again says nothing
      new. Where another state was given as late, it is the day its record is ranked by (C2); and never the day a file was brought in. Where the days do not say so, as where one is missing or is a year that holds the other, the
      two are marked and asked about: our choice, as to miss a record that says no is the worse mistake.
      Nor has a vaccination or a procedure the word beside one that the same source gives (cascade:listedBy, two organizations judged the same being
      one), unless the two are of one code and one day, each stated to the day. A clinic that gave one influenza vaccine and notes another
      of its group as not given that day swapped the two, and one that did a colonoscopy in 2016 and lists another as not done, on no day, speaks
      of two: it knows its own acts, so two records of it are two events. That is our choice, and no standard's word. An allergy is no
      event, so one source's two records of it are marked as two sources' are.
    - one-stopped: a record of a medication is in use, the entry's status is from such a one (C6e), and another says it was
      stopped or is on hold (cascade:besideStopped). FHIR R4 (https://hl7.org/fhir/R4/codesystem-medicationrequest-status.html)
      says of stopped: "Actions implied by the prescription are to be permanently halted, before all of the administrations
      occurred." Of on-hold: "Actions implied by the prescription are to be temporarily halted, but are expected to continue
      later." Each is of one prescription, so both records can be true, and neither says what the person takes.
      Of a report (https://hl7.org/fhir/R4/codesystem-medication-statement-status.html) completed is "The medication is no longer
      being taken.", stopped "Actions implied by the statement have been permanently halted, before all of them occurred.", on-hold
      "Actions implied by the statement have been temporarily halted, but are expected to continue later.", not-taken "The
      medication was not consumed by the patient", and active "The medication is still being taken."
      One that was over before another in use began is not marked (cascade:overBefore): each renewal leaves one behind, and a
      word on each medication renewed for years would be none. It was over before in four cases. The last day it can have run to
      is before the first day the other can have begun: the one's is the stop a report gives, and of a request the last of the
      ends it was planned to run to, where its source gives one, else the day it was written; the other's the day written, or the
      start a report gives. Or the other is a report that the medication is still being taken, which was said on a later
      day than the stop the one states, so the use went on after it. The day a report was said (cascade:saidOnDay) is the day it was
      asserted, where it states one (cascade:assertedDate): FHIR R4 (https://hl7.org/fhir/R4/medicationstatement-definitions.html) says of
      dateAsserted: "The date when the medication statement was asserted by the information source.", and a file made in October
      can hold a list of January. Else it is the day its author wrote it: of a C-CDA entry its own author's time, else its document's
      (pav:authoredOn), as HL7's C-CDA R2.1 (https://hl7.org/cda/us/ccda/StructureDefinition-AuthorParticipation.html) says: "CDA R2
      requires that Author and Author timestamp be asserted in the document header. From there, authorship propagates to contained
      sections and contained entries, unless explicitly overridden." Of a FHIR document it is the Composition's date
      (https://hl7.org/fhir/R4/composition-definitions.html): "Note that this is the time of authoring. When packaged in a document,
      Bundle.timestamp is the date of packaging." What the person entered was said that day. Never is it the day a file was made, a server
      answered, a record was changed or a file was brought in, nor the day the report speaks of (cascade:medicationUseTime).
      Where one of two reports of use gives no such day, and nothing else shows that the one that says it ended, is on hold or is
      not taken was said after the other, their order is not known (cascade:notKnownToFollow): the medication stays among those taken,
      with the word, and is asked about. That it stays is our choice. Something else shows it where the other's file was made, or its source
      last answered with it, before the day the one was said, or before the stop it gives, as nothing is said before it is so.
      A C-CDA entry whose author wrote it before a stop, in a document made after, keeps the medication listed too, with the word:
      the document still lists it. Which of two other records is the newer is still C2's alone.
      Or the other names it as its prior prescription, or a person's Before says so.
      A report with a start and no stop is not such a report: its source does not say that the use goes on. So a stop that
      its own source, or a course that ran out on another's list, gives on that day or later can be the one it left out, and stands when that is the newer. A stop before the
      day its source gave it is not: FHIR R4, of the time a medication was taken: "If the medication is still being taken at the time
      the statement is recorded, the "end" date will be omitted." So a list of June 2026 that gives a start in 2018 and no end
      leans to a use that went on after a course that ended in March 2019, whichever file is the newer: the medication stays listed, with both
      words, no-stop-date and one-stopped, and is asked about. That it stays is our choice, as the sentence says what a
      medication still taken looks like, and not that each that looks so is.
      FHIR R4 has no element for the day a request was stopped, so the day it was written, or the end it was planned to have, stands in for
      it: our choice. So "over before" means "written before" for a request with no planned end: one of June that was stopped on 15 December,
      beside an active one of July, is not marked, even where its source dates the change (cascade:statusChangedTime), which is
      not read here: a known limit. One of the same day, or with no such day, is marked.
      The other record may be in another entry whose current version shares an NDC or an RxNorm code, as for one-not-taken below:
      the matcher joins no prescription with no date (M15), so the two are two entries, one active and one stopped. The word is on the
      entry with the record in use, and one answer covers both. It is so only where the other is not known to be over before: not
      where any in use of that medicine, in whichever entry, began after it, as a renewal does, or names it as its prior prescription, nor where it is a report with no
      stop that its source gave before the one in use began. One that gives no day at all may be of last week or of ten years ago, and no source
      says which. It counts only where the document that gave it gives a medication taken now too, as that list is of now: our choice. Alone
      it has no word beside another entry, a known limit. Nor has one the person entered there, which is their own word.
      There only the last that a source says of the medicine counts as its stop, since each renewal leaves a stopped prescription behind.
      A source that also holds a record of it in use, whatever its day, or a later prescription that ran its course, has not stopped it
      (cascade:sourceSaysSince). FHIR R4 (https://hl7.org/fhir/R4/codesystem-medicationrequest-status.html) says of completed: "All
      actions that are implied by the prescription have occurred." So it was prescribed again after the stop, and that is no stop. Of two
      stops of one source the later has the word. The source is who lists the record, as for no-stop-date below, two organizations judged the
      same being one (M22). That this is so, and that the other source's list may still be right, is our choice and no standard's sentence: a hospital whose last word is a
      stop is marked, once. A record in use that its source has left out of its newer files still counts as in use here: a known limit.
      Within one entry too, a stop by another source takes nothing off the list in silence (cascade:stoppedByAnotherSource). One hospital's list of
      1 December has the medicine as taken, and another's of 10 December says that it was stopped. FHIR R4
      (https://hl7.org/fhir/R4/medicationstatement-definitions.html) says of a statement's status: "A code representing the patient or other
      source's judgment about the state of the medication used that this statement is about." So each is its own source's judgment. The later
      of two judgments by one source is its last word, and that the later of two sources' would undo the earlier no sentence says. The second
      hospital may be wrong, or may have stopped another course. So the two are both shown, the entry leans to the one that says it is taken,
      whichever is newer, and the person is asked, as they are where the two are two entries: our choice, and no source's word.
      It is so beside a report with a start and no stop too, and beside one that gives an end and no status while that use may run, but where that end had come by the
      day the other source said that it was stopped, or gives for the stop: by then both say that it was over.
      Only the last word of the source that has it counts. Where that source's own list says since that it was stopped, is on hold or that the
      course ran out, the two sources agree, and the medicine leaves the list with no word. So it does where the one source that has it stops it.
      A report completed is no such stop, whoever gives it: it is a course that ran out, and the newer of the two stands. FHIR R4 says of it "The medication is no longer being taken",
      so that it asks nothing is our choice. What the person entered as taken is a source of its own. A stop that gives a day before the
      other's list was said is over before it, as above, and has no word. One that gives no day has it, whichever is newer.
      A cancelled prescription is not marked: "The prescription has been withdrawn before any administrations have
      occurred". Nor is a completed one: "All actions that are implied by the prescription have occurred." Neither says
      anything against another one.
      What the person entered as stopped is their own word, and is not asked about, until a newer record of a document says that
      the medication is taken: then the entry's status is from that one, and only the person can say whether a doctor started it
      again or a list was never tidied. A list that says it is still taken is then no proof that the use went on, as it is beside
      a document's stop, so the word stands beside it. A prescription written after the stop is a new one, and beside what the
      person entered since, there is no word.
    - one-not-taken: a record of a medication is in use, the entry's status is from such a one (C6e), and a report says that it is
      not taken (cascade:besideNotTaken). FHIR R4 (https://hl7.org/fhir/R4/codesystem-medication-statement-status.html) says of
      not-taken: "The medication was not consumed by the patient". That halts no order and ends no use, so it has a word of its
      own and is no one-stopped: the person reads that a list says it is not taken, and not that it was stopped. Such a report is one of the class
      not-taken (L1). A prescription of that class was cancelled, and says nothing against another. Neither record says what
      the person takes now.
      The report may be in another entry whose current version shares an NDC or an RxNorm code, and mostly
      is: M26 keeps the matcher from joining the two. A record may state codes of more than one level, as FHIR R4 (https://hl7.org/fhir/R4/datatypes.html#CodeableConcept) says:
      "The concept may be coded multiple times in different code systems". Where each of the two has an RxNorm code that the other has not, a shared one that
      the product ingredients tables call an ingredient's is not
      enough: the two may be two strengths, and a list that says the 100 mg tablet is not taken says
      nothing of the 200 mg one. So they have no word and are not asked about together. Any other shared code counts, one of a
      product as one no table held knows, which is a choice. The word is on the entry with the record in use; the other reads not-taken.
      One that was over before any record in use of the entry began is not marked (cascade:overBefore): a list of April says
      nothing of a prescription written in June, or of a use that began or was reported since. It is over by the stop it gives,
      as FHIR R4 (https://hl7.org/fhir/R4/medicationstatement-definitions.html) says of its time: "The interval of time during
      which it is being asserted that the patient is/was/will be taking the medication (or was not taking, when the
      MedicationStatement.taken element is No)"; where it gives none, by the day it was asserted, the last day of
      a month or a year, else the day its record is ranked by (C2), as it was said no later; and where neither is known, never. A person's Before between the two is not read: what answers this is
      whether they take it. What the person entered as not taken is their own word, and is not asked about.
    - no-stop-date: a report of use gives a start and neither a stop nor a status that says whether it goes on, and no record
      of the entry says more (cascade:givesNoStopDate). HL7's C-CDA R2.1
      (https://hl7.org/cda/us/ccda/StructureDefinition-MedicationActivity.html): "Ongoing medications will not have a stop
      date (or will have a stop date with a suitable NULL value)." FHIR R4
      (https://hl7.org/fhir/R4/medicationstatement-definitions.html), of the time a medication was taken: "If the medication is
      still being taken at the time the statement is recorded, the "end" date will be omitted." Both say what a medication
      still taken looks like, and neither that all that look so are still taken. So the status is unknown and never active, the
      entry says no-stop-date beside it, and a list of what is taken now has it (cascade:listedAsTaken): the last is our
      choice. An active record of the entry says more, and then there is no such word. So does a source that says how long
      the course is, by the bounds or the count of each of its dosages: that one is not listed, nor asked about, even in the
      days it still runs, as a course of ten days begun yesterday: a known limit. The end of the use itself, where a report
      gives one, is read with the day the person looks (status-not-known below). A
      taper whose last step states no length goes on, and is listed. FHIR R4
      (https://hl7.org/fhir/R4/datatypes-definitions.html#Timing.repeat.bounds_x_): "Either a duration for the length of the
      timing schedule, a range of possible length, or outer bounds for start and/or end limits of the timing schedule." A
      point in time of use is no start. No age makes a report too old, since no standard gives a limit: an old course whose
      source gives no stop is listed, and the person is asked. A prescription with no status is not listed: it says what was
      asked for, and not that it is taken.

    - status-not-known: a report of use gives an end, and no status that says whether the medication is taken: none, or
      FHIR R4's unknown (https://hl7.org/fhir/R4/codesystem-medication-statement-status.html), "The state of the medication use
      is not currently known." (cascade:givesEndAndNoStatus). FHIR R4
      (https://hl7.org/fhir/R4/medicationstatement-definitions.html) says of the time it gives: "The interval of time during
      which it is being asserted that the patient is/was/will be taking the medication". So an end still to come does not say
      that the medication is over, as a hospital's list of an antibiotic that runs until next Friday. From its start until that day is past
      (cascade:mayRunDuring) a list of what is taken now has it (cascade:listedAsTakenDuring), with the word; before and after it has neither.
      A start that is missing, or after the end, keeps it off on no day. The status stays what it is, unknown mostly and never active. That it is listed is our choice, and no source's word.
      The day it is counted from is the day the person looks, in their own time zone, and not the day of an import. No
      derived value reads it: the two days are kept, and each read compares. So the medication comes to the list and leaves it by itself, and
      nothing asks for that. An end that gives a month or a year alone is its last day, a start its first, and of several reports each
      counts for its own time.
      An active record of the entry says more, and so does a report with a start and no stop: then there is no such word. A
      report that it ended, is on hold or is not taken stands against it as against any other report in use (one-stopped
      above): where that is the newer, and no stop by another source, the medication is not listed. A prescription stopped or on hold says nothing of use: the
      medication is listed with both words, and is asked about as one-stopped until that day is past. So is one beside a
      list, in the entry or another, that says it is not taken, as one-not-taken. Alone the word asks nothing, but an answer
      that the person stopped taking it takes the medication off the list, as below.
      A prescription with an end is not listed for it: it says what was asked for, and not that it is taken. Nor is a
      report meant for later, which says so itself.

    - still-active: one record of an allergy or a condition says that it is active, and another that it is over
      (cascade:besideOver). Of an allergy, over is resolved or inactive. FHIR R4 (https://hl7.org/fhir/R4/codesystem-allergyintolerance-clinical.html) says of active: "The
      subject is currently experiencing, or is at risk of, a reaction to the identified substance", of inactive: "The subject
      is no longer at risk of a reaction to the identified substance", and of resolved: "A reaction to the identified substance
      has been clinically reassessed by testing or re-exposure and is considered no longer to be present." The element is "The
      clinical status of the allergy or intolerance" as that record has it, and FHIR does not say that one record's ends
      another's. The status is the one C6 picks. That a list of active allergies has the entry whichever that is
      (cascade:listedAsActive) is our choice, and no source's word: to miss an allergy that is still there is the worse
      mistake.
      It is not said where the entry reads active by a record whose source said so on a later day than the other's said that it
      is over: nothing is hidden, and the later word is the one shown. Such a day is the one a document was made on or the
      record last changed on, by its source. Where either gives none, or both give the same, nothing settles which is newer: the
      allergy is listed, and the person is asked. The day a file was brought in is none, nor the day a server was asked.
      Where one record that is over is not settled so, the word and the question name every record of both sides, so that one
      answer stands for all. Nor does a later day settle any while the newest answer is that the allergy is no longer present:
      a hospital that says active again, and nothing new, does not take back what the person said of it, and one that does say
      something new is asked about.
      Each record speaks for itself, and two records of one hospital are read as two hospitals' are, since neither says that it
      replaces the other: a hospital ends an allergy by its own record of it turning resolved or inactive, and then no record
      says active, the entry is off the list and no word is said. Where one document calls one allergy both, both stand too.
      A record that also says no (M26: refuted, stated as absent, none known) says neither that the allergy is active nor that
      it is over. Nor does one with no clinical status. What the person entered gives an allergy no status (C6), but where they
      entered it as active that is one record that says so: beside another that is over the allergy is listed, with the word.
      Where theirs alone says it nothing is asked, since they have said it.
      A person's Before between the two records' states says which is the newer, and then that one stands, unmarked.

      A condition is read in the same way, and asks nothing: it stays among the current ones with the word, and the person
      overrules it by what they enter. FHIR R4 (https://hl7.org/fhir/R4/codesystem-condition-clinical.html) says of active: "The
      subject is currently experiencing the symptoms of the condition or there is evidence of the condition." Under it are
      recurrence, "a re-occurence or repeating of a previously resolved condition", and relapse, "a return of a condition, or
      signs and symptoms after a period of improvement or remission". Of inactive it says: "The subject is no longer
      experiencing the symptoms of the condition or there is no longer evidence of the condition." Under it are resolved, "there
      is a negligible perceived risk of the symptoms returning", and remission, "there is a risk of the symptoms returning". So
      a remission is not a resolution, and each record keeps its own status. But each of the three says "no longer experiencing
      the symptoms" where the other source says that the person has them, and that is what the word is about. Of the day a
      condition ended FHIR says (https://hl7.org/fhir/R4/condition-definitions.html#Condition.abatement_x_): "There is no explicit distinction between resolution and remission
      because in many cases the distinction is not clear." And: "If there is no abatement element, it is unknown whether the
      condition has resolved or entered remission; applications and users should generally assume that the condition is still
      valid."
      Three things differ from an allergy.
      A condition comes back, and two episodes are no disagreement: one that was over before another began is set aside (C6),
      and there is no word. Where either day is missing, or the two meet, nothing tells an active one apart. A record that
      states no status and no end, as a visit's diagnosis, is read as active beside one that is over where a day that would tell
      the two apart is missing: FHIR's "generally assume that the condition is still valid" above. Where it began by the day
      the other ended, the other says how it ended, and there is no word. The same source that says a condition is active and then that it is over has changed its mind: under
      one name that is the record's next state (C2), and under two the active one counts no more once a later document of that
      source says that it is over and gives no active one (cascade:endedSinceBySource). A change time shows no such thing: a
      server that changed one record still gives the other. Nor does a later document whose own resolved one is an episode
      before: where the active record gives no onset, and the end the other gives can be before a day on which the source still
      said active, that end says nothing of the illness it said was active then, and the condition is listed, with the word.
      Nor does one whose name states the other side (C6): the condition reads active, with the word where that
      source, or another, said that the other is over on no earlier day, or on a day no one knows.
      And what the person entered of their own condition may be its status (C6). Where that is active, it is shown as they said
      it, with no word. Where a source's later word makes the entry read over, theirs is a record that says active as any
      other: the condition stays listed, with the word. What they entered as over answers each record whose state the pod held
      when they said it (cascade:enteredAsOver): they had it before them, so the condition is over, with no word, until a source
      says something new. A source that calls it over after that, and then active again, has said something new, be it in the words
      it used before: the condition is listed, with the word. A state the pod had when they spoke, from a document of the same day
      or with the same source change time, is not new: the files they had before them, prepared and brought in again, change nothing. Theirs does not answer one that came in since, whatever its day, since they have said nothing of that:
      the condition is listed, with the word, and once they enter it again the word is gone. An entry put in with the day it was
      said (D1a) answers a record only as such an answer on an allergy does: one held in one state alone, of a day no later than
      the one they spoke on. That the rest is listed is our choice, no source's word: to hide an illness that is still there is
      the worse mistake.
      Where another hospital gives an old "active" again after that, in a document made later, C6 takes the newer document's
      word, as of any state a document confirms: the condition reads active, unmarked. No source says that it only repeats
      another's, so the list has it, which is the safer reading.

    - same-number-plan: a vaccination, a procedure or a visit that its source says was done, and whose number the same source
      gave to a plan no older than that, to do it or not to (cascade:numberAlsoNamesAPlan, C2, step 2c). The entry reads
      by the status of what was done or begun. The word says that another may be still to come. It asks nothing, and the review does not list it: neither answer would change
      what was done. Where the plan is the older, it was carried out, and there is no word.

    What these records give, where the first is of June and the other is earlier, of the same day and later. One that is in
    use and asked about says so; a pharmacy fill is of another kind, so an entry of its own (M3), gives this one nothing and is never marked:

      | the one                            | the other                     | status  | taken now | word, when the other is not earlier |
      | prescription active                | prescription stopped, on hold | active  | yes       | one-stopped                         |
      | prescription active                | prescription cancelled, completed, unknown, draft | active | yes | none                     |
      | prescription active                | report active, or no stop     | active  | yes       | none                                |
      | prescription active                | report that it ended          | active  | yes       | one-stopped                         |
      | prescription active                | report on hold                | active  | yes       | one-stopped, earlier too            |
      | prescription active                | report not taken              | active  | yes       | one-not-taken                       |
      | report active                      | prescription stopped, on hold | active  | yes       | one-stopped                         |
      | report active                      | prescription cancelled, completed, unknown | active | yes | none                            |
      | report active                      | report completed, or of the same source that it ended | active; stopped when that is the newer and it ended no earlier than the report was given | yes; no | one-stopped, and none when it ended before; none |
      | report active                      | report of another source that it was stopped | active | yes | one-stopped, and none when it ended before |
      | report active                      | report on hold                | active; paused when that is the newer and of the same source | yes; no | one-stopped, earlier too; none |
      | report active                      | report not taken              | active  | yes       | one-not-taken                       |
      | report with a start and no stop    | prescription stopped, on hold | unknown | yes       | no-stop-date, one-stopped           |
      | report with a start and no stop    | prescription cancelled, completed, unknown | unknown | yes | no-stop-date, earlier too      |
      | report with a start and no stop    | another such report, or alone | unknown | yes       | no-stop-date, earlier too           |
      | report with a start and no stop    | report completed, or of the same source that it ended | unknown; stopped when that is the newer and it ended no earlier than the report was given | yes; no | no-stop-date, one-stopped; none |
      | report with a start and no stop    | report of another source that it was stopped or is on hold | unknown | yes | no-stop-date, one-stopped |
      | report with a start and no stop    | report not taken              | unknown | yes       | no-stop-date, one-not-taken         |
      | report with no status, and an end to come | prescription stopped, on hold | unknown; stopped or paused when that is the newer | from start to end | status-not-known, one-stopped |
      | report with no status, and an end to come | prescription cancelled, completed, unknown, or alone | unknown | from start to end | status-not-known, earlier too |
      | report with no status, and an end to come | report completed, or of the same source that it ended | unknown; stopped when that is the newer and it ended no earlier than the report was given | from start to end; no | status-not-known, one-stopped; none |
      | report with no status, and an end to come | report of another source that it was stopped or is on hold | stopped or paused when that is the newer | from start to end | status-not-known, one-stopped |
      | report with no status, and an end to come | report not taken       | unknown | from start to end | status-not-known, one-not-taken |

    A word about a medication that is listed on some days alone is said, and asked about, only on those.

    one-stopped, one-not-taken and no-stop-date ask whether the person takes the medication. So what answers them is a Taking, a
    StoppedTaking or a NotSureIfTaking (writes.feature, D4), and no Acknowledged. They ask once: a medication is asked about
    until one such answer settles the question (cascade:settlesQuestion).
    The question is "do you take this medicine?", and one item asks it of a medicine, whatever number of entries hold it: a
    prescription and another source's list often are two, and one list that says it is not taken, or one record that it was stopped, stands beside both by its
    code. So the entries that such records join, directly or through others, are asked about together (cascade:askedAboutWith),
    and the item names the records of each. Two entries of one code with no such record are asked about and answered one by one.
    An answer stands for a record it names as it was shown it: its current revision came from a document the answer was shown from
    (N16, cascade:answersUseOf). It stands too while the source only says the same again (cascade:answersRepeatOf), under the
    same name on a later day or under a new one that came since, as a hospital's next document may give a medicine.
    Everything else is news, and is asked about: a wrong guess could hide a medicine that is taken, and to ask once too often is
    the cheaper mistake. A state is the same again (cascade:repeatsUseOf) only where it states all that the one the person was
    shown states, and nothing else (cascade:statesAsCompared): the medicine itself, its codes, strength, dates, status, dosages,
    supply, refills, reasons and notes. Left out is what says only when or in which document it was said: the day it was asserted,
    and ids. FHIR R4 (https://hl7.org/fhir/R4/medicationstatement.html) says of a statement's status: "The status is only
    representative at the point when it was asserted." That says when a status holds, and not that the same start is one unbroken
    use; to read it as one is our choice. Left out of a name, dosage instructions, a reason or a note is also how it was written:
    letter case, runs of spaces and closing punctuation.
    A source that says something else ends it, for good: one that says a medicine was stopped, or gives another dose, and then what
    it said before, is asked about. So is one whose states nothing puts in order. What is known to be older than the state the
    person was shown is no news. What comes again is measured by what its source had said of it by then (cascade:bringsNews), and there is this
    one rule for an exact repeat. It is one with no date too: a report that it is taken that gives no start, or a prescription that
    states no written day, may be of a use begun again or a new one, and its source does not say so. It states the same again, word for word, and a question that
    comes back at every import is soon answered without reading. So it is settled by the answer, which is our choice, and the
    entry keeps its word, so nothing is hidden in silence. A date where there was none is news, and so is the first such record of another source.
    An answer put into this pod after it was said (D1a) was given elsewhere, and a file this pod holds may say something they had not
    seen. So it stands for a record it names only where this pod holds that record in one state alone, and that state has a day no
    later than the day they spoke: the source change time a document gives, else the document's own by C2, and never an
    import's start. Of two states no one knows which they had seen, whatever the days. Nor does it stand for any while there is
    another answer over the entry that was said on a day no one knows, and that says other than it does: that may be the newer. One
    said on a day no one knows stands for none. And such an answer stands for no repeat: when a source gives the medicine again in
    this pod, the person is asked here once. That the question is then asked, and the medication stays listed, is
    this rule's choice: to miss one that is taken is the worse mistake.
    tests/fixtures/answers-on-a-medicine-put-back-into-a-new-pod shows each.
    A later record that says what the person said is no news either: after "stopped taking" one that says it was stopped or is not
    taken, and after "taking" one in use. It is so only of the newest answer over the medicine, and takes no other record with it.
    An answer settles the question when every record that leaves it open in one of its entries is one it stands for or that agrees with
    it, and each of the others, the list among them, is too. An answer over one entry settles it for all, though the app that took it
    knew of no other, while no source has said anything new since of the medicines it asks about: it is then the question that was answered,
    and the same files again, however often, ask nothing more.
    One that a list joins to it later was not asked about: a prescription written after the day a list was of, which the list
    reaches only as it is given again on a later day, stays on the list until the person is asked. That is once: their next answer covers it.
    A course that came since is not what the person said they stopped. So a report that gives an end and no status, and that no answer covers,
    opens the question again while it may run (cascade:reopenedDuring), in every shape: also where another record of the entry is in use, or
    another list says that it is not taken. Until its end is past the medication is listed, and the person is asked once. After it the answer
    holds again and nothing is asked, so a clinic that gives a new end each month asks of none that is past. An answer covers such
    a report as it does any other, as above, and a "taking" that is the newest covers each.
    An older "stopped taking" settles nothing over a newer "taking" or "not sure". The newer one may be over a row that has since left the
    question, as its source now says that the use ended, or withdrew the record. So where a list says that the medicine is not taken, or a record in another entry that it was stopped,
    and the newest answer over the question is "stopped taking", a later "taking" or "not sure" over a medicine of the same RxNorm code
    or NDC keeps the question open: the medication stays listed, and the person is asked once more.
    A list in use that is given again on a later day puts an older stop or "not taken" behind it, and the word would go with
    the question. Where the person had answered that they stopped taking it, and the list says only what it said then, the word
    stays (cascade:stillAgainst), and the answer with it: the medication does not come back to what is taken with nothing new said.
    Where the answer does not stand for that list, as it said something else between, the word stays and the person is asked.
    A question with several of these words is asked once: as
    one-stopped, naming the records of one-not-taken too, else as one-not-taken, about the entry of the least name that has that word.

    still-active asks nothing of a condition, and of an allergy it asks whether it is still there, and is answered in the same way by a StillPresent, a NoLongerPresent
    or a NotSureIfPresent (cascade:answersPresenceOf). The newest answer is the one read, and it answers while it stands for
    every record that says other than the person does: a NoLongerPresent for each that is active, a StillPresent for each that
    is over, a NotSureIfPresent for both. A record that agrees with the person is no news, and neither is a repeat. A
    record under a new name says the same again when the same source lists it with the same statuses, criticality, severity,
    dates and reactions (cascade:saysSameOfAllergyAs). While a NoLongerPresent answers, the allergy is off the list of active ones;
    once it does not, as when a further record says active or one that does says something new, the allergy is listed again, with
    the word, and asked about. After the other two it stays on the list. Each allergy is asked about on its own. One with no
    such word is listed by its status alone, whatever the person answers, as its sources leave nothing open.
    An answer put into this pod after it was said (D1a) stands for a record only as such a one on a medication does, and it
    answers only while it stands also for each record of either side that it names. So an old NoLongerPresent hides no state of an
    allergy that the person may not have seen: the allergy is listed and has the word, and the person is asked. Once they answer
    in this pod, that answer is the one read.
    That is this rule's choice: to hide an allergy that is still there is the worse mistake.

    one-stopped and one-not-taken are an item for each such question. no-stop-date is one item for each source's list, as one
    question covers it: "This list gives no stop date for 14 medicines. Which do you still take?" The item is about the source
    (cascade:listedBy): the custodian of the document, else its server, else the document itself, and of a medicine the person
    entered its entry. It names the reports of each entry not answered yet, and leaves with the last. Each medicine is answered
    by a judgment of its own, given one at a time or all at once. An entry two sources list is asked about once, under the
    source of the least name. Two organization records judged the same are two sources here: a known limit.

    No answer changes the status (L3), and the word stays on the entry. A medication with any of the three, or with status-not-known, leaves the list of what is
    taken now, in each of its entries, when the newest answer over any of them is that the person stopped taking it and it
    settles the question, and comes back once a source says something new, or while another course may run. One that its sources plainly give as active, with
    none of them, stays listed (L3).

    A person's Different between the two takes nothing off a do-not-take of a medication: the medicine is the same by its code. Of a says-no of two entries it
    ends the word and the question: what one record rules out is then not what the other states, nor what another of that one's entry does. One said before this pod held what
    a source says now (N16) ends neither. The person answers a
    do-not-take and a says-no with an Acknowledged of that word (writes.feature, D4). It leaves the review, and the entry still says the word. It is listed again once an
    Acknowledged no longer covers it: a record on either side is not among its members, or the document a member's current
    revision came from is not among those the Acknowledged was shown from (N16), as when that record changed. A record the
    person entered has no document, so a change of it alone does not list the item again: a known limit.

    tests/test_entry_disagreements.py, tests/test_one_says_no.py, tests/test_medicines_not_settled.py and tests/test_allergies_called_over.py show each case in every order of import.

    Example: a request not to take amlodipine and a prescription of it are two entries, and the prescription's item in the review names both
      Given a new pod for Gus on 2026-12-01 at 09:00
      And the pod is opened with the tables "app-drug-products" on 2026-12-01 at 09:01
      And Gus enters "amlodipine-not-to-be-taken-in-november" on 2026-12-02 at 09:00
      And Gus enters "amlodipine-once-a-day-in-june" on 2026-12-03 at 09:00
      When the matcher runs on the records of that entry on 2026-12-03 at 09:05
      Then these entries have these statuses:
        | record                                                  | status      |
        | medication RxNorm 197361 "amlodipine 5 MG, June"        | active      |
        | medication RxNorm 197361 "amlodipine 5 MG, do not take" | do-not-take |
      And the review lists:
        | needs       | records                                                                                                   |
        | do-not-take | medication RxNorm 197361 "amlodipine 5 MG, June", medication RxNorm 197361 "amlodipine 5 MG, do not take" |

    Example: an allergy one hospital rules out is active by another's file that came in later, and the review names both
      Given a new pod for Dev on 2026-04-01 at 09:00
      And the export "negatives-export-ruled-out" is imported on 2026-04-03 at 09:00
      And Dev files the judgment "about-the-hospital" on 2026-04-03 at 09:01
      And the matcher runs on the records of that import on 2026-04-03 at 09:05 (match-ruled-out)
      And the export "negatives-export" is imported on 2026-04-04 at 09:00
      When the matcher runs on the records of that import on 2026-04-04 at 09:05 (match-active)
      Then these entries have these statuses:
        | record                                             | status  |
        | allergy RxNorm 10180 "Sulfamethoxazole"            | active  |
        | allergy RxNorm 10180 "Sulfamethoxazole, ruled out" | refuted |
      And the review lists:
        | needs   | records                                                                                     |
        | says-no | allergy RxNorm 10180 "Sulfamethoxazole", allergy RxNorm 10180 "Sulfamethoxazole, ruled out" |

  Rule: C6i. A result's entry shows the flags of the value it shows, and says when another record gives another value
    cascade-runtime-js#1564. FHIR R4 (https://hl7.org/fhir/R4/observation-definitions.html#Observation.interpretation) calls
    an interpretation "A categorical assessment of an observation value", and says the same of a component's. So a flag goes
    with its own record's value, and a 7.1 never reads as normal because another record flagged its 4.1 so. The entry shows
    the flags of each member that states the value shown (cascade:showsFlag).

    No standard says which value the flag of a record with no value is of, so what is done with it is a choice, and the safer
    one is taken. Where the entry shows no value, every such flag is shown. Beside another member's value, one that
    cascade:ResultFlagMeanings gives a meaning other than normal is shown, since to drop it would hide a warning; N is not, since
    a 7.1 would read as normal by it; and any other, as POS, is said by flag-not-shown.

    FHIR R4 (https://hl7.org/fhir/R4/observation-definitions.html#Observation.component.interpretation) gives a component an
    interpretation of its own, so the flag of a blood pressure's systolic is of that number and never of the whole. The entry
    gives each component of those same members that has a flag (cascade:showsFlaggedComponent), with its code, its own number
    and its flags, so a 210 over 80 whose clinic called the 210 critical says "systolic 210: critical high". Every flag but N
    is given, POS too, since it stands beside the component it is of; of a component with no number, the flag alone is. A
    component that several of the members flag alike, with one value, is given once.

    A flag left out must still reach the person, and so must the number it is of. So the row says, in its disagreements
    (C6h), what another member gives:
    - different-result-values: a value that differs from the one shown;
    - different-result-units: a number in another unit, where no value is found to differ;
    - critical-value-not-shown, beside either of these or alone: a value that is not the one shown, flagged AA, HH or LL. HL7's
      ObservationInterpretation names these critical abnormal, critical high and critical low, and has the last two under the
      first. Of HH it says (https://terminology.hl7.org/CodeSystem-v3-ObservationInterpretation.html) "above a reference level at which immediate
      action should be considered for patient safety";
    - flag-not-shown: a value that no rule can compare with the one shown, as two answers in different words, with a flag that
      is neither N nor critical and that the record shown does not state; or no value, and a flag as above;
    - flag-words-not-shown, beside any of these or alone: a value that is not the one shown, or none, and words for its flag that
      the record shown does not give.
    The last three hold also where the entry shows no value because the member that decides says that there is none (C6g).

    A source may give a flag in words with no code, as "Critical high" beside a 7.1. FHIR R4
    (https://hl7.org/fhir/R4/datatypes.html#CodeableConcept) says "A free text only representation of the concept without any
    coding elements is permitted if there is no appropriate code and only free text is available", and that the text "most
    closely represents the intended meaning of the user or concept". So the entry shows the words as the source wrote them
    (cascade:showsFlagWords), with their own record's value as it shows a flag, and never reads them as a code. "Very often the
    text is the same as a display of one of the codings", and words that only repeat a code of their version, or the name HL7
    gives it, are left out (cascade:flagWords). Of a record with no value, no rule can tell whether the words mean normal, so
    beside another's value they are not shown, and flag-words-not-shown says that there are some. The words of a component are
    with the component, in its record.

    Two values are compared as the matcher compares them (matcher.feature, M21): 7.1 and 7.10 are one value, mmol/l is mmol/L,
    and 190 mg/dL beside 10.5 mmol/L is a number in two units, which no rule converts. Two texts are one value when only letter
    case and spaces differ, and otherwise are not compared. A blood pressure is compared by its components, each with the one of
    the same code. The row and the review can still say different things. The matcher compares no components, so two blood
    pressures that differ have the word on the row and no item in the review. And the row sets each record beside the one it
    shows, while the review compares every two results of one instant: of three records, also the two that are not shown.

    Of a record that was cancelled and holds a value, critical-value-not-shown and flag-words-not-shown alone are said, also where it is the lead and the
    entry shows no value because of it. FHIR R4 (https://hl7.org/fhir/R4/codesystem-observation-status.html) says of cancelled "The
    observation is unavailable because the measurement was not started or not completed (also sometimes called "aborted")." It
    does not say what a value such a record holds means, and a person should know that its source called it critical. Of
    entered-in-error it says "The observation has been withdrawn following previous final release", and nothing is said of such a
    record, nor of one stated as not observed, of which says-no says what it says. Nor of one that the record shown corrects: the two have one business identifier and code within one
    organization (M22), and the one shown says that it was corrected or amended. Where it is the other that says so, or both, the row
    does say it: the number shown may then be the one that was wrong. The review leaves both cases out.

    The review has no item of these words. What it asks of two results is the matcher's finding of them, of the kind
    different-result-values or different-result-units, which a person answers; the row says the words after that too.

    No example here shows this rule: no scripted input joins two results that differ. tests/test_results_that_differ.py shows
    each case in every order of import.

  Rule: C7. A person's ClockDiscounted ranks every sighting whose time its act's clock gave as carrying no time
    A cascade:Judgment with the verdict cascade:ClockDiscounted, by a
    person, whose one member is an act, says the times its writer's clock gave are known wrong, usually in answer to a
    finding that the clock was behind (A19). It carries no offset. While it stands, the ladder ranks as carrying no time
    each sighting in the act whose time is the writer's own clock: the start of the act (cascade:ObservedFromImportStarted,
    cascade:ObservedFromEntrySessionStarted, cascade:ObservedFromConnectStarted), and when a live pull retrieved the record
    (cascade:ObservedFromRetrieved). A date the source gave, the document's or the record's, keeps its time. Where the
    record has such a date, the discounted sighting gives way to it (step 4), but for what the person entered: an older
    document must not beat what they typed because their device's clock was wrong. A revision all of whose sightings
    are discounted stands at step 6 beside the greatest time, so a pick between them falls to the least version IRI, and
    the review lists it with "no basis"; the lead and the members an entry takes its status and dates from are ranked the same way. A pick ancestry orders is untouched, ancestry being no clock.
    Nothing is rewritten, and retracting the judgment restores the ranking. It is not Erroneous over the act: the
    content is sound, only its clock is not. The review page lists a finding that a writer's clock was behind with each
    revision it names until the person acknowledges it, with an acknowledgement of that kind naming the act that
    generated the revision, or discounts the act, and a finding that a source reported
    older states with each record that went back, until the person acknowledges it, with an acknowledgement of that
    kind naming the record, the document of its older state and the document of every state of it the finding says the
    source contradicted, or files a Before between a
    record's older revision and one the finding names it contradicts (A18). One
    person's acknowledgement naming some of those documents and another's naming the rest do not add up: the record
    stays listed, since neither saw the whole.

    No example here shows this rule; A19 shows a discount answering a finding. The fixtures
    tests/fixtures/an-act-whose-clock-is-discounted, a-clock-found-behind and a-source-that-went-back show the rest.

  Rule: C8. An act works out again only what it reached, and the derived state it leaves is that of the whole pod
    After an act, the derived state is the one working out the whole pod gives. A runtime need work out again only the
    records the act wrote a revision of and those its judgments, retractions, assertions and findings reach through
    what each names, retracts, replaces, asserts or targets: a revision's record, each record an act a judgment names
    revised, and each record one of whose versions names what a judgment names, as an About's profile; closed over
    every record currently the same as one, before the act or by a judgment it wrote, each a version of one names or
    whose version names one, each with one's source record id once two servers are judged the same, and each member of a
    matcher Same over an older table version with one among its members, which M7 joins by their current versions. An
    act that changes the current version of a reference series the pod described before, a migration of the rule list
    versions (N15), an open, which gives the pod the tables it is read with, and a change to the trusted makers change
    what every record's judgments count, and are worked out whole; a runtime may work out any step whole. The derived
    state is the runtime's own, kept beside the pod and never written into it: a step writes the type index and the
    manifest, and nothing it works out (A15). A runtime that opens a pod again may take the derived state it kept
    instead of working it out only when what it kept names the pod as it stands; otherwise it works it out again. The
    manifest's build activity used the writer's last snapshot (prov:used), and the manifest is written after the files
    it describes.

    No example shows this rule: an example reads a dataset built whole from the files its story wrote, so a build in
    part and a build whole give it the same rows. Each runtime tests it itself, replaying every kit and building the
    pod both ways after each step, and opening a pod again: a build read back answers as a build whole does, and a
    change to anything it read builds it again.

  Rule: C9. A condition or an allergy its source says no to is an entry that reads refuted or stated-absent
    cascade-vocabulary#333. A record that says no is a claim its source made, so it is kept with its status and never
    dropped (PRINCIPLES.md 4: "Where two sources disagree, both stay"). FHIR R4 sends one with the verification status
    refuted, and C-CDA R2.1 as a negated observation: "The negationInd is used to indicate the absence of the condition
    in observation/value." A condition or an allergy whose current version has the
    verification status refuted, or states cascade:statedAbsent true (its source says it is not there, which is not
    that it was disproven), is not left out (queries/derivations/excluded-at-source.rq): it is joined to the records
    it is judged the same as, by the matcher only to other negatives (matcher.feature, M26), and makes an entry. One
    entered in error is still left out. The entry takes its
    clinical status, verification status and abatement date from the member it takes its status from, as every status is
    taken (queries/derivations/status-member-candidates.rq), and a verification status refuted, or cascade:statedAbsent true,
    states a status by itself, so a record that states no clinical status can be that member. The entry's status reads
    "refuted" when that member's verification status is refuted and "stated-absent" when it states
    cascade:statedAbsent true, whatever its clinical status: never resolved, never active (queries/reads/entries.rq).
    The two are one group of a condition's statuses, says-no (cascade:ConditionStatusGroups). Each member keeps its own
    verification and clinical status on its current version, so the status of a member the entry did not take is still
    there to show.

    No example here shows this rule: no scripted input holds a refuted condition. The fixtures
    tests/fixtures/conditions-ruled-out-at-source and left-out-at-source show it, and M26's example a refuted allergy's
    entry.

  Rule: C10. A lab result's test key is its LOINC code, else its smallest other code, else its name made plain
    cascade-vocabulary#768; cascade-runtime-js#1445. Which results are one test is the vocabulary's to say, so an app
    holds no rule of its own. The key is a text, the first of these that holds, read from the lead member's current
    version: its LOINC code, bare (`2093-3`), the smallest by string order if it states several; else
    `<system IRI>|<code>` of the smallest, by string order of those whole texts, of the other codes it states, the system IRI being the code system's own (SNOMED CT: `http://snomed.info/sct`); else
    `name:` and its name made plain: Unicode NFC, Unicode lower-cased, trimmed, each run of spaces made one, then every
    trailing space and every trailing one of these six characters, `.` `,` `:` `;` `!` `?`, taken off, once, from the
    end; no other character is taken off (brackets, quotes, `%`, `#`, `*`, `/` and dashes stay). A result with none of
    these, no code and no name left, has no key and its row leaves `test` out. Two results of one key are one test,
    whoever sent them. Two different LOINC codes are two tests: never merged by a guess of their names. `entries` takes
    the key as `test` and matches it exactly, as a text. A relation the vocabulary holds between codes can widen the
    key later, and so what a `test` matches, without an app changing (api/entries.schema.json, the `test` of a
    lab-result row).

    The key of a result whose lead states, for example:
      two LOINC codes, 2093-3 and 2085-9:                            2085-9
      a LOINC code, 2093-3, and a local code, CHOL, of http://example.org/local:   2093-3
      two local codes, http://example.org/local CHOL and http://example.org/local ALT:   http://example.org/local|ALT
      no code and the name "  Total  Cholesterol: ":                 name:total cholesterol
      no code and the name "Glucose (mg/dL).":                       name:glucose (mg/dl)
      no code and the name 'Glucose "fasting".':                    name:glucose "fasting"
      no code and the names "Neutrophils %" and "Neutrophils #":   name:neutrophils % and name:neutrophils #, two tests
      no code and the name "HbA1c -":                               name:hba1c -
      a SNOMED CT code 166842003 and no LOINC code:                  http://snomed.info/sct|166842003
      no code and no name:                                          none, the row has no `test`

    No example here shows this rule: no step reads the entries of a kind by a field. The runtime tests it on its own
    pods: two results of one code from two sources page as one series, two codes stay two.

  Rule: C11. Whether a result is a laboratory's is answered when it is read: by its source, else by its code's class, else it is unknown
    A source that says laboratory gives a cascade:LaboratoryTestResult, or an observation whose
    cascade:observationCategory says so. One that gives no category, as C-CDA's Result Observation may, which "represents
    the results of a laboratory, radiology, or other study performed on a patient", gives a cascade:Observation, and its
    code's class can say what it is: C-CDA on FHIR (CF-results) reads LOINC's CLASSTYPE as
    "1=Laboratory class (laboratory); 2=Clinical class (clinical-test); 3=Claims attachments (not mapped); 4=Surveys
    (survey)". The `laboratory` of a lab result or an observation is the first of these that holds, read from its
    current version, with the version of the table it was read from:
    - stated, of a lab result, and of an observation with a cascade:observationCategory that says laboratory: the
      laboratory of HL7's observation-category system, or v2-0074's LAB;
    - no, of an observation with a category of HL7's observation-category system other than laboratory: its source put
      it elsewhere;
    - by-table, of an observation one of whose cascade:testCode has a class in the current version of a
      cascade:CodeClasses table that says laboratory, LOINC's class 1;
    - no, with the table, of one whose codes the table classes and none as laboratory;
    - unknown, of any other: no table, a code no table lists, or no LOINC code.
    A category of any other system, a hospital's own code, says nothing here, so its observation is answered by its code.
    One result can come from one document as a lab result and from the next as an observation, since its name is made of
    its identifiers and not of its class. It is then a cascade:LaboratoryTestResult wherever one class is asked for, its
    short reference included, in whatever order the documents came; and its answer is its current version's category
    where that has one of the two kinds above, else stated, since a source of it says laboratory.
    The matcher compares an observation by the same test (matcher.feature, M3): one answered `no` by category is compared
    with nothing.
    An entry's is stated when any member's is, else by-table when any member's is, else unknown when any member's is,
    else no. Entries of `lab-result` are those whose answer is not no, so a result nobody has classified is listed with
    the lab results, with that answer, and never dropped; entries of `observation` are those whose answer is no or
    unknown (api/entries.schema.json), so every entry is in one of the two lists at least. A pod with no such table answers stated, no by category, or
    unknown.

    The answer is never written: the record stays the class its source made it, its short reference with it
    (short-references.feature, R2), and a new table changes the answer and no record.

    No example here shows this rule: no step reads the entries of a kind by a field. The runtime tests it on its own
    pods, a result of each answer.
