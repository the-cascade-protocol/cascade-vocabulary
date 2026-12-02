WITH
  k (current_revision, generated_at, label, generated_by, derived_from, retrieved_on, attributed, current_version,
     foaf_name, organization_address, source_format_version, authenticated_patient, server_base_url, software_name,
     software_version, association, had_role, agent, author_role, enterer_role, patient_role, related_person_role,
     pav_version, type, subject, basis) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#currentRevision>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#generatedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasDerivedFrom>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/retrievedOn>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>'),
      (SELECT id FROM term WHERE nt = '<http://xmlns.com/foaf/0.1/name>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#organizationAddress>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#sourceFormatVersion>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#authenticatedPatient>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#serverBaseUrl>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#serverSoftwareName>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#serverSoftwareVersion>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#PatientRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RelatedPersonRole>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/version>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#basis>')),
  chosen (entry, label, record) AS (
    SELECT entry, label, record FROM shown_in_entry shown WHERE record IN (SELECT term FROM asked)
    UNION ALL SELECT entry, label, record FROM shown_in_entry shown WHERE NOT EXISTS (SELECT 1 FROM asked)),
  arrivals (entry, entry_label, record, revision, arrived) AS (
    SELECT DISTINCT chosen.entry, chosen.label, chosen.record, cr.o, a.o
    FROM chosen CROSS JOIN k CROSS JOIN quad cr ON cr.s = chosen.record AND cr.p = k.current_revision
    CROSS JOIN quad a ON a.s = cr.o AND a.p = k.generated_at),
  documents (revision, document) AS (
    SELECT DISTINCT arrivals.revision, d.o
    FROM arrivals CROSS JOIN k CROSS JOIN quad d ON d.s = arrivals.revision AND d.p = k.derived_from),
  hospitals (document, hospital, address) AS (
    SELECT documents.document, l.o, ad.o FROM documents CROSS JOIN k
    CROSS JOIN quad a ON a.s = documents.document AND a.p = k.attributed
    CROSS JOIN quad l ON l.s = a.o AND l.p = k.label
    LEFT JOIN quad ac ON ac.s = a.o AND ac.p = k.current_version
    LEFT JOIN quad ad ON ad.s = ac.o AND ad.p = k.organization_address
    UNION SELECT documents.document, n.o, ad.o FROM documents CROSS JOIN k
    CROSS JOIN quad a ON a.s = documents.document AND a.p = k.attributed
    CROSS JOIN quad c ON c.s = a.o AND c.p = k.current_version
    CROSS JOIN quad n ON n.s = c.o AND n.p = k.foaf_name
    LEFT JOIN quad ad ON ad.s = c.o AND ad.p = k.organization_address),
  servers (document, software, software_version) AS (
    SELECT DISTINCT documents.document, sn.o, sv.o FROM documents CROSS JOIN k
    CROSS JOIN quad db ON db.s = documents.document AND db.p = k.server_base_url
    CROSS JOIN quad sb ON sb.o = db.o AND sb.p = k.server_base_url
    CROSS JOIN quad cv ON cv.s = sb.s AND cv.p = k.current_version
    LEFT JOIN quad sn ON sn.s = cv.o AND sn.p = k.software_name
    LEFT JOIN quad sv ON sv.s = cv.o AND sv.p = k.software_version),
  asserters (import, asserter, name, is_subject, version, role, basis) AS (
    SELECT DISTINCT gb.o, ag.o, lb.o, st.s IS NOT NULL, av.o, cr.o, bs.o
    FROM arrivals CROSS JOIN k
    CROSS JOIN quad gb ON gb.s = arrivals.revision AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.association
    CROSS JOIN quad ar ON ar.s = qa.o AND ar.p = k.had_role AND ar.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL
    LEFT JOIN quad av ON av.s = ag.o AND av.p = k.pav_version
    LEFT JOIN quad cr ON cr.s = qa.o AND cr.p = k.had_role AND cr.o IN (k.patient_role, k.related_person_role)
    LEFT JOIN quad bs ON bs.s = qa.o AND bs.p = k.basis),
  recorders (import, recorder, name, is_subject) AS (
    SELECT DISTINCT gb.o, ag.o, lb.o, st.s IS NOT NULL
    FROM arrivals CROSS JOIN k
    CROSS JOIN quad gb ON gb.s = arrivals.revision AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.association
    CROSS JOIN quad er ON er.s = qa.o AND er.p = k.had_role AND er.o = k.enterer_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL),
  said (entry, entry_label, record, record_label, arrived, import, import_label, document, document_label, retrieved,
        hospital, address, format_version, authenticated_patient, software, software_version, asserter, asserter_name,
        asserter_is_subject, asserter_version, asserter_role, asserter_basis, recorder, recorder_name,
        recorder_is_subject) AS (
    SELECT DISTINCT arrivals.entry, arrivals.entry_label, arrivals.record, rl.o, arrivals.arrived, im.o, il.o,
      doc.document, dl.o, rt.o, hos.hospital, hos.address, fv.o, ap.o, srv.software, srv.software_version,
      asr.asserter, asr.name, asr.is_subject, asr.version, asr.role, asr.basis, rec.recorder, rec.name, rec.is_subject
    FROM arrivals CROSS JOIN k
    LEFT JOIN quad rl ON rl.s = arrivals.record AND rl.p = k.label
    LEFT JOIN quad im ON im.s = arrivals.revision AND im.p = k.generated_by
    LEFT JOIN quad il ON il.s = im.o AND il.p = k.label
    LEFT JOIN documents doc ON doc.revision = arrivals.revision
    LEFT JOIN quad dl ON dl.s = doc.document AND dl.p = k.label
    LEFT JOIN quad rt ON rt.s = doc.document AND rt.p = k.retrieved_on
    LEFT JOIN quad fv ON fv.s = doc.document AND fv.p = k.source_format_version
    LEFT JOIN quad ap ON ap.s = doc.document AND ap.p = k.authenticated_patient
    LEFT JOIN hospitals hos ON hos.document = doc.document
    LEFT JOIN servers srv ON srv.document = doc.document
    LEFT JOIN asserters asr ON asr.import = im.o
    LEFT JOIN recorders rec ON rec.import = im.o)
SELECT said.entry AS entry, entry_label.nt AS entryLabel, record.nt AS record, record_label.nt AS recordLabel,
  arrived.nt AS arrived, import.nt AS import, import_label.nt AS importLabel, document.nt AS document,
  document_label.nt AS documentLabel, hospital.nt AS hospital, retrieved.nt AS retrieved,
  address.nt AS hospitalAddress, format_version.nt AS formatVersion, authenticated_patient.nt AS authenticatedPatient,
  software.nt AS serverSoftware, software_version.nt AS serverSoftwareVersion, 
  CASE WHEN asserter.kind = 2 THEN asserter.nt
       ELSE coalesce(asserter_name.nt, CASE WHEN said.asserter_is_subject THEN '"the patient"' END) END AS saidBy,
  coalesce(asserter_name.nt, CASE WHEN said.asserter_is_subject THEN '"the patient"' END) AS saidByLabel,
  asserter_version.nt AS asserterVersion, asserter_role.nt AS asserterRole,
  asserter_basis.nt AS asserterBasis,
  CASE WHEN recorder.kind = 2 THEN recorder.nt
       ELSE coalesce(recorder_name.nt, CASE WHEN said.recorder_is_subject THEN '"the patient"' END) END AS writtenDownBy,
  coalesce(recorder_name.nt, CASE WHEN said.recorder_is_subject THEN '"the patient"' END) AS writtenDownByLabel
FROM said CROSS JOIN term record ON record.id = said.record CROSS JOIN term arrived ON arrived.id = said.arrived
LEFT JOIN term entry_label ON entry_label.id = said.entry_label
LEFT JOIN term record_label ON record_label.id = said.record_label
LEFT JOIN term import ON import.id = said.import
LEFT JOIN term import_label ON import_label.id = said.import_label
LEFT JOIN term document ON document.id = said.document
LEFT JOIN term document_label ON document_label.id = said.document_label
LEFT JOIN term hospital ON hospital.id = said.hospital
LEFT JOIN term retrieved ON retrieved.id = said.retrieved
LEFT JOIN term address ON address.id = said.address
LEFT JOIN term format_version ON format_version.id = said.format_version
LEFT JOIN term authenticated_patient ON authenticated_patient.id = said.authenticated_patient
LEFT JOIN term software ON software.id = said.software
LEFT JOIN term software_version ON software_version.id = said.software_version
LEFT JOIN term asserter ON asserter.id = said.asserter
LEFT JOIN term asserter_name ON asserter_name.id = said.asserter_name
LEFT JOIN term asserter_version ON asserter_version.id = said.asserter_version
LEFT JOIN term asserter_role ON asserter_role.id = said.asserter_role
LEFT JOIN term asserter_basis ON asserter_basis.id = said.asserter_basis
LEFT JOIN term recorder ON recorder.id = said.recorder
LEFT JOIN term recorder_name ON recorder_name.id = said.recorder_name
ORDER BY entry_label.kind, entry_label.lex, substr(said.entry, 2, length(said.entry) - 2), arrived.instant,
  record_label.kind, record_label.lex, record.kind, record.lex, document.kind, document.lex, hospital.kind, hospital.lex,
  retrieved.kind, retrieved.instant, address.kind, address.lex, format_version.kind, format_version.lex,
  authenticated_patient.kind, authenticated_patient.lex, software.kind, software.lex, software_version.kind,
  software_version.lex, asserter.kind, asserter.lex, asserter_name.kind, asserter_name.lex, asserter_version.kind,
  asserter_version.lex, asserter_role.kind, asserter_role.lex, asserter_basis.kind, asserter_basis.lex,
  recorder.kind, recorder.lex, recorder_name.kind, recorder_name.lex
