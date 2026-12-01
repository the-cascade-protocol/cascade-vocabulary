-- The patient profile screen: the view as tables, in the parts queries/statements.sql names. `patient_profile_member` has
-- a row for each profile a counting About judgment ties to a subject and no counting NotAbout over it for that subject
-- outranks, with the entry the view names after the subject's least such profile; `patient_profile_values` each such
-- profile's current values, a node of the view named after the entry and the profile; `patient_profile_source` where
-- each profile came from. The view's entries are not those the derived state holds, and a profile is no record, so no run
-- is keyed to one: each run fills the screen whole, as it reads the judgments of the lens, which every run reads.
-- The column that reads the labels output, filled by finish, is `patient_profile_member.label`.
-- `patient_profile_values_absent` why a member's values hold no value for a property, a row for each reason.

-- part: tables
CREATE VIEW patient_profile_terms AS SELECT
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#countsUnderLens>') AS counts,
  (SELECT id FROM term WHERE nt = '"true"^^<http://www.w3.org/2001/XMLSchema#boolean>') AS yes,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#verdict>') AS verdict,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#About>') AS about,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#NotAbout>') AS not_about,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>') AS had_member,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#subject>') AS subject,
  (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>') AS current_version,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dateOfBirth>') AS date_of_birth,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#administrativeGender>') AS administrative_gender,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#deceased>') AS deceased,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dateOfDeath>') AS date_of_death,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#currentRevision>') AS current_revision,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasDerivedFrom>') AS derived_from,
  (SELECT id FROM term WHERE nt = '<http://purl.org/pav/retrievedOn>') AS retrieved_on,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>') AS generated_by,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>') AS association,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>') AS had_role,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>') AS agent,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>') AS author_role,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#CustodianRole>') AS custodian_role,
  (SELECT id FROM term WHERE nt = '<http://xmlns.com/foaf/0.1/name>') AS foaf_name,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>') AS label,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>') AS value_absent,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>') AS absent_value_property,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>') AS absent_reason_code,
  (SELECT CASE WHEN count(DISTINCT i.lex) = 1 THEN min(i.lex) END
   FROM quad w JOIN quad x ON x.s = w.s JOIN term i ON i.id = x.o
   WHERE w.p = (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#writtenByQueryPath>')
     AND w.o = (SELECT id FROM term WHERE nt = '"views/patient-profile.rq"')
     AND x.p = (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/solid/terms#instance>')) AS address;

-- `entry` is the entry as the view names it, N-Triples text: urn:cascade:entry: and the SHA-256 of the subject's least
-- profile. `iri` is the entry as the view's file names it, from the layout's address for the view. `subject` and `profile`
-- are terms' ids. `label` is the entry's label's term id, which finish fills from the labels output. An entry holds the
-- profiles of each subject it is named for.
CREATE TABLE patient_profile_member (
  entry TEXT NOT NULL,
  iri TEXT NOT NULL,
  subject INTEGER NOT NULL,
  profile INTEGER NOT NULL,
  label INTEGER,
  PRIMARY KEY (entry, subject, profile)
) STRICT, WITHOUT ROWID;
CREATE INDEX patient_profile_member_profile ON patient_profile_member (profile);
-- A profile's current values in an entry, `node` the node of the view holding them, N-Triples text. Each other column is
-- a term's id. A profile with no current version has no row.
CREATE TABLE patient_profile_values (
  entry TEXT NOT NULL,
  profile INTEGER NOT NULL,
  node TEXT NOT NULL,
  date_of_birth INTEGER,
  administrative_gender INTEGER,
  deceased INTEGER,
  date_of_death INTEGER,
  PRIMARY KEY (entry, profile)
) STRICT, WITHOUT ROWID;
-- Why a profile's source says its values hold none for a property, one row for each reason.
CREATE TABLE patient_profile_values_absent (
  entry TEXT NOT NULL,
  profile INTEGER NOT NULL,
  property INTEGER NOT NULL,
  reason INTEGER NOT NULL,
  PRIMARY KEY (entry, profile, property, reason)
) STRICT, WITHOUT ROWID;
-- Where each profile an entry holds came from, `line` as the list questions show it, `shown` the same in N-Triples.
CREATE TABLE patient_profile_source (
  profile INTEGER NOT NULL,
  line TEXT NOT NULL,
  shown TEXT NOT NULL,
  PRIMARY KEY (profile, line)
) STRICT, WITHOUT ROWID;

-- The statements the view makes, as s, p and o in N-Triples, the entries and the nodes named after them as the
-- derived state names them.
CREATE VIEW patient_profile_triples (s, p, o) AS
WITH
  said (s, p, o) AS (
    SELECT m.entry, '<https://ns.cascadeprotocol.org/cascade#entryMember>', t.nt
    FROM patient_profile_member m JOIN term t ON t.id = m.profile
    UNION ALL SELECT v.node, '<https://ns.cascadeprotocol.org/cascade#valuesOfMember>', t.nt
      FROM patient_profile_values v JOIN term t ON t.id = v.profile
    UNION ALL SELECT v.node, '<https://ns.cascadeprotocol.org/cascade#dateOfBirth>', t.nt
      FROM patient_profile_values v JOIN term t ON t.id = v.date_of_birth
    UNION ALL SELECT v.node, '<https://ns.cascadeprotocol.org/cascade#administrativeGender>', t.nt
      FROM patient_profile_values v JOIN term t ON t.id = v.administrative_gender
    UNION ALL SELECT v.node, '<https://ns.cascadeprotocol.org/cascade#deceased>', t.nt
      FROM patient_profile_values v JOIN term t ON t.id = v.deceased
    UNION ALL SELECT v.node, '<https://ns.cascadeprotocol.org/cascade#dateOfDeath>', t.nt
      FROM patient_profile_values v JOIN term t ON t.id = v.date_of_death
    UNION ALL SELECT v.entry, '<https://ns.cascadeprotocol.org/cascade#memberCurrentValues>', v.node
      FROM patient_profile_values v
    UNION ALL SELECT DISTINCT v.node, '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>', '<' || substr(v.node, 2, length(v.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>'
      FROM patient_profile_values_absent x JOIN patient_profile_values v USING (entry, profile) JOIN term p ON p.id = x.property
    UNION ALL SELECT DISTINCT '<' || substr(v.node, 2, length(v.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>', '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>', p.nt
      FROM patient_profile_values_absent x JOIN patient_profile_values v USING (entry, profile) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(v.node, 2, length(v.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>', '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>', t.nt
      FROM patient_profile_values_absent x JOIN patient_profile_values v USING (entry, profile) JOIN term p ON p.id = x.property
      JOIN term t ON t.id = x.reason),
  entries (entry) AS (SELECT DISTINCT entry FROM patient_profile_member)
SELECT s, p, o FROM said
UNION ALL SELECT entry, '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',
  '<https://ns.cascadeprotocol.org/cascade#PatientProfile>' FROM entries;

INSERT INTO sqlite_stat1 (tbl, idx, stat) VALUES
  ('patient_profile_member', 'patient_profile_member', '1 1 1 1'),
  ('patient_profile_member', 'patient_profile_member_profile', '1 1'),
  ('patient_profile_source', 'patient_profile_source', '1 1 1'),
  ('patient_profile_values', 'patient_profile_values', '1 1 1'),
  ('patient_profile_values_absent', 'patient_profile_values_absent', '1 1 1 1 1');
ANALYZE sqlite_schema;

-- part: fill
DELETE FROM patient_profile_member;
DELETE FROM patient_profile_values;
DELETE FROM patient_profile_values_absent;
INSERT INTO patient_profile_member (entry, iri, subject, profile)
WITH
  counted (subject, profile) AS (
    SELECT DISTINCT su.o, h.o
    FROM patient_profile_terms k CROSS JOIN quad c
    JOIN quad v ON v.s = c.s AND v.p = k.verdict AND v.o = k.about
    JOIN quad h ON h.s = c.s AND h.p = k.had_member
    JOIN quad su ON su.s = c.s AND su.p = k.subject
    WHERE c.p = k.counts AND c.o = k.yes
      AND NOT EXISTS (
        SELECT 1 FROM quad dc
        JOIN quad dv ON dv.s = dc.s AND dv.p = k.verdict AND dv.o = k.not_about
        JOIN quad dh ON dh.s = dc.s AND dh.p = k.had_member AND dh.o = h.o
        JOIN quad ds ON ds.s = dc.s AND ds.p = k.subject AND ds.o = su.o
        WHERE dc.p = k.counts AND dc.o = k.yes)),
  named (subject, entry, iri) AS (
    SELECT counted.subject, '<urn:cascade:entry:' || sparql_sha256(min(t.lex)) || '>',
      '<' || k.address || '#' || sparql_sha256(min(t.lex)) || '>'
    FROM patient_profile_terms k CROSS JOIN counted CROSS JOIN term t ON t.id = counted.profile AND t.kind = 2
    GROUP BY counted.subject)
SELECT named.entry, named.iri, counted.subject, counted.profile
FROM counted JOIN named ON named.subject = counted.subject;

INSERT INTO patient_profile_values (entry, profile, node, date_of_birth, administrative_gender, deceased, date_of_death)
WITH held (entry, profile, version) AS (
  SELECT DISTINCT m.entry, m.profile, (SELECT min(v.o) FROM quad v WHERE v.s = m.profile AND v.p = k.current_version)
  FROM patient_profile_terms k CROSS JOIN patient_profile_member m
  JOIN term p ON p.id = m.profile AND p.kind = 2)
SELECT held.entry, held.profile, '<' || substr(held.entry, 2, length(held.entry) - 2) || '-' || sparql_sha256(p.lex) || '>',
  (SELECT min(x.o) FROM quad x WHERE x.s = held.version AND x.p = k.date_of_birth),
  (SELECT min(x.o) FROM quad x WHERE x.s = held.version AND x.p = k.administrative_gender),
  (SELECT min(x.o) FROM quad x WHERE x.s = held.version AND x.p = k.deceased),
  (SELECT min(x.o) FROM quad x WHERE x.s = held.version AND x.p = k.date_of_death)
FROM patient_profile_terms k CROSS JOIN held JOIN term p ON p.id = held.profile
WHERE held.version IS NOT NULL;

INSERT INTO patient_profile_values_absent (entry, profile, property, reason)
SELECT DISTINCT v.entry, v.profile, ap.o, ar.o FROM patient_profile_terms k CROSS JOIN patient_profile_values v
JOIN quad cv ON cv.s = v.profile AND cv.p = k.current_version JOIN quad a ON a.s = cv.o AND a.p = k.value_absent
JOIN quad ap ON ap.s = a.o AND ap.p = k.absent_value_property JOIN quad ar ON ar.s = a.o AND ar.p = k.absent_reason_code;

-- part: finish
UPDATE patient_profile_member SET label = (
  SELECT min(l.o) FROM patient_profile_terms k CROSS JOIN quad l
  WHERE l.s = (SELECT id FROM term WHERE nt = patient_profile_member.iri) AND l.p = k.label);

DELETE FROM shown_in_entry WHERE type = '<https://ns.cascadeprotocol.org/cascade#PatientProfile>';
INSERT INTO shown_in_entry (file, type, entry, label, record, source)
SELECT '<' || k.address || '>', '<https://ns.cascadeprotocol.org/cascade#PatientProfile>', m.iri, m.label, m.profile, m.subject
FROM patient_profile_terms k CROSS JOIN patient_profile_member m;

DELETE FROM patient_profile_source;
INSERT OR IGNORE INTO patient_profile_source (profile, line, shown)
WITH
  records (record) AS (SELECT DISTINCT profile FROM patient_profile_member),
  documents (record, document, retrieved) AS (
    SELECT DISTINCT cr.s, d.o, rt.o FROM patient_profile_terms k CROSS JOIN quad cr
    JOIN quad d ON d.s = cr.o AND d.p = k.derived_from
    LEFT JOIN quad rt ON rt.s = d.o AND rt.p = k.retrieved_on
    WHERE cr.p = k.current_revision AND cr.s IN (SELECT record FROM records)),
  hospitals (document, line, shown) AS (
    SELECT DISTINCT g.s,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END || n.lex,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END
        || substr(n.nt, 2, length(n.nt) - 2 - coalesce(length(n.lang) + 1, 0))
    FROM patient_profile_terms k CROSS JOIN quad g
    JOIN quad a ON a.s = g.o AND a.p = k.association
    JOIN quad r ON r.s = a.o AND r.p = k.had_role AND r.o IN (k.author_role, k.custodian_role)
    JOIN quad ag ON ag.s = a.o AND ag.p = k.agent
    JOIN term n ON n.id IN (
      SELECT l.o FROM quad l WHERE l.s = ag.o AND l.p = k.label
      UNION SELECT x.o FROM quad v JOIN quad x ON x.s = v.o AND x.p = k.foaf_name
      WHERE v.s = ag.o AND v.p = k.current_version
        AND NOT EXISTS (SELECT 1 FROM quad l WHERE l.s = ag.o AND l.p = k.label))
    WHERE g.p = k.generated_by AND g.s IN (SELECT document FROM documents)
      AND n.datatype IN ('http://www.w3.org/2001/XMLSchema#string', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#langString')),
  came (record, document, retrieved, hospitals, hospitals_shown) AS (
    SELECT documents.record, documents.document, documents.retrieved,
      (SELECT group_concat(line, ', ' ORDER BY line) FROM hospitals h WHERE h.document = documents.document),
      (SELECT group_concat(shown, ', ' ORDER BY line) FROM hospitals h WHERE h.document = documents.document)
    FROM documents
    UNION ALL
    SELECT record, NULL, NULL, NULL, NULL FROM records
    WHERE record NOT IN (SELECT record FROM documents)),
  stated (record, document, document_shown, retrieved, retrieved_shown, hospitals, hospitals_shown) AS (
    SELECT came.record, d.lex,
      CASE d.kind WHEN 2 THEN d.lex WHEN 3 THEN substr(d.nt, 2, length(d.nt) - 2 - CASE WHEN d.lang IS NOT NULL
        THEN length(d.lang) + 1 WHEN d.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
        ELSE length(d.datatype) + 4 END) END,
      t.lex,
      CASE t.kind WHEN 2 THEN t.lex WHEN 3 THEN substr(t.nt, 2, length(t.nt) - 2 - CASE WHEN t.lang IS NOT NULL
        THEN length(t.lang) + 1 WHEN t.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
        ELSE length(t.datatype) + 4 END) END,
      came.hospitals, came.hospitals_shown
    FROM came LEFT JOIN term d ON d.id = came.document LEFT JOIN term t ON t.id = came.retrieved),
  ids (enterer, patient, related_person, version, type, subject) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#PatientRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RelatedPersonRole>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/version>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>')),
  said (record, recorded, name, name_shown, version, version_shown, related, patient) AS (
    SELECT DISTINCT records.record, r.o = ids.enterer,
      coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, nm.lex, CASE WHEN agt.kind = 2 THEN agt.lex END),
      coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END,
        CASE nm.kind WHEN 2 THEN nm.lex WHEN 3 THEN substr(nm.nt, 2, length(nm.nt) - 2 - CASE WHEN nm.lang IS NOT NULL
        THEN length(nm.lang) + 1 WHEN nm.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
        ELSE length(nm.datatype) + 4 END) END, CASE WHEN agt.kind = 2 THEN agt.lex END),
      v.lex, CASE v.kind WHEN 2 THEN v.lex WHEN 3 THEN substr(v.nt, 2, length(v.nt) - 2 - CASE WHEN v.lang IS NOT NULL
        THEN length(v.lang) + 1 WHEN v.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
        ELSE length(v.datatype) + 4 END) END,
      cap.o = ids.related_person, cap.o = ids.patient
    FROM records CROSS JOIN patient_profile_terms k CROSS JOIN ids
    JOIN quad cr ON cr.s = records.record AND cr.p = k.current_revision
    JOIN quad gb ON gb.s = cr.o AND gb.p = k.generated_by
    JOIN quad a ON a.s = gb.o AND a.p = k.association
    JOIN quad r ON r.s = a.o AND r.p = k.had_role AND r.o IN (k.author_role, ids.enterer)
    JOIN quad ag ON ag.s = a.o AND ag.p = k.agent
    JOIN term agt ON agt.id = ag.o
    LEFT JOIN quad st ON st.s = ag.o AND st.p = ids.type AND st.o = ids.subject
    LEFT JOIN quad l ON l.s = ag.o AND l.p = k.label AND st.s IS NULL
    LEFT JOIN term nm ON nm.id = l.o
    LEFT JOIN quad pv ON pv.s = ag.o AND pv.p = ids.version AND r.o = k.author_role
    LEFT JOIN term v ON v.id = pv.o AND v.kind IN (2, 3)
    LEFT JOIN quad cap ON cap.s = a.o AND cap.p = k.had_role AND cap.o IN (ids.patient, ids.related_person)
      AND r.o = k.author_role
    WHERE nm.id IS NULL OR nm.kind IN (2, 3)),
  parts (record, recorded, line, shown) AS (
    SELECT DISTINCT record, recorded,
      CASE WHEN recorded THEN ', recorded by ' || name ELSE ', asserted by ' || name || coalesce(' (version ' || version || ')', '')
        || CASE WHEN related THEN ' as a related person' WHEN patient AND name <> 'the patient' THEN ' as the patient' ELSE '' END END,
      CASE WHEN recorded THEN ', recorded by ' || name_shown ELSE ', asserted by ' || name_shown
        || coalesce(' (version ' || version_shown || ')', '')
        || CASE WHEN related THEN ' as a related person' WHEN patient AND name <> 'the patient' THEN ' as the patient' ELSE '' END END
    FROM said WHERE name IS NOT NULL),
  made (record, line, shown) AS (
    SELECT record, group_concat(line, '' ORDER BY recorded, line), group_concat(shown, '' ORDER BY recorded, line)
    FROM parts GROUP BY record)
SELECT records.record,
  r.lex || CASE WHEN stated.document_shown IS NULL THEN '' ELSE ' from ' || stated.document END
    || CASE WHEN stated.retrieved_shown IS NULL THEN '' ELSE ', retrieved ' || stated.retrieved END
    || coalesce(', ' || stated.hospitals, '') || coalesce(made.line, ''),
  r.lex || coalesce(' from ' || stated.document_shown, '') || coalesce(', retrieved ' || stated.retrieved_shown, '')
    || coalesce(', ' || stated.hospitals_shown, '') || coalesce(made.shown, '')
FROM records CROSS JOIN stated ON stated.record = records.record JOIN term r ON r.id = records.record
LEFT JOIN made ON made.record = records.record;

-- part: triples
SELECT s, p, o FROM patient_profile_triples
