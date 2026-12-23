Feature: Currency
  Which revision of a record is current, and which member of an entry leads it: derived, never stored, by the ladder
  over the two clocks each revision carries, the source's change time and when the source was observed, and the person's
  Befores and Erroneous judgments.

  Each pod starts empty, at https://pod.example/, with Ada as its subject (scripted-input/people.ttl). Ada imports
  Apple Health exports of four allergies, each stamped by its source (pav:lastUpdateOn): first-export, all stamped
  1 December 2025; new-content, the peanut allergy inactive, stamped 5 January; stale-copy, exported on 8 January, a
  copy of the peanut allergy active as its source stamped it on 4 January: an older state, observed later.

  Rule: C1. A revision carries when its source was observed saying its state
    Its cascade:observedAsOf is the first there is of its document's
    cascade:answeredAsOf, the document's pav:retrievedOn, the source's own change time it carries as pav:lastUpdateOn,
    and the start of the act that generated it; for an entry, the session's start. It is one of the revision's own
    triples (N4), beside prov:generatedAtTime, when the pod wrote it.

    Example: the peanut allergy's revision was observed when its export's document was retrieved
      Given a new pod for Ada on 2026-01-01 at 09:00
      When the export "first-export" is imported on 2026-01-02 at 10:00
      When the query is:
        """
        SELECT ?retrieved ?observed WHERE {
          ?revision cascade:revisionOf ?record ; cascade:observedAsOf ?observed ; prov:wasDerivedFrom ?document .
          ?document pav:retrievedOn ?retrieved .
          FILTER (?record = <urn:uuid:beaefb13-def8-8f7f-882d-eff4a1ee11d9>)
        }
        """
      Then it answers:
        | retrieved                            | observed                             |
        | "2026-01-02T10:00:00Z"^^xsd:dateTime | "2026-01-02T10:00:00Z"^^xsd:dateTime |

  Rule: C2. A record's current revision is the ladder's pick
    Of the record's revisions, whatever revises what: remove each holding a state an Erroneous names; remove each a Before places before another still present,
    unless Befores form a cycle (C4); keep those at the latest source change time with those carrying none; of those,
    the greatest cascade:observedAsOf, but between two imports from documents reached by one path, the one whose act's
    snapshot descends from the other's; then the least IRI. queries/derivations/current-revisions.rq and the
    derivations before it derive it, and a record's current version is its current revision's. A record with nothing
    left has no current state and is in no entry.

    A person's judgment names a state, never a revision: a state is a record and the kept document that gave it, and it
    is held by every revision of that record at the version the document states for it (cascade:statesVersion, A11),
    whichever import wrote the revision. A revision's name holds its import's random name and changes in a rebuild, and a
    document's never does, so the judgment means the same after a rebuild, in whatever order the documents are kept, and
    after a rule names the version again. An Erroneous names records, kept documents and states (cascade:judgedState,
    each the judgment's node, N16). A record it names and names no state of is left out (JudgedErroneous). A state it
    names is passed over wherever it is held, so the same state arriving again in another document changes nothing, and
    a later state of the record, which no document it names states, is current. A document it names leaves out each
    record whose current version that document states and no document it does not name states (DocumentJudgedErroneous,
    queries/derivations/excluded-with-their-document.rq), so a record it left out comes back when another document
    states that version again.

    What an Erroneous over a state was shown is fixed when it is filed: every kept document that then states a version
    of the state's record (N16). The review lists a person's Erroneous over a state while another kept document, one it
    was not shown, states the same version of that record, naming the record and that document
    (again-says-marked-wrong); the state stays passed over. It lists one over a document while another kept document
    states a version it states for a record, naming the record and that document; the record is back while that
    document states its current version. Either is listed until a person's counting Erroneous names that other
    document, or that record's state in it; nothing else answers it, since the record shows its state either way. The
    review lists an Erroneous over a state while the record's current version is one that no document the Erroneous
    was shown or names states (changed-since-marked-wrong), naming the record, until that person's counting Agreed over
    the record, shown a document stating its current version, answers it; so only a document kept after the judgment
    lists it, and a current version only a hand edit wrote, which no document states, never does.
    tests/fixtures/a-state-judged-erroneous-stays-covered-when-repeated,
    a-state-judged-erroneous-stays-covered-through-a-rebuild-in-the-other-order,
    a-state-judged-erroneous-stays-covered-when-its-versions-are-named-again, a-state-marked-wrong-in-six-downloads,
    a-state-judged-erroneous-is-never-current, a-document-judged-erroneous and
    a-later-state-of-a-record-marked-wrong-shows show them.

    Example: a copy of an older state, observed later, does not undo the newer one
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

    Example: a state Ada marked wrong arrives again in another export, and stays passed over
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And Ada files the judgment "first-export-peanut-is-wrong" on 2026-01-03 at 09:00
      When the export "current-version-again" is imported on 2026-01-05 at 10:00
      Then these records are in no entry, for these reasons:
        | record           | reason              | because                                         |
        | allergy "Peanut" | judged erroneous    | <urn:uuid:9c4f2a61-7d3e-4b85-a0c9-2e6f8b1d5a37> |
        | allergy "Peanut" | it names no patient |                                                 |
      And the review lists:
        | needs                   | records                                                                                                       |
        | again-says-marked-wrong | allergy "Peanut", the document "current-version-again/apple_health_export/clinical-records/AllergyIntolerance-peanut.json" |

    Example: a later state of a record Ada marked wrong is current, and the review asks about it
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And Ada files the judgment "first-export-peanut-is-wrong" on 2026-01-03 at 09:00
      When the export "new-content" is imported on 2026-01-06 at 10:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 2     |
      And the review lists:
        | needs                     | records          |
        | changed-since-marked-wrong | allergy "Peanut" |

    Example: Ada marks the later export's state wrong, the record falls back to the earlier one, and the review asks nothing
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When Ada files the judgment "new-content-peanut-is-wrong" on 2026-01-07 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |
      And the review lists no "changed-since-marked-wrong"
      And the review lists no "again-says-marked-wrong"

  Rule: C3. A person's Before outranks every clock
    A cascade:Judgment with the verdict cascade:Before, by a person, names two states, of one record or of two records a
    Same joins, each a record and the kept document that gave it: the one it places first as cascade:earlierState and the
    other as cascade:laterState, each a node of the judgment (N16), and their records as its members. Each revision at the
    version the earlier state's document states for its record is placed before each at the later state's, two different
    versions. The ladder removes the earlier before the clocks rank, so they cannot re-admit it. A Before between two
    documents that state one version of the record places nothing.

    A state resolves to a version, so a revision a later document writes at the earlier state's version, its source
    having gone back to it (A7), is placed before the later state too, and the record stays at the later state. The
    review lists the Before while a kept document it was not shown (N16) states the version its earlier state's
    document states for the record (again-says-placed-earlier), naming the record and that document, until a person's
    counting Before names that record's state in that document. tests/fixtures/a-state-placed-earlier-given-again shows
    it.

    Example: Ada places the newer state before the older, and the older is current
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      When Ada files the judgment "new-content-before-first-export" on 2026-01-10 at 09:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 1     |

    Example: a state Ada placed earlier is given again, the record stays at the later one, and the review asks about it
      Given a new pod for Ada on 2026-01-01 at 09:00
      And the export "first-export" is imported on 2026-01-02 at 10:00
      And the export "new-content" is imported on 2026-01-06 at 10:00
      And Ada files the judgment "first-export-before-new-content" on 2026-01-11 at 09:00
      When the export "change-undone" is imported on 2026-01-12 at 10:00
      Then these records have:
        | record           | field   | value |
        | allergy "Peanut" | version | 2     |
      And the review lists:
        | needs                     | records                                                                                                  |
        | again-says-placed-earlier | allergy "Peanut", the document "change-undone/apple_health_export/clinical-records/AllergyIntolerance-peanut.json" |

  Rule: C4. Befores that form a cycle remove nothing, and the record is listed for review
    Two Befores ordering two states both ways, directly or through others, remove neither, and the record waits on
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

  Rule: C5. The review page lists every pick the source's change time did not decide
    The review lists each record whose current revision was picked from candidates at other versions by the observation time ("observed later") or the
    least IRI ("no basis"), beside the state shown and each state not shown, but not a pick between two live pulls of
    one source whose snapshots ancestry orders: documents with a pav:retrievedOn and no cascade:answeredAsOf, naming
    one transmitter agent or none. Two exports, a file and a pull, or two transmitters are two paths, which ancestry
    never orders.

    No example shows this rule: every export the scripted input holds is stamped by its source, so its change time
    decides. The fixtures under tests/fixtures/ named for ancestry, two writers and a tie show it.

  Rule: C6. An entry shows every member, its lead's first
    An entry's cascade:leadMember is a record the person entered when it holds one; otherwise the member left once a
    Before outside a cycle has placed the others' current revisions before it, ranked as the ladder's last three steps
    rank revisions. An entry takes its name and codes from its lead, and shows each member's current values, the lead's
    first. No merged record is stored, and no triple of a version is copied, so no count over the union sees one twice.

    The review lists an entry whose members' current versions state more than one allergy criticality, naming each
    member (criticality-disagrees): the entry shows the highest, and the person sees which source said less. It lists
    two records currently different that other Sames still join in one entry, with the least counting Different that
    names both (judged-different-still-joined): a Different keeps no entry apart, so the person sees that their
    Different and the Sames through a third record disagree. tests/fixtures/highest-criticality and
    joined-through-a-third-record show them.

    No example here shows this rule: no scripted input but a kit's joins a record the person entered to an imported
    one. Priya's kit shows it, P15 and P11, and tests/fixtures/the-lead-member shows the rest.

  Rule: C7. A person's ClockDiscounted ranks every revision from the documents or the session it names as carrying no observation time
    A cascade:Judgment with the verdict cascade:ClockDiscounted, by a person, whose members are kept documents, one or
    more, or which names one entry session by cascade:judgedEntrySession and no member, says the times the writer's clock gave when it took them in are known wrong, usually in
    answer to a finding that the clock was behind (A19). It names documents, never the import that kept them, whose name
    a rebuild changes; an entry session, which no document holds, is named itself, never as a member, since PROV-O makes
    prov:hadMember's range prov:Entity, disjoint with prov:Activity. It carries no offset. While it
    stands, the ladder ranks every revision derived from a document it names, or generated by the session it names, as
    carrying no cascade:observedAsOf (queries/derivations/revision-judgments.rq): at step 4 such a
    revision stands beside the greatest observation time, so a pick between them falls to the least IRI, and the
    review lists it with "no basis"; the lead and the members an entry takes
    its status and dates from are ranked the same way. A pick ancestry orders is untouched, ancestry being no clock.
    Nothing is rewritten, and retracting the judgment restores the ranking. It is not Erroneous over the documents: the
    content is sound, only its clock is not. The review page lists a finding that a writer's clock was behind with each
    revision it names until the person acknowledges it, with an acknowledgement of that kind naming the document the
    revision was derived from, or the entry session that generated it, or, for a connect's revision, which no document
    holds, the server's record it is of, or discounts that document or session, and a finding that a source reported
    older states with each record that went back, until the person acknowledges it, with an acknowledgement of that
    kind naming the record, the document of its older state and the document of every state of it the finding says the
    source contradicted, or files a Before between a
    record's older state and one the finding names it contradicts (A18). One
    person's acknowledgement naming some of those documents and another's naming the rest do not add up: the record
    stays listed, since neither saw the whole.

    No example here shows this rule; A19 shows a discount answering a finding. The fixtures
    tests/fixtures/a-document-whose-clock-is-discounted, a-clock-found-behind and a-source-that-went-back show the rest.

  Rule: C8. An act works out again only what it reached, and the derived state it leaves is that of the whole pod
    After an act, the derived state is the one working out the whole pod gives. A runtime need work out again only the
    records the act wrote a revision of and those its judgments, retractions, assertions and findings reach through
    what each names, retracts, replaces, asserts or targets: a revision's record, each record a document a judgment names
    states a version of, each record a session a judgment names revised, each record of a state a judgment names, and each record one of whose versions names what a judgment names, as an About's profile; closed over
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

  Rule: C9. A condition its source refutes is an entry that reads refuted, and an allergy so marked is still left out
    cascade-vocabulary#333; a person's ruling on #287, 2026-11-02. A condition whose current version has the verification
    status refuted is not left out (queries/derivations/excluded-at-source.rq): it is joined to the records it is the
    same as and makes an entry. One entered in error is still left out, and so is an allergy refuted. The entry takes its
    clinical status, verification status and abatement date from the member it takes its status from, as every status is
    taken (queries/derivations/status-sources.rq), and a verification status refuted states a status by
    itself, so a record that states no clinical status can be that member. The entry's status reads "refuted" when that
    member's verification status is refuted, whatever its clinical status: never resolved, never active
    (queries/reads/entries.rq). Each member keeps its own verification and clinical status on its current version, so
    the status of a member the entry did not take is still there to show.

    No example here shows this rule: no scripted input holds a refuted condition. The fixtures
    tests/fixtures/conditions-ruled-out-at-source and left-out-at-source show it.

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
