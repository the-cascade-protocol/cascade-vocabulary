WITH
  k (current_revision, generated_at, label, generated_by, derived_from, retrieved_on, attributed, current_version,
     foaf_name, organization_address, source_format_version, authenticated_patient, server_base_url, type, server_kind,
     software_name, software_version) AS (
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
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Server>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#serverSoftwareName>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#serverSoftwareVersion>')),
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
    CROSS JOIN quad st ON st.s = sb.s AND st.p = k.type AND st.o = k.server_kind
    CROSS JOIN quad cv ON cv.s = sb.s AND cv.p = k.current_version
    LEFT JOIN quad sn ON sn.s = cv.o AND sn.p = k.software_name
    LEFT JOIN quad sv ON sv.s = cv.o AND sv.p = k.software_version),
  said (entry, entry_label, record, record_label, arrived, import, import_label, document, document_label, retrieved,
        hospital, address, format_version, authenticated_patient, software, software_version) AS (
    SELECT DISTINCT arrivals.entry, arrivals.entry_label, arrivals.record, rl.o, arrivals.arrived, im.o, il.o,
      doc.document, dl.o, rt.o, hos.hospital, hos.address, fv.o, ap.o, srv.software, srv.software_version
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
    LEFT JOIN servers srv ON srv.document = doc.document)
SELECT said.entry AS entry, entry_label.nt AS entryLabel, record.nt AS record, record_label.nt AS recordLabel,
  arrived.nt AS arrived, import.nt AS import, import_label.nt AS importLabel, document.nt AS document,
  document_label.nt AS documentLabel, hospital.nt AS hospital, retrieved.nt AS retrieved,
  address.nt AS hospitalAddress, format_version.nt AS formatVersion, authenticated_patient.nt AS authenticatedPatient,
  software.nt AS serverSoftware, software_version.nt AS serverSoftwareVersion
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
ORDER BY entry_label.kind, entry_label.lex, substr(said.entry, 2, length(said.entry) - 2), arrived.instant,
  record_label.kind, record_label.lex, record.kind, record.lex, document.kind, document.lex, hospital.kind, hospital.lex,
  retrieved.kind, retrieved.instant, address.kind, address.lex, format_version.kind, format_version.lex,
  authenticated_patient.kind, authenticated_patient.lex, software.kind, software.lex, software_version.kind,
  software_version.lex
