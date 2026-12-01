-- The medications screen: the view as tables, in the parts queries/statements.sql names. `medication` has a row for
-- each entry with a lead, holding what the view states of it; `medication_member` its records; `medication_code`,
-- `medication_ndc` and `medication_intent` its codes and intents; `medication_member_values` each member's current
-- values, with their codes, the reasons they were given for, padded times and structured dosages
-- (`medication_member_values_dosage`, with its route codes and padded bounds, and its dose quantity in its own
-- columns). The columns that read the labels output, filled by finish, are `medication.label` and `medication_source`.
-- `medication_member_values_absent` why a member's values hold no value for a property, a row for each reason.

-- part: tables
CREATE VIEW medication_terms AS SELECT
  (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>') AS type,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#inEntry>') AS in_entry,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#leadMember>') AS lead_member,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#statusFrom>') AS status_from,
  (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>') AS current_version,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>') AS padded,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>') AS padded_property,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>') AS time_as_written,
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
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#PrescribedOrReportedMedication>') AS kind,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#drugName>') AS drug_name,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#rxNormCode>') AS rx_norm_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ndcCode>') AS ndc_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#userSelectedCode>') AS user_selected_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageInstructionText>') AS dosage_instruction_text,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#narrativeText>') AS narrative_text,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#workflowStatus>') AS workflow_status,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#statusLifecycle>') AS status_lifecycle,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#medicationUseEndDate>') AS medication_use_end_date,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>') AS medication_use_start_date,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>') AS prescription_written_date,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#prescribedOrReported>') AS prescribed_or_reported,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageFrom>') AS dosage_from,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDateFrom>') AS medication_use_start_date_from,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDateFrom>') AS prescription_written_date_from,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#reasonCondition>') AS reason_condition,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#reasonCode>') AS reason_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#reasonCodeInOtherSystem>') AS reason_code_in_other_system,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#medicationRequestIntent>') AS medication_request_intent,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#courseOfTherapyType>') AS course_of_therapy_type,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dispenseRequestValidityPeriodStart>') AS dispense_request_validity_period_start,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dispenseRequestValidityPeriodEnd>') AS dispense_request_validity_period_end,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#structuredDosage>') AS structured_dosage,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageDoseQuantity>') AS dosage_dose_quantity,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageRepeatFrequency>') AS dosage_repeat_frequency,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageRepeatPeriod>') AS dosage_repeat_period,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageRepeatPeriodUnit>') AS dosage_repeat_period_unit,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageBoundsPeriodStart>') AS dosage_bounds_period_start,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageBoundsPeriodEnd>') AS dosage_bounds_period_end,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageRouteCode>') AS dosage_route_code,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#dosageRouteCodeInOtherSystem>') AS dosage_route_code_in_other_system,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#decimalValue>') AS decimal_value,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#writtenValue>') AS written_value,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#quantityComparator>') AS quantity_comparator,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ucumUnit>') AS ucum_unit,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#unitText>') AS unit_text,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>') AS value_absent,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>') AS absent_value_property,
  (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>') AS absent_reason_code,
  (SELECT CASE WHEN count(DISTINCT i.lex) = 1 THEN min(i.lex) END
   FROM quad w JOIN quad x ON x.s = w.s JOIN term i ON i.id = x.o
   WHERE w.p = (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#writtenByQueryPath>')
     AND w.o = (SELECT id FROM term WHERE nt = '"views/medications.rq"')
     AND x.p = (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/solid/terms#instance>')) AS address;

-- `entry` is the entry as the derived state names it, `iri` as the view names it. `sort_key` orders the entries by
-- name, then entry, as My active medications and My medication history do. Each other column is a term's id: the
-- lead member, the member status was taken from, the name, the code the source chose, the dosage text (the lead's,
-- else the member chosen for it), the lead's narrative text, the status and its lifecycle class, the end of use, the
-- start of use and the day the prescription was written, and the time as written of each of those three days padded.

CREATE TABLE medication (
  entry INTEGER PRIMARY KEY,
  iri TEXT NOT NULL UNIQUE,
  sort_key TEXT NOT NULL UNIQUE,
  lead INTEGER NOT NULL,
  status_from INTEGER,
  name INTEGER,
  selected INTEGER,
  dosage INTEGER,
  narrative INTEGER,
  status INTEGER,
  lifecycle INTEGER,
  ended INTEGER,
  started INTEGER,
  written INTEGER,
  started_written INTEGER,
  written_written INTEGER,
  ended_written INTEGER,
  label INTEGER
) STRICT;
CREATE TABLE medication_member (
  entry INTEGER NOT NULL,
  record INTEGER NOT NULL,
  PRIMARY KEY (entry, record)
) STRICT, WITHOUT ROWID;
CREATE INDEX medication_member_record ON medication_member (record);
CREATE TABLE medication_code (
  entry INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_ndc (
  entry INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_intent (
  entry INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, code)
) STRICT, WITHOUT ROWID;
-- A member's current values, `node` naming them as the derived state names the entry.
CREATE TABLE medication_member_values (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  node TEXT NOT NULL,
  name INTEGER,
  selected INTEGER,
  status INTEGER,
  dosage INTEGER,
  narrative INTEGER,
  started INTEGER,
  written INTEGER,
  ended INTEGER,
  intent INTEGER,
  request_intent INTEGER,
  course INTEGER,
  validity_start INTEGER,
  validity_end INTEGER,
  PRIMARY KEY (entry, member)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_code (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_ndc (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_reason_condition (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  record INTEGER NOT NULL,
  PRIMARY KEY (entry, member, record)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_reason_code (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_reason_other_system (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_padded (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  property INTEGER NOT NULL,
  written INTEGER NOT NULL,
  PRIMARY KEY (entry, member, property, written)
) STRICT, WITHOUT ROWID;
-- A member's structured dosages, `number` the dosage's place in its source as its node's name gives it, `dosage` the
-- node of the version, `dose_written` null when the dosage states no dose quantity with a number as typed and as
-- written.
CREATE TABLE medication_member_values_dosage (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  dosage INTEGER NOT NULL,
  number TEXT NOT NULL,
  frequency INTEGER,
  period INTEGER,
  period_unit INTEGER,
  bounds_start INTEGER,
  bounds_end INTEGER,
  dose_decimal INTEGER,
  dose_written INTEGER,
  dose_comparator INTEGER,
  dose_ucum INTEGER,
  dose_unit_text INTEGER,
  PRIMARY KEY (entry, member, dosage)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_dosage_route (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  dosage INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, dosage, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_dosage_route_other_system (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  dosage INTEGER NOT NULL,
  code INTEGER NOT NULL,
  PRIMARY KEY (entry, member, dosage, code)
) STRICT, WITHOUT ROWID;
CREATE TABLE medication_member_values_dosage_padded (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  dosage INTEGER NOT NULL,
  property INTEGER NOT NULL,
  written INTEGER NOT NULL,
  PRIMARY KEY (entry, member, dosage, property, written)
) STRICT, WITHOUT ROWID;
-- Why a member's source says its values hold none for a property, one row for each reason.
CREATE TABLE medication_member_values_absent (
  entry INTEGER NOT NULL,
  member INTEGER NOT NULL,
  property INTEGER NOT NULL,
  reason INTEGER NOT NULL,
  PRIMARY KEY (entry, member, property, reason)
) STRICT, WITHOUT ROWID;
-- Where each of the entry's records came from, `line` as the list questions show it, `shown` the same in N-Triples.
CREATE TABLE medication_source (
  entry INTEGER NOT NULL,
  line TEXT NOT NULL,
  shown TEXT NOT NULL,
  PRIMARY KEY (entry, line)
) STRICT, WITHOUT ROWID;

-- The statements the view makes, as s, p and o in N-Triples, the entries and the nodes named after them as the
-- derived state names them.
CREATE VIEW medication_triples (s, p, o) AS
WITH
  entries (s, entry) AS (SELECT e.nt, c.entry FROM medication c JOIN term e ON e.id = c.entry),
  members (s, node, entry, member) AS (SELECT mv.node, mv.node, mv.entry, mv.member FROM medication_member_values mv),
  dosages (node, quantity, entry, member, dosage, frequency, period, period_unit, bounds_start, bounds_end, dose_decimal, dose_written,
           dose_comparator, dose_ucum, dose_unit_text) AS (
    SELECT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-dosage-' || v.number || '>',
           '<' || substr(mv.node, 2, length(mv.node) - 2) || '-dosage-' || v.number || '-dose-quantity>',
           v.entry, v.member, v.dosage, v.frequency, v.period, v.period_unit, v.bounds_start, v.bounds_end, v.dose_decimal,
           v.dose_written, v.dose_comparator, v.dose_ucum, v.dose_unit_text
    FROM members mv JOIN medication_member_values_dosage v ON v.entry = mv.entry AND v.member = mv.member),
  said (s, p, o) AS (
    SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#drugName>', c.name FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#userSelectedCode>', c.selected FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#dosageInstructionText>', c.dosage FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#narrativeText>', c.narrative FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#workflowStatus>', c.status FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#lifecycle>', c.lifecycle FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#medicationUseEndDate>', c.ended FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>', c.started FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>', c.written FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#rxNormCode>', x.code FROM entries e JOIN medication_code x ON x.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#ndcCode>', x.code FROM entries e JOIN medication_ndc x ON x.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#prescribedOrReported>', x.code FROM entries e JOIN medication_intent x ON x.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#leadMember>', c.lead FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#statusFrom>', c.status_from FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#entryMember>', m.record FROM entries e JOIN medication_member m ON m.entry = e.entry
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#valuesOfMember>', mv.member FROM members mv
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#drugName>', v.name FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#userSelectedCode>', v.selected FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#workflowStatus>', v.status FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#dosageInstructionText>', v.dosage FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#narrativeText>', v.narrative FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>', v.started FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>', v.written FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#medicationUseEndDate>', v.ended FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#prescribedOrReported>', v.intent FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#medicationRequestIntent>', v.request_intent FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#courseOfTherapyType>', v.course FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#dispenseRequestValidityPeriodStart>', v.validity_start FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#dispenseRequestValidityPeriodEnd>', v.validity_end FROM members mv JOIN medication_member_values v USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#rxNormCode>', x.code FROM members mv JOIN medication_member_values_code x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#ndcCode>', x.code FROM members mv JOIN medication_member_values_ndc x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#reasonCondition>', x.record FROM members mv JOIN medication_member_values_reason_condition x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#reasonCode>', x.code FROM members mv JOIN medication_member_values_reason_code x USING (entry, member)
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#reasonCodeInOtherSystem>', x.code FROM members mv JOIN medication_member_values_reason_other_system x USING (entry, member)
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageRepeatFrequency>', d.frequency FROM dosages d
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageRepeatPeriod>', d.period FROM dosages d
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageRepeatPeriodUnit>', d.period_unit FROM dosages d
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageBoundsPeriodStart>', d.bounds_start FROM dosages d
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageBoundsPeriodEnd>', d.bounds_end FROM dosages d
    UNION ALL SELECT d.quantity, '<https://ns.cascadeprotocol.org/cascade#decimalValue>', d.dose_decimal FROM dosages d
    UNION ALL SELECT d.quantity, '<https://ns.cascadeprotocol.org/cascade#writtenValue>', d.dose_written FROM dosages d
    UNION ALL SELECT d.quantity, '<https://ns.cascadeprotocol.org/cascade#quantityComparator>', d.dose_comparator FROM dosages d
    UNION ALL SELECT d.quantity, '<https://ns.cascadeprotocol.org/cascade#ucumUnit>', d.dose_ucum FROM dosages d
    UNION ALL SELECT d.quantity, '<https://ns.cascadeprotocol.org/cascade#unitText>', d.dose_unit_text FROM dosages d
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageRouteCode>', x.code
      FROM dosages d JOIN medication_member_values_dosage_route x USING (entry, member, dosage)
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageRouteCodeInOtherSystem>', x.code
      FROM dosages d JOIN medication_member_values_dosage_route_other_system x USING (entry, member, dosage)
    UNION ALL SELECT '<' || substr(d.node, 2, length(d.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>', x.property
      FROM dosages d JOIN medication_member_values_dosage_padded x USING (entry, member, dosage) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(d.node, 2, length(d.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>', x.written
      FROM dosages d JOIN medication_member_values_dosage_padded x USING (entry, member, dosage) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>', x.property
      FROM members mv JOIN medication_member_values_padded x USING (entry, member) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>', x.written
      FROM members mv JOIN medication_member_values_padded x USING (entry, member) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseStartDate>',
                     '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>', c.started_written
      FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-prescriptionWrittenDate>',
                     '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>', c.written_written
      FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseEndDate>',
                     '<https://ns.cascadeprotocol.org/cascade#timeAsWritten>', c.ended_written
      FROM entries e JOIN medication c ON c.entry = e.entry
    UNION ALL SELECT DISTINCT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#absentValueProperty>', x.property
      FROM members mv JOIN medication_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property
    UNION ALL SELECT '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>',
                     '<https://ns.cascadeprotocol.org/cascade#absentReasonCode>', x.reason
      FROM members mv JOIN medication_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property),
  made (s, p, o) AS (
    SELECT s, '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>', '<https://ns.cascadeprotocol.org/cascade#PrescribedOrReportedMedication>'
    FROM entries
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#memberCurrentValues>', mv.node
      FROM members mv JOIN entries e ON e.entry = mv.entry
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#structuredDosage>', d.node
      FROM members mv JOIN dosages d ON d.entry = mv.entry AND d.member = mv.member
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#dosageDoseQuantity>', d.quantity FROM dosages d WHERE d.dose_written IS NOT NULL
    UNION ALL SELECT d.node, '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>', '<' || substr(d.node, 2, length(d.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>'
      FROM dosages d JOIN medication_member_values_dosage_padded x USING (entry, member, dosage) JOIN term p ON p.id = x.property
    UNION ALL SELECT mv.node, '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>',
                     '<' || substr(mv.node, 2, length(mv.node) - 2) || '-padded-' || CASE WHEN instr(p.lex, '#') > 0
                       THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>'
      FROM members mv JOIN medication_member_values_padded x USING (entry, member) JOIN term p ON p.id = x.property
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>', '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseStartDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.started_written IS NOT NULL
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseStartDate>',
                     '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>', '<https://ns.cascadeprotocol.org/cascade#medicationUseStartDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.started_written IS NOT NULL
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>', '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-prescriptionWrittenDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.written_written IS NOT NULL
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-prescriptionWrittenDate>',
                     '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>', '<https://ns.cascadeprotocol.org/cascade#prescriptionWrittenDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.written_written IS NOT NULL
    UNION ALL SELECT e.s, '<https://ns.cascadeprotocol.org/cascade#paddedDateTime>', '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseEndDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.ended_written IS NOT NULL
    UNION ALL SELECT '<' || substr(e.s, 2, length(e.s) - 2) || '-padded-medicationUseEndDate>',
                     '<https://ns.cascadeprotocol.org/cascade#paddedDateTimeProperty>', '<https://ns.cascadeprotocol.org/cascade#medicationUseEndDate>'
      FROM entries e JOIN medication c ON c.entry = e.entry WHERE c.ended_written IS NOT NULL
    UNION ALL SELECT DISTINCT mv.node, '<https://ns.cascadeprotocol.org/cascade#valueAbsentForReason>', '<' || substr(mv.node, 2, length(mv.node) - 2) || '-absent-' || CASE WHEN instr(p.lex, '#') > 0 THEN substr(p.lex, instr(p.lex, '#') + 1) ELSE '' END || '>'
      FROM members mv JOIN medication_member_values_absent x USING (entry, member) JOIN term p ON p.id = x.property)
SELECT said.s AS s, said.p AS p, o.nt AS o FROM said JOIN term o ON o.id = said.o
UNION ALL SELECT s, p, o FROM made;

INSERT INTO sqlite_stat1 (tbl, idx, stat) VALUES
  ('medication', 'sqlite_autoindex_medication_1', '1500 1'),
  ('medication', 'sqlite_autoindex_medication_2', '1500 1'),
  ('medication_code', 'medication_code', '1500 1 1'),
  ('medication_intent', 'medication_intent', '1500 1 1'),
  ('medication_member', 'medication_member', '1500 1 1'),
  ('medication_member', 'medication_member_record', '1500 1'),
  ('medication_member_values', 'medication_member_values', '1500 1 1'),
  ('medication_member_values_absent', 'medication_member_values_absent', '112 1 1 1 1'),
  ('medication_member_values_code', 'medication_member_values_code', '1500 1 1 1'),
  ('medication_member_values_dosage', 'medication_member_values_dosage', '112 1 1 1 1'),
  ('medication_member_values_dosage_padded', 'medication_member_values_dosage_padded', '112 1 1 1 1 1'),
  ('medication_member_values_dosage_route', 'medication_member_values_dosage_route', '112 1 1 1 1'),
  ('medication_member_values_dosage_route_other_system', 'medication_member_values_dosage_route_other_system', '112 1 1 1 1'),
  ('medication_member_values_ndc', 'medication_member_values_ndc', '112 1 1 1'),
  ('medication_member_values_padded', 'medication_member_values_padded', '112 1 1 1 1'),
  ('medication_member_values_reason_code', 'medication_member_values_reason_code', '112 1 1 1'),
  ('medication_member_values_reason_condition', 'medication_member_values_reason_condition', '112 1 1 1'),
  ('medication_member_values_reason_other_system', 'medication_member_values_reason_other_system', '112 1 1 1'),
  ('medication_ndc', 'medication_ndc', '112 1 1'),
  ('medication_source', 'medication_source', '1500 1 1');
ANALYZE sqlite_schema;

-- part: fill
CREATE TEMP TABLE IF NOT EXISTS medication_filled (entry INTEGER PRIMARY KEY) STRICT;
DELETE FROM medication_filled;
INSERT INTO medication_filled (entry)
  SELECT term FROM scope
  UNION SELECT q.o FROM medication_terms k CROSS JOIN scope JOIN quad q ON q.s = scope.term AND q.p = k.in_entry
  UNION SELECT entry FROM medication_member WHERE record IN (SELECT term FROM scope)
  UNION SELECT e.o FROM medication_terms k CROSS JOIN scope
    CROSS JOIN quad ag ON ag.o = scope.term AND ag.p = k.agent
    CROSS JOIN quad a ON a.o = ag.s AND a.p = k.association
    CROSS JOIN quad g ON g.o = a.s AND g.p = k.generated_by
    CROSS JOIN quad cr ON cr.o = g.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry
  UNION SELECT e.o FROM medication_terms k CROSS JOIN scope
    CROSS JOIN quad ag ON ag.o = scope.term AND ag.p = k.agent
    CROSS JOIN quad a ON a.o = ag.s AND a.p = k.association
    CROSS JOIN quad g ON g.o = a.s AND g.p = k.generated_by
    CROSS JOIN quad d ON d.o = g.s AND d.p = k.derived_from
    CROSS JOIN quad cr ON cr.o = d.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry
  UNION SELECT e.o FROM medication_terms k CROSS JOIN scope
    CROSS JOIN quad d ON d.o = scope.term AND d.p = k.derived_from
    CROSS JOIN quad cr ON cr.o = d.s AND cr.p = k.current_revision
    CROSS JOIN quad e ON e.s = cr.s AND e.p = k.in_entry;

DELETE FROM medication WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_code WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_ndc WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_intent WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_code WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_ndc WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_reason_condition WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_reason_code WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_reason_other_system WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_padded WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_dosage WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_dosage_route WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_dosage_route_other_system WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_dosage_padded WHERE entry IN (SELECT entry FROM medication_filled);
DELETE FROM medication_member_values_absent WHERE entry IN (SELECT entry FROM medication_filled);

CREATE TEMP TABLE IF NOT EXISTS medication_stated (
  entry INTEGER PRIMARY KEY, lead INTEGER, status_from INTEGER, name INTEGER, selected INTEGER, dosage INTEGER, narrative INTEGER, status INTEGER, lifecycle INTEGER, ended INTEGER, started INTEGER, written INTEGER, started_written INTEGER, written_written INTEGER, ended_written INTEGER) STRICT;
DELETE FROM medication_stated;
INSERT INTO medication_stated (entry, lead, status_from, name, selected, dosage, narrative, status, lifecycle, ended, started, written, started_written, written_written, ended_written)
WITH
  entries (entry, lead) AS (
    SELECT DISTINCT r.o, (SELECT min(l.o) FROM quad l WHERE l.s = r.o AND l.p = k.lead_member)
    FROM medication_terms k CROSS JOIN quad r
    WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM medication_filled)
      AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind)),
  led (entry, lead, version) AS (
    SELECT entries.entry, entries.lead,
      (SELECT min(v.o) FROM quad v WHERE v.s = entries.lead AND v.p = k.current_version)
    FROM medication_terms k CROSS JOIN entries WHERE entries.lead IS NOT NULL)
SELECT led.entry, led.lead,
  (SELECT min(f.o) FROM quad f WHERE f.s = led.entry AND f.p = k.status_from
         AND EXISTS (SELECT 1 FROM quad v JOIN quad x ON x.s = v.o AND x.p = k.workflow_status
                     WHERE v.s = f.o AND v.p = k.current_version)),
  (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.drug_name),
  (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.user_selected_code),
  coalesce((SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.dosage_instruction_text),
    (SELECT min(x.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad x ON x.s = v.o AND x.p = k.dosage_instruction_text WHERE f.s = led.entry AND f.p = k.dosage_from)),
  (SELECT min(x.o) FROM quad x WHERE x.s = led.version AND x.p = k.narrative_text),
  (SELECT min(x.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad x ON x.s = v.o AND x.p = k.workflow_status WHERE f.s = led.entry AND f.p = k.status_from),
  (SELECT min(x.o) FROM quad x WHERE x.s = led.entry AND x.p = k.status_lifecycle),
  (SELECT min(x.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad x ON x.s = v.o AND x.p = k.medication_use_end_date WHERE f.s = led.entry AND f.p = k.status_from),
  (SELECT min(x.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad x ON x.s = v.o AND x.p = k.medication_use_start_date WHERE f.s = led.entry AND f.p = k.medication_use_start_date_from),
  (SELECT min(x.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad x ON x.s = v.o AND x.p = k.prescription_written_date WHERE f.s = led.entry AND f.p = k.prescription_written_date_from),
  (SELECT min(w.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad d ON d.s = v.o AND d.p = k.padded
       JOIN quad dp ON dp.s = d.o AND dp.p = k.padded_property AND dp.o = k.medication_use_start_date
       JOIN quad w ON w.s = d.o AND w.p = k.time_as_written WHERE f.s = led.entry AND f.p = k.medication_use_start_date_from),
  (SELECT min(w.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad d ON d.s = v.o AND d.p = k.padded
       JOIN quad dp ON dp.s = d.o AND dp.p = k.padded_property AND dp.o = k.prescription_written_date
       JOIN quad w ON w.s = d.o AND w.p = k.time_as_written WHERE f.s = led.entry AND f.p = k.prescription_written_date_from),
  (SELECT min(w.o) FROM quad f JOIN quad v ON v.s = f.o AND v.p = k.current_version
       JOIN quad d ON d.s = v.o AND d.p = k.padded
       JOIN quad dp ON dp.s = d.o AND dp.p = k.padded_property AND dp.o = k.medication_use_end_date
       JOIN quad w ON w.s = d.o AND w.p = k.time_as_written WHERE f.s = led.entry AND f.p = k.status_from)
FROM medication_terms k CROSS JOIN led;

INSERT INTO medication (entry, iri, sort_key, lead, status_from, name, selected, dosage, narrative, status, lifecycle, ended, started, written, started_written, written_written, ended_written)
WITH
  named (entry, iri) AS (
    SELECT stated.entry, CASE WHEN substr(e.lex, 1, 18) = 'urn:cascade:entry:'
                              THEN k.address || '#' || substr(e.lex, 19) ELSE e.lex END
    FROM medication_terms k CROSS JOIN medication_stated stated CROSS JOIN term e ON e.id = stated.entry)
SELECT stated.entry, '<' || named.iri || '>',
  CASE WHEN t_name.id IS NULL THEN '0' ELSE t_name.kind || hex(coalesce(t_name.lex, '')) END || '.' || '2' || hex(named.iri) || '.',
  stated.lead, stated.status_from, stated.name, stated.selected, stated.dosage, stated.narrative, stated.status, stated.lifecycle, stated.ended, stated.started, stated.written, stated.started_written, stated.written_written, stated.ended_written
FROM medication_stated stated JOIN named ON named.entry = stated.entry
LEFT JOIN term t_name ON t_name.id = stated.name;

INSERT INTO medication_member (entry, record)
SELECT DISTINCT r.o, r.s FROM medication_terms k CROSS JOIN quad r
WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM medication_filled) AND r.o IN (SELECT entry FROM medication)
  AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind);

INSERT INTO medication_code (entry, code)
SELECT DISTINCT c.entry, x.o FROM medication_terms k CROSS JOIN medication c
JOIN quad v ON v.s = c.lead AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.rx_norm_code
WHERE c.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_ndc (entry, code)
SELECT DISTINCT c.entry, x.o FROM medication_terms k CROSS JOIN medication c
JOIN quad v ON v.s = c.lead AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.ndc_code
WHERE c.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_intent (entry, code)
SELECT DISTINCT m.entry, x.o FROM medication_terms k CROSS JOIN medication_member m
JOIN quad v ON v.s = m.record AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.prescribed_or_reported
WHERE m.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values (entry, member, node, name, selected, status, dosage, narrative, started, written, ended, intent,
                                      request_intent, course, validity_start, validity_end)
WITH members (entry, member, version) AS (
  SELECT DISTINCT r.o, r.s, (SELECT min(v.o) FROM quad v WHERE v.s = r.s AND v.p = k.current_version)
  FROM medication_terms k CROSS JOIN quad r
  WHERE r.p = k.in_entry AND r.o IN (SELECT entry FROM medication_filled)
    AND EXISTS (SELECT 1 FROM quad t WHERE t.s = r.s AND t.p = k.type AND t.o = k.kind)
    AND EXISTS (SELECT 1 FROM quad v WHERE v.s = r.s AND v.p = k.current_version))
SELECT members.entry, members.member, '<' || e.lex || '-' || sparql_sha256(m.lex) || '>',
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.drug_name),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.user_selected_code),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.workflow_status),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.dosage_instruction_text),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.narrative_text),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.medication_use_start_date),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.prescription_written_date),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.medication_use_end_date),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.prescribed_or_reported),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.medication_request_intent),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.course_of_therapy_type),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.dispense_request_validity_period_start),
  (SELECT min(x.o) FROM quad x WHERE x.s = members.version AND x.p = k.dispense_request_validity_period_end)
FROM medication_terms k CROSS JOIN members JOIN term e ON e.id = members.entry JOIN term m ON m.id = members.member;

INSERT INTO medication_member_values_code (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.rx_norm_code
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_ndc (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.ndc_code
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_reason_condition (entry, member, record)
SELECT DISTINCT mv.entry, mv.member, x.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.reason_condition
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_reason_code (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.reason_code
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_reason_other_system (entry, member, code)
SELECT DISTINCT mv.entry, mv.member, x.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad x ON x.s = v.o AND x.p = k.reason_code_in_other_system
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_padded (entry, member, property, written)
SELECT DISTINCT mv.entry, mv.member, dp.o, w.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad d ON d.s = v.o AND d.p = k.padded
JOIN quad dp ON dp.s = d.o AND dp.p = k.padded_property JOIN quad w ON w.s = d.o AND w.p = k.time_as_written
WHERE mv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_dosage (entry, member, dosage, number, frequency, period, period_unit, bounds_start, bounds_end,
                                             dose_decimal, dose_written, dose_comparator, dose_ucum, dose_unit_text)
WITH dosages (entry, member, dosage, number, quantity) AS (
  SELECT DISTINCT mv.entry, mv.member, d.o,
    CASE WHEN instr(dt.lex, '#dosage-') > 0 THEN substr(dt.lex, instr(dt.lex, '#dosage-') + 8) ELSE '' END,
    (SELECT min(q.o) FROM quad q WHERE q.s = d.o AND q.p = k.dosage_dose_quantity
       AND EXISTS (SELECT 1 FROM quad x WHERE x.s = q.o AND x.p = k.decimal_value)
       AND EXISTS (SELECT 1 FROM quad x WHERE x.s = q.o AND x.p = k.written_value))
  FROM medication_terms k CROSS JOIN medication_member_values mv
  JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad d ON d.s = v.o AND d.p = k.structured_dosage
  JOIN term dt ON dt.id = d.o
  WHERE mv.entry IN (SELECT entry FROM medication_filled))
SELECT dosages.entry, dosages.member, dosages.dosage, dosages.number,
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.dosage AND x.p = k.dosage_repeat_frequency),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.dosage AND x.p = k.dosage_repeat_period),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.dosage AND x.p = k.dosage_repeat_period_unit),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.dosage AND x.p = k.dosage_bounds_period_start),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.dosage AND x.p = k.dosage_bounds_period_end),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.quantity AND x.p = k.decimal_value),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.quantity AND x.p = k.written_value),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.quantity AND x.p = k.quantity_comparator),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.quantity AND x.p = k.ucum_unit),
  (SELECT min(x.o) FROM quad x WHERE x.s = dosages.quantity AND x.p = k.unit_text)
FROM medication_terms k CROSS JOIN dosages;

INSERT INTO medication_member_values_dosage_route (entry, member, dosage, code)
SELECT DISTINCT dv.entry, dv.member, dv.dosage, x.o FROM medication_terms k CROSS JOIN medication_member_values_dosage dv
JOIN quad x ON x.s = dv.dosage AND x.p = k.dosage_route_code
WHERE dv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_dosage_route_other_system (entry, member, dosage, code)
SELECT DISTINCT dv.entry, dv.member, dv.dosage, x.o FROM medication_terms k CROSS JOIN medication_member_values_dosage dv
JOIN quad x ON x.s = dv.dosage AND x.p = k.dosage_route_code_in_other_system
WHERE dv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_dosage_padded (entry, member, dosage, property, written)
SELECT DISTINCT dv.entry, dv.member, dv.dosage, dp.o, w.o FROM medication_terms k CROSS JOIN medication_member_values_dosage dv
JOIN quad d ON d.s = dv.dosage AND d.p = k.padded JOIN quad dp ON dp.s = d.o AND dp.p = k.padded_property
JOIN quad w ON w.s = d.o AND w.p = k.time_as_written
WHERE dv.entry IN (SELECT entry FROM medication_filled);

INSERT INTO medication_member_values_absent (entry, member, property, reason)
SELECT DISTINCT mv.entry, mv.member, ap.o, ar.o FROM medication_terms k CROSS JOIN medication_member_values mv
JOIN quad v ON v.s = mv.member AND v.p = k.current_version JOIN quad a ON a.s = v.o AND a.p = k.value_absent
JOIN quad ap ON ap.s = a.o AND ap.p = k.absent_value_property JOIN quad ar ON ar.s = a.o AND ar.p = k.absent_reason_code
WHERE mv.entry IN (SELECT entry FROM medication_filled);

-- part: finish
UPDATE medication SET label = (
  SELECT min(l.o) FROM medication_terms k CROSS JOIN quad l
  WHERE l.s = (SELECT id FROM term WHERE nt = medication.iri) AND l.p = k.label)
WHERE entry IN (SELECT entry FROM medication_filled);

DELETE FROM shown_in_entry WHERE type = '<https://ns.cascadeprotocol.org/cascade#PrescribedOrReportedMedication>' AND source IN (SELECT entry FROM medication_filled);
INSERT INTO shown_in_entry (file, type, entry, label, record, source)
SELECT '<' || k.address || '>', '<https://ns.cascadeprotocol.org/cascade#PrescribedOrReportedMedication>', e.iri, e.label, m.record, e.entry
FROM medication_terms k CROSS JOIN medication e CROSS JOIN medication_member m ON m.entry = e.entry
WHERE e.entry IN (SELECT entry FROM medication_filled);

DELETE FROM medication_source WHERE entry IN (SELECT entry FROM medication_filled);
INSERT OR IGNORE INTO medication_source (entry, line, shown)
WITH
  records (entry, record) AS (
    SELECT entry, record FROM medication_member WHERE entry IN (SELECT entry FROM medication_filled)),
  documents (record, document, retrieved) AS (
    SELECT DISTINCT cr.s, d.o, rt.o FROM medication_terms k CROSS JOIN quad cr
    JOIN quad d ON d.s = cr.o AND d.p = k.derived_from
    LEFT JOIN quad rt ON rt.s = d.o AND rt.p = k.retrieved_on
    WHERE cr.p = k.current_revision AND cr.s IN (SELECT record FROM records)),
  hospitals (document, line, shown) AS (
    SELECT DISTINCT g.s,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END || n.lex,
      CASE WHEN r.o = k.author_role THEN 'written by ' ELSE 'kept by ' END
        || substr(n.nt, 2, length(n.nt) - 2 - coalesce(length(n.lang) + 1, 0))
    FROM medication_terms k CROSS JOIN quad g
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
    FROM records CROSS JOIN medication_terms k CROSS JOIN ids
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
SELECT s, p, o FROM medication_triples
