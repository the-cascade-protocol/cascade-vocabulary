WITH
  k (type, revision_of, generated_at, version, generated_by, derived_from, label, association, had_role, agent,
     author_role, enterer_role, subject, current_revision, current_version, record_class) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#revisionOf>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#generatedAtTime>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#version>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasDerivedFrom>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#currentRevision>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Record>')),
  -- The terms only the arrivals, the lists and the makers read, apart from k: a SQLite of 3.54 refuses a statement in
  -- which every CTE that reads k reads all of them as "nested too deep".
  ka (had_plan, proposer_role, document_import, hand_entry, connect, sync, matcher_run, migration) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadPlan>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ModelProposerRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#DocumentImport>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#HandEntrySession>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ConnectToServer>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#SyncFromAnotherWriter>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#MatcherRun>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RuleListVersionMigration>')),
  kl (allergy_category, condition_category, report_category, judgment, annotation, activity, had_member, has_target,
      invalidated) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#allergyCategory>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#conditionCategory>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#reportCategory>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Judgment>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#Annotation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#Activity>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasTarget>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>')),
  km (patient_role, related_person_role, pav_version, basis, relationship) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#PatientRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RelatedPersonRole>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/version>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#basis>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#relationshipToSubject>')),
  kr (association, had_role, author_role, enterer_role) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>')),
  asking (record) AS MATERIALIZED (
    SELECT term FROM asked
    UNION ALL SELECT DISTINCT q.o FROM quad q WHERE q.p = (SELECT revision_of FROM k) AND NOT EXISTS (SELECT 1 FROM asked)),
  revisions (record, revision, arrived, instant) AS MATERIALIZED (
    SELECT DISTINCT asking.record, r.s, g.o, t.instant
    FROM asking CROSS JOIN k CROSS JOIN quad r ON r.o = asking.record AND r.p = k.revision_of
    CROSS JOIN quad g ON g.s = r.s AND g.p = k.generated_at CROSS JOIN term t ON t.id = g.o),
  firsts (record, instant, versions) AS MATERIALIZED (
    SELECT revisions.record, min(revisions.instant), count(DISTINCT v.o)
    FROM revisions CROSS JOIN k LEFT JOIN quad v ON v.s = revisions.revision AND v.p = k.version
    GROUP BY revisions.record),
  -- The act that brought the first revision, and its channel as pod/What happened, in order names it: none for an act of
  -- none of its kinds that no model proposed.
  arrivals (record, arrived, import, import_label, channel) AS MATERIALIZED (
    SELECT re.record, re.arrived, gb.o, il.o,
      CASE WHEN max(pr.o) IS NOT NULL THEN 'Model proposal'
           WHEN ki.o IS NULL THEN NULL
           WHEN ki.o = ka.hand_entry THEN 'Entered in an app'
           WHEN ki.o = ka.matcher_run THEN 'Matcher'
           WHEN ki.o = ka.connect THEN 'Connect to a server'
           WHEN ki.o = ka.sync THEN 'Sync from another writer'
           WHEN ki.o = ka.migration THEN 'Rule list version migration'
           WHEN max(pt.lex = 'fhir-r4') THEN 'FHIR import'
           WHEN max(pt.lex = 'ccda') THEN 'C-CDA import'
           ELSE 'Document import' END
    FROM firsts CROSS JOIN k CROSS JOIN ka
    CROSS JOIN revisions re ON re.record = firsts.record AND re.instant = firsts.instant
    LEFT JOIN quad gb ON gb.s = re.revision AND gb.p = k.generated_by
    LEFT JOIN quad il ON il.s = gb.o AND il.p = k.label
    LEFT JOIN quad ki ON ki.s = gb.o AND ki.p = k.type
      AND ki.o IN (ka.document_import, ka.hand_entry, ka.connect, ka.sync, ka.matcher_run, ka.migration)
    LEFT JOIN quad qa ON qa.s = gb.o AND qa.p = k.association
    LEFT JOIN quad pr ON pr.s = qa.o AND pr.p = k.had_role AND pr.o = ka.proposer_role
    LEFT JOIN quad hp ON hp.s = qa.o AND hp.p = ka.had_plan
    LEFT JOIN quad pl ON pl.s = hp.o AND pl.p = k.label
    LEFT JOIN term pt ON pt.id = pl.o
    GROUP BY re.record, re.arrived, gb.o, il.o, ki.o),
  kinds (record, kind) AS (
    SELECT DISTINCT firsts.record, t.o FROM firsts CROSS JOIN k
    CROSS JOIN quad t ON t.s = firsts.record AND t.p = k.type AND t.o != k.record_class
    CROSS JOIN term kt ON kt.id = t.o AND kt.kind = 2 AND substr(kt.lex, 1, 39) = 'https://ns.cascadeprotocol.org/cascade#'),
  -- Each list's values as a literal's text, in code point order, joined by U+001F.
  category_values (record, value) AS (
    SELECT DISTINCT firsts.record, replace(replace(ct.lex, '\', '\\'), '"', '\"')
    FROM firsts CROSS JOIN k CROSS JOIN kl CROSS JOIN quad cv ON cv.s = firsts.record AND cv.p = k.current_version
    CROSS JOIN quad c ON c.s = cv.o AND c.p IN (kl.allergy_category, kl.condition_category, kl.report_category)
    CROSS JOIN term ct ON ct.id = c.o),
  categories (record, list) AS (
    SELECT record, '"' || group_concat(value, '\u001F' ORDER BY value) || '"' FROM category_values GROUP BY record),
  about_values (record, value) AS (
    SELECT DISTINCT firsts.record, st.lex
    FROM firsts CROSS JOIN k CROSS JOIN kl
    CROSS JOIN quad n ON n.o = firsts.record AND n.p IN (kl.had_member, kl.has_target, kl.invalidated)
    CROSS JOIN quad t ON t.s = n.s AND t.p = k.type
      AND t.o = CASE n.p WHEN kl.had_member THEN kl.judgment WHEN kl.has_target THEN kl.annotation ELSE kl.activity END
    CROSS JOIN term st ON st.id = n.s AND st.kind = 2),
  judgments (record, list) AS (
    SELECT record, '"' || group_concat(value, '\u001F' ORDER BY value) || '"' FROM about_values GROUP BY record),
  -- Each act that wrote a record's current revision or made the document it came from. A CTE is expanded at each
  -- reference, and SQLite 3.54 refuses a statement whose expansions open a thousand cursors, so this reads asking once.
  making (record, act) AS MATERIALIZED (
    SELECT DISTINCT asking.record, coalesce(gb.o, st.o) FROM asking CROSS JOIN k
    CROSS JOIN quad cr ON cr.s = asking.record AND cr.p = k.current_revision
    CROSS JOIN quad st ON st.s = cr.o AND st.p IN (k.generated_by, k.derived_from)
    LEFT JOIN quad gb ON gb.s = st.o AND gb.p = k.generated_by AND st.p = k.derived_from
    WHERE st.p = k.generated_by OR gb.o IS NOT NULL),
  -- Each of those acts that names a maker or a recorder, so a maker is paired only with the recorder of its own act.
  naming (record, act) AS (
    SELECT DISTINCT making.record, making.act FROM making CROSS JOIN kr
    CROSS JOIN quad qa ON qa.s = making.act AND qa.p = kr.association
    CROSS JOIN quad nr ON nr.s = qa.o AND nr.p = kr.had_role AND nr.o IN (kr.author_role, kr.enterer_role)),
  recorders (record, act, recorder, name, is_subject) AS (
    SELECT DISTINCT making.record, making.act, ag.o, lb.o, st.s IS NOT NULL
    FROM making CROSS JOIN k
    CROSS JOIN quad qa ON qa.s = making.act AND qa.p = k.association
    CROSS JOIN quad er ON er.s = qa.o AND er.p = k.had_role AND er.o = k.enterer_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL),
  makers (record, act, asserter, name, is_subject, version, role, basis, relationship) AS MATERIALIZED (
    SELECT DISTINCT making.record, making.act, CASE WHEN mt.kind = 2 THEN ag.o END, lb.o, st.s IS NOT NULL, pv.o, ro.o,
      bs.o, CASE WHEN mt.kind = 2 THEN rs.o END
    FROM making CROSS JOIN k CROSS JOIN km
    CROSS JOIN quad qa ON qa.s = making.act AND qa.p = k.association
    CROSS JOIN quad ar ON ar.s = qa.o AND ar.p = k.had_role AND ar.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    CROSS JOIN term mt ON mt.id = ag.o
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL
    LEFT JOIN quad pv ON pv.s = ag.o AND pv.p = km.pav_version
    LEFT JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o IN (km.patient_role, km.related_person_role)
    LEFT JOIN quad bs ON bs.s = qa.o AND bs.p = km.basis
    LEFT JOIN quad mv ON mv.s = ag.o AND mv.p = k.current_version AND mt.kind = 2
    LEFT JOIN quad rs ON rs.s = mv.o AND rs.p = km.relationship),
  said (record, record_label, kind, categories, asserter, asserter_name, asserter_is_subject, asserter_version,
        asserter_role, asserter_basis, relationship, recorder, recorder_name, recorder_is_subject, arrived, import,
        import_label, channel, versions, entry, entry_label, judgments) AS (
    SELECT DISTINCT firsts.record, rl.o, kinds.kind, categories.list, mk.asserter, mk.name, mk.is_subject, mk.version,
      mk.role, mk.basis, mk.relationship, rc.recorder, rc.name, rc.is_subject, ar.arrived, ar.import, ar.import_label,
      ar.channel, firsts.versions, se.entry, se.label, judgments.list
    FROM firsts CROSS JOIN k
    CROSS JOIN arrivals ar ON ar.record = firsts.record
    LEFT JOIN kinds ON kinds.record = firsts.record
    LEFT JOIN quad rl ON rl.s = firsts.record AND rl.p = k.label
    LEFT JOIN categories ON categories.record = firsts.record
    LEFT JOIN judgments ON judgments.record = firsts.record
    LEFT JOIN shown_in_entry se ON se.record = firsts.record
    LEFT JOIN naming nm ON nm.record = firsts.record
    LEFT JOIN makers mk ON mk.record = nm.record AND mk.act = nm.act
    LEFT JOIN recorders rc ON rc.record = nm.record AND rc.act = nm.act)
SELECT record.nt AS record, record_label.nt AS recordLabel, kind.nt AS kind, said.categories AS category,
  coalesce(asserter.nt, asserter_name.nt, CASE WHEN said.asserter_is_subject THEN '"the patient"' END) AS saidBy,
  coalesce(asserter_name.nt, CASE WHEN said.asserter_is_subject THEN '"the patient"' END) AS saidByLabel,
  asserter_version.nt AS saidByVersion, asserter_role.nt AS role, asserter_basis.nt AS howTheyKnew,
  relationship.nt AS relationship,
  CASE WHEN recorder.kind = 2 THEN recorder.nt
       ELSE coalesce(recorder_name.nt, CASE WHEN said.recorder_is_subject THEN '"the patient"' END) END AS writtenDownBy,
  coalesce(recorder_name.nt, CASE WHEN said.recorder_is_subject THEN '"the patient"' END) AS writtenDownByLabel,
  arrived.nt AS arrived, import.nt AS import, import_label.nt AS importLabel,
  CASE WHEN said.channel IS NOT NULL THEN '"' || said.channel || '"' END AS channel,
  '"' || said.versions || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS versions, said.entry AS entry,
  entry_label.nt AS entryLabel, said.judgments AS whatOthersSaid
FROM said CROSS JOIN term record ON record.id = said.record CROSS JOIN term arrived ON arrived.id = said.arrived
LEFT JOIN term record_label ON record_label.id = said.record_label
LEFT JOIN term kind ON kind.id = said.kind
LEFT JOIN term asserter ON asserter.id = said.asserter
LEFT JOIN term asserter_name ON asserter_name.id = said.asserter_name
LEFT JOIN term asserter_version ON asserter_version.id = said.asserter_version
LEFT JOIN term asserter_role ON asserter_role.id = said.asserter_role
LEFT JOIN term asserter_basis ON asserter_basis.id = said.asserter_basis
LEFT JOIN term relationship ON relationship.id = said.relationship
LEFT JOIN term recorder ON recorder.id = said.recorder
LEFT JOIN term recorder_name ON recorder_name.id = said.recorder_name
LEFT JOIN term import ON import.id = said.import
LEFT JOIN term import_label ON import_label.id = said.import_label
LEFT JOIN term entry_label ON entry_label.id = said.entry_label
ORDER BY record_label.kind, record_label.lex, record.kind, record.lex,
  coalesce(asserter_name.kind, CASE WHEN said.asserter_is_subject THEN 3 END),
  coalesce(asserter_name.lex, CASE WHEN said.asserter_is_subject THEN 'the patient' END),
  asserter.kind, asserter.lex, asserter_role.kind, asserter_role.lex
