WITH
  k (answers, refused, retrieved_on, attributed, label, current_version, foaf_name) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#answersForRecordClass>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#refusedForRecordClass>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/retrievedOn>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>'),
      (SELECT id FROM term WHERE nt = '<http://xmlns.com/foaf/0.1/name>')),
  said (document, record_class, answer) AS (
    SELECT a.s, a.o, 'answered' FROM k CROSS JOIN quad a ON a.p = k.answers
    UNION SELECT r.s, r.o, 'refused' FROM k CROSS JOIN quad r ON r.p = k.refused),
  hospitals (document, hospital) AS (
    SELECT DISTINCT said.document, l.o FROM said CROSS JOIN k
    CROSS JOIN quad a ON a.s = said.document AND a.p = k.attributed
    CROSS JOIN quad l ON l.s = a.o AND l.p = k.label
    UNION SELECT DISTINCT said.document, n.o FROM said CROSS JOIN k
    CROSS JOIN quad a ON a.s = said.document AND a.p = k.attributed
    CROSS JOIN quad c ON c.s = a.o AND c.p = k.current_version
    CROSS JOIN quad n ON n.s = c.o AND n.p = k.foaf_name)
SELECT DISTINCT retrieved.nt AS retrieved, document.nt AS document, hospital.nt AS hospital, class.nt AS recordClass,
  '"' || said.answer || '"' AS answer
FROM said CROSS JOIN k
CROSS JOIN term document ON document.id = said.document
CROSS JOIN term class ON class.id = said.record_class
LEFT JOIN quad rq ON rq.s = said.document AND rq.p = k.retrieved_on
LEFT JOIN term retrieved ON retrieved.id = rq.o
LEFT JOIN hospitals hos ON hos.document = said.document
LEFT JOIN term hospital ON hospital.id = hos.hospital
ORDER BY retrieved.kind, retrieved.instant, document.kind, document.lex, hospital.kind, hospital.lex, class.kind, class.lex,
  said.answer
