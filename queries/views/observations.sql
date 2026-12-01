-- The observations screen: the view as tables, in the parts queries/statements.sql names. `observation` has a row for
-- each entry with a lead, holding what the view states of it, its value as the view writes it; `observation_member` its
-- records; `observation_code` and `observation_code_other_system` its codes; `observation_member_values` each member's
-- current values, with their codes; `observation_member_values_absent` why a member's values hold no value for a
-- property, a row for each reason. The columns that read the labels output, filled by finish, are `observation.label` and `observation_source`.

-- part: tables
CREATE VIEW observation_terms AS SELECT
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>') AS type,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Observation>') AS kind,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#inEntry>') AS in_entry,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#leadMember>') AS lead_member,
  (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>') AS current_version,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#testName>') AS test_name,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#testCode>') AS test_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#testCodeInOtherSystem>') AS test_code_in_other_system,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#resultValueText>') AS value_text,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#resultUnitText>') AS unit_text_of_result,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#resultQuantity>') AS quantity,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#writtenValue>') AS written_value,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#quantityComparator>') AS comparator,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#unitText>') AS unit_text,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ucumUnit>') AS ucum_unit,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#resultClinicallyRelevantTime>') AS performed,
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>') AS label,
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
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>') AS value_absent,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>') AS absent_value_property,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>') AS absent_reason_code,
  (SELECT CASE WHEN count(DISTINCT i.lex) = 1 THEN min(i.lex) END
   FROM quad w JOIN quad x ON x.s = w.s JOIN term i ON i.id = x.o
   WHERE w.p = (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#writtenByQueryPath>')
     AND w.o = (SELECT id FROM term WHERE nt = '"views/observations.rq"')
     AND x.p = (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/solid/terms#instance>')) AS address;

-- `entry` is the entry as the derived state names it, `iri` as the view names it. `sort_key` orders the entries by
-- the day they were about, newest first, then the time as written, newest first, then name and entry, as My
-- observations does. `value` is the value as the view writes it, N-Triples text; each other column is a term's id: the
-- lead member, the name, the unit and the time.
CREATE TABLE observation (
  entry INTEGER PRIMARY KEY,
  iri TEXT NOT NULL UNIQUE,
  sort_key TEXT NOT NULL UNIQUE,
  lead INTEGER NOT NULL,
  name INTEGER,
  value TEXT,
  unit INTEGER,
  performed INTEGER,
  label INTEGER
) STRICT;
CREATE TABLE observation_member (
  entry INTEGER NOT NULL,
  record INTEGER NOT NULL,
  PRIMARY KEY (entry, record)
) STRICT, WITHOUT ROWID;
CREATE INDEX observation_member_record ON observation_member (record);
-- Where each of the entry's records came from, `line` as the list questions show it, `shown` the same in N-Triples.
CREATE TABLE observation_source (
  entry INTEGER NOT NULL,
  line TEXT NOT NULL,
  shown TEXT NOT NULL,
  PRIMARY KEY (entry, line)
) STRICT, WITHOUT ROWID;
CREATE TABLE observation_code (
  entry INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE observation_code_other_system (
  entry INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, code)
) STRICT, WITHOUT ROWID;
-- A member's current values, `node` naming them as the derived state names the entry.
CREATE TABLE observation_member_values (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  node TEXT NOT NULL,
  name INTEGER,
  value_text INTEGER,
  unit_text INTEGER,
  performed INTEGER,
  PRIMARY KEY (entry, member)
) STRICT, WITHOUT ROWID;
CREATE TABLE observation_member_values_code (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE observation_member_values_code_other_system (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
-- Why a member's source says its values hold none for a property, one row for each reason.
CREATE TABLE observation_member_values_absent (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  property INTEGER NOT NULL,
  reason INTEGER NOT NULL,
  PRIMARY KEY (entry, member, property, reason)
) STRICT, WITHOUT ROWID;

-- The statements the view makes, as s, p and o in N-Triples, the entries and the nodes named after them as the
-- derived state names them.
CREATE VIEW observation_triples (s, p, o) AS
WITH
  entries (s, entry) AS (SELECT e.nt, c.entry FROM observation c JOIN term e ON e.id = c.entry),
  members (node, entry, member) AS (SELECT node, entry, member FROM observation_member_values),
  said (s, p, o) AS (
    SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#testName>', c.name FROM entries e JOIN observation c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#testCode>', x.code FROM entries e JOIN observation_code x ON x.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#testCodeInOtherSystem>', x.code FROM entries e JOIN observation_code_other_system x ON x.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#resultUnitText>', c.unit FROM entries e JOIN observation c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#resultClinicallyRelevantTime>', c.performed FROM entries e JOIN observation c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#leadMember>', c.lead FROM entries e JOIN observation c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#entryMember>', m.record FROM entries e JOIN observation_member m ON m.entry = e.entry
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#valuesOfMember>', mv.member FROM members mv
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#testName>', v.name FROM members mv JOIN observation_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#testCode>', x.code FROM members mv JOIN observation_member_values_code x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#testCodeInOtherSystem>', x.code FROM members mv JOIN observation_member_values_code_other_system x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#resultValueText>', v.value_text FROM members mv JOIN observation_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#resultUnitText>', v.unit_text FROM members mv JOIN observation_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#resultClinicallyRelevantTime>', v.performed FROM members mv JOIN observation_member_values v USING (entry, member)
    UNION ALL SELECT DISTINCT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>', x.property
      FROM members mv JOIN observation_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>', x.reason
      FROM members mv JOIN observation_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property),
  made (s, p, o) AS (
    SELECT s, '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>', '<https://ns.cascadeprotocol.org/cascade#Observation>'
    FROM entries
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#resultValueText>', c.value
      FROM entries e JOIN observation c ON c.entry = e.entry WHERE c.value IS NOT NULL
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#memberCurrentValues>', mv.node
      FROM members mv JOIN entries e ON e.entry = mv.entry
    UNION ALL SELECT DISTINCT mv.node, '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>', '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>'
      FROM members mv JOIN observation_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property)
SELECT said.s AS s, said.p AS p, o.nt AS o FROM said CROSS JOIN term o ON o.id = said.o
UNION ALL SELECT s, p, o FROM made;

INSERT INTO sqlite_stat1 (tbl, idx, stat) VALUES
  ('observation', 'sqlite_autoindex_observation_1', '8100 1'),
  ('observation', 'sqlite_autoindex_observation_2', '8100 1'),
  ('observation_code', 'observation_code', '8100 1 1'),
  ('observation_code_other_system', 'observation_code_other_system', '112 1 1'),
  ('observation_member', 'observation_member', '9000 2 1'),
  ('observation_member', 'observation_member_record', '9000 1'),
  ('observation_source', 'observation_source', '9000 2 1'),
  ('observation_member_values', 'observation_member_values', '9000 2 1'),
  ('observation_member_values_absent', 'observation_member_values_absent', '112 1 1 1 1'),
  ('observation_member_values_code', 'observation_member_values_code', '9000 2 1 1'),
  ('observation_member_values_code_other_system', 'observation_member_values_code_other_system', '112 1 1 1');
ANALYZE sqlite_schema;

-- part: fill
CREATE TEMP TABLE IF NOT EXISTS observation_filled (entry INTEGER PRIMARY KEY) STRICT;
DELETE FROM observation_filled;
INSERT INTO observation_filled (entry)
  SELECT term FROM scope
  UNION SELECT q.o FROM observation_terms k CROSS JOIN scope JOIN quad q ON q.s = scope.term AND q.p = k.in_entry
  UNION SELECT entry FROM observation_member WHERE record IN (SELECT term FROM scope)
  UNION SELECT e.o FROM observation_terms k CROSS JOIN scope
    CROSS JOIN quad ag ON ag.o = scope.term AND ag.p = k.agent
    CROSS JOIN quad a ON a.o = ag.s AND a.p = k.association
    CROSS JOIN quad g ON g.o = a.s AND g.p = k.generated_by
    CROSS JOIN quad cr ON cr.o = g.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry
  UNION SELECT e.o FROM observation_terms k CROSS JOIN scope
    CROSS JOIN quad ag ON ag.o = scope.term AND ag.p = k.agent
    CROSS JOIN quad a ON a.o = ag.s AND a.p = k.association
    CROSS JOIN quad g ON g.o = a.s AND g.p = k.generated_by
    CROSS JOIN quad d ON d.o = g.s AND d.p = k.derived_from
    CROSS JOIN quad cr ON cr.o = d.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry
  UNION SELECT e.o FROM observation_terms k CROSS JOIN scope
    CROSS JOIN quad d ON d.o = scope.term AND d.p = k.derived_from
    CROSS JOIN quad cr ON cr.o = d.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry;

DELETE FROM observation WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_member WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_code WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_code_other_system WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_member_values WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_member_values_code WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_member_values_code_other_system WHERE entry IN (SELECT entry FROM observation_filled);
DELETE FROM observation_member_values_absent WHERE entry IN (SELECT entry FROM observation_filled);

CREATE TEMP TABLE IF NOT EXISTS observation_stated (
  entry INTEGER PRIMARY KEY, lead INTEGER, name INTEGER, text INTEGER, text_unit INTEGER, quantity INTEGER,
  performed INTEGER) STRICT;
DELETE FROM observation_stated;
INSERT INTO observation_stated (entry, lead, name, text, text_unit, quantity, performed)
WITH
  entries (entry, lead) AS (
    SELECT DISTINCT r.o, (SELECT min(l.o) FROM quad l WHERE l.s = r.o AND l.p = k.lead_member)
    FROM observation_terms k CROSS JOIN quad r
    WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM observation_filled)
      AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind)),
  led (entry, lead, version) AS (
    SELECT entries.entry, entries.lead,
      (SELECT min(v.o) FROM quad v WHERE v.s = entries.lead AND v.p = k.current_version)
    FROM observation_terms k CROSS JOIN entries WHERE entries.lead IS NOT NULL)
    SELECT led.entry, led.lead,
      (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.test_name),
      (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.value_text),
      (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.unit_text_of_result),
      (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.quantity
         AND EXISTS (SELECT 1 FROM quad w WHERE w.s = x.o AND w.p = k.written_value)),
      (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.performed)
    FROM observation_terms k CROSS JOIN led;

INSERT INTO observation (entry, iri, sort_key, lead, name, value, unit, performed)
WITH
  stated AS (SELECT * FROM observation_stated),
  measured (entry, written, comparator, quantity_unit_text, quantity_ucum) AS (
    SELECT stated.entry,
      (SELECT min(x.o) FROM quad x WHERE x.s = stated.quantity AND x.p = k.written_value),
      (SELECT min(x.o) FROM quad x WHERE x.s = stated.quantity AND x.p = k.comparator),
      (SELECT min(x.o) FROM quad x WHERE x.s = stated.quantity AND x.p = k.unit_text),
      (SELECT min(x.o) FROM quad x WHERE x.s = stated.quantity AND x.p = k.ucum_unit)
    FROM observation_terms k CROSS JOIN stated),
  strings (id, said, lang) AS NOT MATERIALIZED (
    SELECT id, substr(nt, 2, length(nt) - 2 - coalesce(length(lang) + 1, 0)), lang FROM term
    WHERE datatype IN ('http://www.w3.org/2001/XMLSchema#string', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#langString')),
  valued (entry, value, unit) AS (
    SELECT stated.entry,
      CASE
        WHEN w.id IS NOT NULL AND (measured.comparator IS NULL OR c.id IS NOT NULL)
          THEN '"' || coalesce(c.said, '') || w.said || '"'
        ELSE t.nt END,
      coalesce(measured.quantity_unit_text, measured.quantity_ucum, stated.text_unit)
    FROM stated JOIN measured ON measured.entry = stated.entry
    LEFT JOIN strings w ON w.id = measured.written LEFT JOIN strings c ON c.id = measured.comparator
    LEFT JOIN term t ON t.id = stated.text),
  named (entry, iri) AS (
    SELECT stated.entry, CASE WHEN substr(e.lex, 1, 18) = 'urn:cascade:entry:'
                              THEN k.address || '#' || substr(e.lex, 19) ELSE e.lex END
    FROM observation_terms k CROSS JOIN stated CROSS JOIN term e ON e.id = stated.entry),
  timed (entry, day, time) AS (
    SELECT stated.entry, CASE WHEN p.kind IN (2, 3) THEN substr(p.lex, 1, 10) ELSE '' END,
      CASE WHEN p.kind IN (2, 3) THEN p.lex ELSE '' END
    FROM stated LEFT JOIN term p ON p.id = stated.performed)
SELECT stated.entry, '<' || named.iri || '>',
  replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(
    replace(replace(hex(timed.day), '0', 'p'), '1', 'o'), '2', 'n'), '3', 'm'), '4', 'l'), '5', 'k'), '6', 'j'),
    '7', 'i'), '8', 'h'), '9', 'g'), 'A', 'f'), 'B', 'e'), 'C', 'd'), 'D', 'c'), 'E', 'b'), 'F', 'a') || '~'
  || replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(
    replace(replace(hex(timed.time), '0', 'p'), '1', 'o'), '2', 'n'), '3', 'm'), '4', 'l'), '5', 'k'), '6', 'j'),
    '7', 'i'), '8', 'h'), '9', 'g'), 'A', 'f'), 'B', 'e'), 'C', 'd'), 'D', 'c'), 'E', 'b'), 'F', 'a') || '~'
  || CASE WHEN name.id IS NULL THEN '0' ELSE name.kind || hex(coalesce(name.lex, '')) END || '.'
  || '2' || hex(named.iri) || '.',
  stated.lead, stated.name, valued.value, valued.unit, stated.performed
FROM stated JOIN named ON named.entry = stated.entry JOIN valued ON valued.entry = stated.entry
JOIN timed ON timed.entry = stated.entry LEFT JOIN term name ON name.id = stated.name;

INSERT INTO observation_member (entry, record)
SELECT DISTINCT r.o, r.s FROM observation_terms k CROSS JOIN quad r
WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM observation_filled) AND r.o IN (SELECT entry FROM observation)
  AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind);

INSERT INTO observation_code (entry, code)
SELECT DISTINCT c.entry, x.o FROM observation_terms k CROSS JOIN observation c
JOIN quad v ON v.s = c.lead AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.test_code
WHERE c.entry IN (SELECT entry FROM observation_filled);

INSERT INTO observation_code_other_system (entry, code)
SELECT DISTINCT c.entry, x.o FROM observation_terms k CROSS JOIN observation c
JOIN quad v ON v.s = c.lead AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.test_code_in_other_system
WHERE c.entry IN (SELECT entry FROM observation_filled);

INSERT INTO observation_member_values (entry, member, node, name, value_text, unit_text, performed)
WITH
  members (entry, member, version) AS (
    SELECT DISTINCT r.o, r.s, (SELECT min(v.o) FROM quad v WHERE v.s = r.s AND v.p = k.current_version)
    FROM observation_terms k CROSS JOIN quad r
    WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM observation_filled)
      AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind)
      AND EXISTS (SELECT 1 FROM quad v WHERE v.s = r.s AND v.p = k.current_version))
SELECT members.entry, members.member, '<' || e.lex || '-' || sparql_sha256(m.lex) || '>',
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.test_name),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.value_text),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.unit_text_of_result),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.performed)
FROM observation_terms k CROSS JOIN members JOIN term e ON e.id = members.entry JOIN term m ON m.id = members.member;

INSERT INTO observation_member_values_code (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM observation_terms k CROSS JOIN observation_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.test_code
WHERE mv.entry IN (SELECT entry FROM observation_filled);

INSERT INTO observation_member_values_code_other_system (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM observation_terms k CROSS JOIN observation_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.test_code_in_other_system
WHERE mv.entry IN (SELECT entry FROM observation_filled);

INSERT INTO observation_member_values_absent (entry, member, property, reason)
SELECT DISTINCT mv.entry, mv.member, ap.o, ar.o FROM observation_terms k CROSS JOIN observation_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad a ON a.s = v.o AND a.p = k.value_absent
JOIN quad ap ON ap.s = a.o AND ap.p = k.absent_value_property JOIN quad ar ON ar.s = a.o AND ar.p = k.absent_reason_code
WHERE mv.entry IN (SELECT entry FROM observation_filled);

-- part: finish
UPDATE observation SET label = (
  SELECT min(l.o) FROM observation_terms k CROSS JOIN quad l
  WHERE l.s = (SELECT id FROM term WHERE nt = observation.iri) AND l.p = k.label)
WHERE entry IN (SELECT entry FROM observation_filled);

DELETE FROM shown_in_entry WHERE type = '<https://ns.cascadeprotocol.org/cascade#Observation>' AND source IN (SELECT entry FROM observation_filled);
INSERT INTO shown_in_entry (file, type, entry, label, record, source)
SELECT '<' || k.address || '>', '<https://ns.cascadeprotocol.org/cascade#Observation>', e.iri, e.label, m.record, e.entry
FROM observation_terms k CROSS JOIN observation e CROSS JOIN observation_member m ON m.entry = e.entry
WHERE e.entry IN (SELECT entry FROM observation_filled);

DELETE FROM observation_source WHERE entry IN (SELECT entry FROM observation_filled);
INSERT OR IGNORE INTO observation_source (entry, line, shown)
WITH
  records (entry, record) AS (
    SELECT entry, record FROM observation_member WHERE entry IN (SELECT entry FROM observation_filled)),
  documents (record, document, retrieved) AS (
    SELECT DISTINCT cr.s, d.o, rt.o FROM observation_terms k CROSS JOIN quad cr
    JOIN quad d ON d.s = cr.o AND d.p = k.derived_from
    LEFT JOIN quad rt ON rt.s = d.o AND rt.p = k.retrieved_on
    WHERE cr.p = k.current_revision AND cr.s IN (SELECT record FROM records)),
  hospitals (document, line, shown) AS (
    SELECT DISTINCT g.s,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END || n.lex,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END
        || substr(n.nt, 2, length(n.nt) - 2 - coalesce(length(n.lang) + 1, 0))
    FROM observation_terms k CROSS JOIN quad g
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
    FROM records CROSS JOIN observation_terms k CROSS JOIN ids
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
SELECT records.entry,
  r.lex || CASE WHEN stated.document_shown IS NULL THEN '' ELSE ' from ' || stated.document END
    || CASE WHEN stated.retrieved_shown IS NULL THEN '' ELSE ', retrieved ' || stated.retrieved END
    || coalesce(', ' || stated.hospitals, '') || coalesce(made.line, ''),
  r.lex || coalesce(' from ' || stated.document_shown, '') || coalesce(', retrieved ' || stated.retrieved_shown, '')
    || coalesce(', ' || stated.hospitals_shown, '') || coalesce(made.shown, '')
FROM records CROSS JOIN stated ON stated.record = records.record JOIN term r ON r.id = records.record
LEFT JOIN made ON made.record = records.record;

-- part: triples
SELECT s, p, o FROM observation_triples
