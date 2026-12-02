WITH
  k (current_revision, generated_by, association, had_role, agent, author_role, label, member, verdict, agreed, counts,
     yes, attributed, type, person, subject, related_person, invalidated, associated, started) AS (
    SELECT (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#currentRevision>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#verdict>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Agreed>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#countsUnderLens>'),
      (SELECT id FROM term WHERE nt = '"true"^^<http://www.w3.org/2001/XMLSchema#boolean>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#Person>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RelatedPerson>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAssociatedWith>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>')),
  chosen (entry, label, record) AS (
    SELECT entry, label, record FROM shown_in_entry shown WHERE record IN (SELECT term FROM asked)
    UNION ALL SELECT entry, label, record FROM shown_in_entry shown WHERE NOT EXISTS (SELECT 1 FROM asked)),
  claimed (entry, entry_label, record, who, how) AS (
    SELECT DISTINCT chosen.entry, chosen.label, chosen.record, ag.o, 'made'
    FROM chosen CROSS JOIN k
    CROSS JOIN quad cr ON cr.s = chosen.record AND cr.p = k.current_revision
    CROSS JOIN quad gb ON gb.s = cr.o AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.association
    CROSS JOIN quad ar ON ar.s = qa.o AND ar.p = k.had_role AND ar.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    UNION
    SELECT DISTINCT chosen.entry, chosen.label, chosen.record, au.o, 'agreed'
    FROM chosen CROSS JOIN k
    CROSS JOIN quad hm ON hm.o = chosen.record AND hm.p = k.member
    CROSS JOIN quad vd ON vd.s = hm.s AND vd.p = k.verdict AND vd.o = k.agreed
    CROSS JOIN quad cn ON cn.s = hm.s AND cn.p = k.counts AND cn.o = k.yes
    CROSS JOIN quad au ON au.s = hm.s AND au.p = k.attributed),
  said (entry, entry_label, record, who, how, name, is_subject) AS (
    SELECT DISTINCT claimed.entry, claimed.entry_label, claimed.record, claimed.who, claimed.how, lb.o, st.s IS NOT NULL
    FROM claimed CROSS JOIN k
    LEFT JOIN quad st ON st.s = claimed.who AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = claimed.who AND lb.p = k.label AND st.s IS NULL
    WHERE EXISTS (SELECT 1 FROM quad ty WHERE ty.s = claimed.who AND ty.p = k.type
                  AND ty.o IN (k.person, k.subject, k.related_person))),
  withdrawals (record, withdrawer, name, is_subject, at) AS (
    SELECT DISTINCT claimed_record.record, wa.o, lb.o, st.s IS NOT NULL, sa.o
    FROM (SELECT DISTINCT record FROM chosen) claimed_record CROSS JOIN k
    CROSS JOIN quad iv ON iv.o = claimed_record.record AND iv.p = k.invalidated
    CROSS JOIN quad wa ON wa.s = iv.s AND wa.p = k.associated
    LEFT JOIN quad st ON st.s = wa.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = wa.o AND lb.p = k.label AND st.s IS NULL
    LEFT JOIN quad sa ON sa.s = iv.s AND sa.p = k.started)
SELECT said.entry AS entry, entry_label.nt AS entryLabel, record.nt AS record, record_label.nt AS recordLabel,
  person.nt AS person,
  coalesce(person_name.nt, CASE WHEN said.is_subject THEN '"the patient"' END) AS personName,
  '"' || said.how || '"' AS how,
  CASE WHEN withdrawer.kind = 2 THEN withdrawer.nt
       ELSE coalesce(withdrawer_name.nt, CASE WHEN withdrawal.is_subject THEN '"the patient"' END) END AS withdrawnBy,
  coalesce(withdrawer_name.nt, CASE WHEN withdrawal.is_subject THEN '"the patient"' END) AS withdrawnByLabel,
  withdrawn_at.nt AS withdrawnAt
FROM said CROSS JOIN k CROSS JOIN term record ON record.id = said.record CROSS JOIN term person ON person.id = said.who
LEFT JOIN term entry_label ON entry_label.id = said.entry_label
LEFT JOIN quad rl ON rl.s = said.record AND rl.p = k.label
LEFT JOIN term record_label ON record_label.id = rl.o
LEFT JOIN term person_name ON person_name.id = said.name
LEFT JOIN withdrawals withdrawal ON withdrawal.record = said.record
LEFT JOIN term withdrawer ON withdrawer.id = withdrawal.withdrawer
LEFT JOIN term withdrawer_name ON withdrawer_name.id = withdrawal.name
LEFT JOIN term withdrawn_at ON withdrawn_at.id = withdrawal.at
ORDER BY entry_label.kind, entry_label.lex, substr(said.entry, 2, length(said.entry) - 2), record.kind, record.lex,
  said.how, CASE WHEN said.is_subject THEN 3 ELSE person_name.kind END,
  CASE WHEN said.is_subject THEN 'the patient' ELSE person_name.lex END, person.kind, person.lex,
  withdrawn_at.kind, withdrawn_at.lex,
  CASE WHEN withdrawer.kind = 2 THEN 2 WHEN withdrawal.is_subject THEN 3 ELSE withdrawer_name.kind END,
  CASE WHEN withdrawer.kind = 2 THEN withdrawer.lex WHEN withdrawal.is_subject THEN 'the patient' ELSE withdrawer_name.lex END,
  CASE WHEN withdrawal.is_subject THEN 3 ELSE withdrawer_name.kind END,
  CASE WHEN withdrawal.is_subject THEN 'the patient' ELSE withdrawer_name.lex END
