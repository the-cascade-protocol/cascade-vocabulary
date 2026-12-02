WITH
  k (type, import_kind, session_kind, started_at, was_generated_by, revision_of, version, label, was_revision_of) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#DocumentImport>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#HandEntrySession>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#revisionOf>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#version>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasRevisionOf>')),
  shown (record, iri, label) AS (
    SELECT m.record, e.iri, e.label FROM allergy_member m JOIN allergy e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM condition_member m JOIN condition e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM immunization_member m JOIN immunization e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM lab_result_member m JOIN lab_result e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM medication_dispense_member m JOIN medication_dispense e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM medication_member m JOIN medication e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM note_member m JOIN note e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM observation_member m JOIN observation e ON e.entry = m.entry
    UNION ALL SELECT m.profile, m.iri, m.label FROM patient_profile_member m
    UNION ALL SELECT m.record, e.iri, e.label FROM procedure_member m JOIN procedure e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM report_member m JOIN report e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM variant_interpretation_member m JOIN variant_interpretation e ON e.entry = m.entry
    UNION ALL SELECT m.record, e.iri, e.label FROM variant_member m JOIN variant e ON e.entry = m.entry)
SELECT DISTINCT started.nt AS started, import.nt AS import, import_label.nt AS importLabel, record.nt AS record,
  record_label.nt AS recordLabel, revision.nt AS revision, revision_label.nt AS revisionLabel, version.nt AS version,
  version_label.nt AS versionLabel,
  CASE WHEN EXISTS (SELECT 1 FROM quad w WHERE w.s = r.s AND w.p = k.was_revision_of) THEN '"a new version"'
    ELSE '"a new record"' END AS arrivedAs,
  shown.iri AS entry, entry_label.nt AS entryLabel
FROM k CROSS JOIN quad i ON i.p = k.type AND i.o IN (k.import_kind, k.session_kind)
CROSS JOIN quad s ON s.s = i.s AND s.p = k.started_at
CROSS JOIN quad r ON r.o = i.s AND r.p = k.was_generated_by
CROSS JOIN quad rf ON rf.s = r.s AND rf.p = k.revision_of
CROSS JOIN quad v ON v.s = r.s AND v.p = k.version
CROSS JOIN term started ON started.id = s.o
CROSS JOIN term import ON import.id = i.s
CROSS JOIN term record ON record.id = rf.o
CROSS JOIN term revision ON revision.id = r.s
CROSS JOIN term version ON version.id = v.o
LEFT JOIN quad il ON il.s = i.s AND il.p = k.label
LEFT JOIN term import_label ON import_label.id = il.o
LEFT JOIN quad rl ON rl.s = rf.o AND rl.p = k.label
LEFT JOIN term record_label ON record_label.id = rl.o
LEFT JOIN quad vrl ON vrl.s = r.s AND vrl.p = k.label
LEFT JOIN term revision_label ON revision_label.id = vrl.o
LEFT JOIN shown ON shown.record = rf.o
LEFT JOIN term entry_label ON entry_label.id = shown.label
LEFT JOIN quad vl ON vl.s = v.o AND vl.p = k.label
LEFT JOIN term version_label ON version_label.id = vl.o
WHERE NOT EXISTS (SELECT 1 FROM asked) OR EXISTS (SELECT 1 FROM asked WHERE asked.term = rf.o)
ORDER BY started.instant, import.kind, import.lex, record_label.kind, record_label.lex, revision.kind, revision.lex
