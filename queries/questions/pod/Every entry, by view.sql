-- part: prepare
-- The statements the views make of an entry's status, date and categories, as the derived state names the entry, each
-- view's in a statement of its own, which a runtime's SQLite nests deeper than it would the thirteen in one.
DROP TABLE IF EXISTS temp.view_statements;
CREATE TEMP TABLE view_statements (address TEXT, s TEXT, p TEXT, o TEXT) STRICT;
DROP TABLE IF EXISTS temp.entry_predicates;
CREATE TEMP TABLE entry_predicates (p TEXT PRIMARY KEY) STRICT;
INSERT INTO entry_predicates VALUES
  ('<https://ns.cascadeprotocol.org/cascade#clinicalStatus>'),
  ('<https://ns.cascadeprotocol.org/cascade#verificationStatus>'),
  ('<https://ns.cascadeprotocol.org/cascade#lifecycle>'),
  ('<https://ns.cascadeprotocol.org/cascade#workflowStatus>'),
  ('<https://ns.cascadeprotocol.org/cascade#onsetDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#procedureDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#vaccinationOccurrenceTime>'),
  ('<https://ns.cascadeprotocol.org/cascade#resultClinicallyRelevantTime>'),
  ('<https://ns.cascadeprotocol.org/cascade#reportEffectiveTime>'),
  ('<https://ns.cascadeprotocol.org/cascade#noteOrDocumentDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#dispenseHandedOverTime>'),
  ('<https://ns.cascadeprotocol.org/cascade#dispensePreparedTime>'),
  ('<https://ns.cascadeprotocol.org/cascade#variantInterpretationDate>'),
  ('<https://ns.cascadeprotocol.org/cascade#allergyCategory>'),
  ('<https://ns.cascadeprotocol.org/cascade#reportCategory>'),
  ('<https://ns.cascadeprotocol.org/cascade#memberCurrentValues>'),
  ('<https://ns.cascadeprotocol.org/cascade#conditionCategory>');
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM allergy_terms k CROSS JOIN allergy_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM condition_terms k CROSS JOIN condition_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM immunization_terms k CROSS JOIN immunization_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM lab_result_terms k CROSS JOIN lab_result_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM medication_dispense_terms k CROSS JOIN medication_dispense_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM medication_terms k CROSS JOIN medication_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM note_terms k CROSS JOIN note_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM observation_terms k CROSS JOIN observation_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM patient_profile_terms k CROSS JOIN patient_profile_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM procedure_terms k CROSS JOIN procedure_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM report_terms k CROSS JOIN report_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM variant_interpretation_terms k CROSS JOIN variant_interpretation_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
INSERT INTO view_statements SELECT k.address, x.s, x.p, x.o FROM variant_terms k CROSS JOIN variant_triples x WHERE x.p IN (SELECT p FROM entry_predicates);
CREATE INDEX temp.view_statements_s ON view_statements (s, p);
ANALYZE temp.view_statements;
-- Each entry's categories as a literal's text, in code point order, joined by U+001F.
DROP TABLE IF EXISTS temp.entry_categories;
CREATE TEMP TABLE entry_categories (entry TEXT PRIMARY KEY, list TEXT NOT NULL) STRICT;
INSERT INTO entry_categories
SELECT entry, '"' || group_concat(value, '\u001F' ORDER BY value) || '"' FROM (
  SELECT DISTINCT '<' || v.address || '#' || substr(v.s, 20) AS entry, replace(replace(ct.lex, '\', '\\'), '"', '\"') AS value
  FROM view_statements v CROSS JOIN term ct ON ct.nt = v.o
  WHERE v.p IN ('<https://ns.cascadeprotocol.org/cascade#allergyCategory>',
                '<https://ns.cascadeprotocol.org/cascade#reportCategory>')
    AND substr(v.s, 1, 19) = '<urn:cascade:entry:'
  UNION
  SELECT DISTINCT '<' || v.address || '#' || substr(v.s, 20), replace(replace(ct.lex, '\', '\\'), '"', '\"')
  FROM view_statements v CROSS JOIN view_statements c ON c.s = v.o
    AND c.p = '<https://ns.cascadeprotocol.org/cascade#conditionCategory>'
  CROSS JOIN term ct ON ct.nt = c.o
  WHERE v.p = '<https://ns.cascadeprotocol.org/cascade#memberCurrentValues>' AND substr(v.s, 1, 19) = '<urn:cascade:entry:')
GROUP BY entry;
-- Each entry's makers, as their members' current revisions name them, the same way.
DROP TABLE IF EXISTS temp.entry_asserters;
CREATE TEMP TABLE entry_asserters (entry TEXT PRIMARY KEY, list TEXT NOT NULL) STRICT;
INSERT INTO entry_asserters
WITH
  k (type, label, generated_by, derived_from, association, had_role, agent, author_role, subject, current_revision) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasDerivedFrom>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#currentRevision>')),
  making (entry, act) AS (
    SELECT se.entry, gb.o FROM shown_in_entry se CROSS JOIN k
    CROSS JOIN quad cr ON cr.s = se.record AND cr.p = k.current_revision
    CROSS JOIN quad gb ON gb.s = cr.o AND gb.p = k.generated_by
    UNION SELECT se.entry, gb.o FROM shown_in_entry se CROSS JOIN k
    CROSS JOIN quad cr ON cr.s = se.record AND cr.p = k.current_revision
    CROSS JOIN quad df ON df.s = cr.o AND df.p = k.derived_from
    CROSS JOIN quad gb ON gb.s = df.o AND gb.p = k.generated_by),
  makers (entry, name) AS (
    SELECT DISTINCT making.entry,
      replace(replace(CASE WHEN sb.s IS NOT NULL THEN 'the patient' ELSE lt.lex END, '\', '\\'), '"', '\"')
    FROM making CROSS JOIN k
    CROSS JOIN quad qa ON qa.s = making.act AND qa.p = k.association
    CROSS JOIN quad ar ON ar.s = qa.o AND ar.p = k.had_role AND ar.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad sb ON sb.s = ag.o AND sb.p = k.type AND sb.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND sb.s IS NULL
    LEFT JOIN term lt ON lt.id = lb.o
    WHERE sb.s IS NOT NULL OR lt.lex IS NOT NULL)
SELECT entry, '"' || group_concat(name, '\u001F' ORDER BY name) || '"' FROM makers GROUP BY entry;
-- part: answer
WITH
  entries (view, entry, label, records) AS MATERIALIZED (
    SELECT file, entry, label, count(DISTINCT record) FROM shown_in_entry GROUP BY file, entry, label),
  -- A statement of the views, its subject named as the entry is: under the address of the view that makes it.
  stated (entry, p, o) AS MATERIALIZED (
    SELECT DISTINCT '<' || address || '#' || substr(s, 20), p, o FROM view_statements
    WHERE substr(s, 1, 19) = '<urn:cascade:entry:'),
  shown (view, title, entry, label, categories, status, date, records, asserters) AS (
    SELECT DISTINCT en.view, ti.o, en.entry, en.label, categories.list,
      CASE WHEN vs.o = '"refuted"' THEN '"ruled out"' ELSE coalesce(cs.o, lc.o, ws.o) END,
      coalesce(d1.o, d2.o, d3.o, d4.o, d5.o, d6.o, d7.o, d8.o, d9.o, d10.o, d11.o), en.records, asserters.list
    FROM entries en
    LEFT JOIN term vt ON vt.nt = en.view
    LEFT JOIN quad ri ON ri.o = vt.id AND ri.p = (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/solid/terms#instance>')
    LEFT JOIN quad ti ON ti.s = ri.s AND ti.p = (SELECT id FROM term WHERE nt = '<http://purl.org/dc/terms/title>')
    LEFT JOIN entry_categories categories ON categories.entry = en.entry
    LEFT JOIN entry_asserters asserters ON asserters.entry = en.entry
    LEFT JOIN stated cs ON cs.entry = en.entry AND cs.p = '<https://ns.cascadeprotocol.org/cascade#clinicalStatus>'
    LEFT JOIN stated vs ON vs.entry = en.entry AND vs.p = '<https://ns.cascadeprotocol.org/cascade#verificationStatus>'
    LEFT JOIN stated lc ON lc.entry = en.entry AND lc.p = '<https://ns.cascadeprotocol.org/cascade#lifecycle>'
    LEFT JOIN stated ws ON ws.entry = en.entry AND ws.p = '<https://ns.cascadeprotocol.org/cascade#workflowStatus>'
    LEFT JOIN stated d1 ON d1.entry = en.entry AND d1.p = '<https://ns.cascadeprotocol.org/cascade#onsetDate>'
    LEFT JOIN stated d2 ON d2.entry = en.entry AND d2.p = '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>'
    LEFT JOIN stated d3 ON d3.entry = en.entry AND d3.p = '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>'
    LEFT JOIN stated d4 ON d4.entry = en.entry AND d4.p = '<https://ns.cascadeprotocol.org/cascade#procedureDate>'
    LEFT JOIN stated d5 ON d5.entry = en.entry AND d5.p = '<https://ns.cascadeprotocol.org/cascade#vaccinationOccurrenceTime>'
    LEFT JOIN stated d6 ON d6.entry = en.entry AND d6.p = '<https://ns.cascadeprotocol.org/cascade#resultClinicallyRelevantTime>'
    LEFT JOIN stated d7 ON d7.entry = en.entry AND d7.p = '<https://ns.cascadeprotocol.org/cascade#reportEffectiveTime>'
    LEFT JOIN stated d8 ON d8.entry = en.entry AND d8.p = '<https://ns.cascadeprotocol.org/cascade#noteOrDocumentDate>'
    LEFT JOIN stated d9 ON d9.entry = en.entry AND d9.p = '<https://ns.cascadeprotocol.org/cascade#dispenseHandedOverTime>'
    LEFT JOIN stated d10 ON d10.entry = en.entry AND d10.p = '<https://ns.cascadeprotocol.org/cascade#dispensePreparedTime>'
    LEFT JOIN stated d11 ON d11.entry = en.entry AND d11.p = '<https://ns.cascadeprotocol.org/cascade#variantInterpretationDate>')
SELECT shown.view AS view, title.nt AS title, shown.entry AS entry, entry_label.nt AS entryLabel,
  shown.categories AS category, shown.status AS status, shown.date AS onsetOrDate,
  '"' || shown.records || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS records, shown.asserters AS saidBy
FROM shown LEFT JOIN term title ON title.id = shown.title
LEFT JOIN term entry_label ON entry_label.id = shown.label
ORDER BY title.kind, title.lex, substr(shown.view, 2, length(shown.view) - 2), entry_label.kind, entry_label.lex,
  substr(shown.entry, 2, length(shown.entry) - 2)
-- part: cleanup
DROP TABLE IF EXISTS temp.view_statements;
DROP TABLE IF EXISTS temp.entry_predicates;
DROP TABLE IF EXISTS temp.entry_categories;
DROP TABLE IF EXISTS temp.entry_asserters;
