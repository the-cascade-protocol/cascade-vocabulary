WITH
  k (type, judgment_class, activity_class, attributed, generated_at, started_at, label, verdict, generated_by,
     qualified_association, agent, had_role, member, from_member, description, replaces, asserted_judgment, asserted_under,
     invalidated, associated, enterer_role, annotation_class, subject, has_target, motivated_by, has_body, rdf_value) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Judgment>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#Activity>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#generatedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#verdict>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#fromMember>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/dc/terms/description>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/dc/terms/replaces>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#assertedJudgment>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#assertedUnderRuleListVersion>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAssociatedWith>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#Annotation>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasTarget>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#motivatedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasBody>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#value>')),
  generated (judgment, author, generation, association, role) AS (
    SELECT DISTINCT j.s, ag.o, ge.o, qa.o, ro.o FROM k CROSS JOIN quad j ON j.p = k.type AND j.o IN (k.judgment_class, k.annotation_class)
    CROSS JOIN quad ge ON ge.s = j.s AND ge.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = ge.o AND qa.p = k.qualified_association
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    CROSS JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o IS NOT k.enterer_role),
  -- A judgment names its maker, a hub every judgment file restates, so a maker is looked up once, not once for each statement of it.
  makers (agent, label, is_subject) AS (
    SELECT DISTINCT m.o, l.o, st.s IS NOT NULL FROM (SELECT DISTINCT q.o FROM k CROSS JOIN quad q ON q.p IN (k.attributed, k.associated)) m CROSS JOIN k
    LEFT JOIN quad st ON st.s = m.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad l ON l.s = m.o AND l.p = k.label AND st.s IS NULL),
  -- What a judgment is about: each member it names, or what a note or a question targets.
  judged_about (judgment, member, about) AS (
    SELECT q.s, q.o, q.o FROM k CROSS JOIN quad q ON q.p = k.member
    UNION
    SELECT q.s, NULL, q.o FROM k CROSS JOIN quad q ON q.p = k.has_target),
  recorders (act, recorder, name, is_subject) AS (
    SELECT DISTINCT qa.s, ag.o, lb.o, st.s IS NOT NULL
    FROM k CROSS JOIN quad qa ON qa.p = k.qualified_association
    CROSS JOIN quad er ON er.s = qa.o AND er.p = k.had_role AND er.o = k.enterer_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL),
  asserting (judgment, assertion, under) AS (
    SELECT DISTINCT an.o, an.s, aun.o FROM k CROSS JOIN quad an ON an.p = k.asserted_judgment
    CROSS JOIN quad aun ON aun.s = an.s AND aun.p = k.asserted_under),
  retracting (activity, author, association, role) AS (
    SELECT DISTINCT rt.s, ag.o, qa.o, ro.o FROM k CROSS JOIN quad rt ON rt.p = k.invalidated
    CROSS JOIN quad qa ON qa.s = rt.s AND qa.p = k.qualified_association
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    CROSS JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o IS NOT k.enterer_role),
  said (judgment, label, made, verdict, author, author_label, generation, association, role, member, member_label,
        from_member, reason, replaces, replaces_label, assertion, asserted_under, retracts, retracts_label, recorder, recorder_name,
        recorder_is_subject, author_is_subject, about, motivation, body_text) AS (
    SELECT DISTINCT j.s, jl.o, ma.o, ve.o, au.o, al.label, g.generation, g.association, g.role, ab.member, ml.o, fm.o, de.o, rp.o, rl.o, an.assertion, an.under,
      NULL, NULL, rc.recorder, rc.name, rc.is_subject, al.is_subject, ab.about, mo.o, tx.o
    FROM k CROSS JOIN quad j ON j.p = k.type AND j.o IN (k.judgment_class, k.annotation_class)
    CROSS JOIN quad au ON au.s = j.s AND au.p = k.attributed
    LEFT JOIN quad ma ON ma.s = j.s AND ma.p = k.generated_at
    LEFT JOIN quad jl ON jl.s = j.s AND jl.p = k.label
    LEFT JOIN makers al ON al.agent = au.o
    LEFT JOIN quad ve ON ve.s = j.s AND ve.p = k.verdict
    LEFT JOIN generated g ON g.judgment = j.s AND g.author = au.o
    LEFT JOIN judged_about ab ON ab.judgment = j.s
    LEFT JOIN quad ml ON ml.s = ab.member AND ml.p = k.label
    LEFT JOIN quad mo ON mo.s = j.s AND mo.p = k.motivated_by
    LEFT JOIN quad hb ON hb.s = j.s AND hb.p = k.has_body
    LEFT JOIN quad tx ON tx.s = hb.o AND tx.p = k.rdf_value
    LEFT JOIN quad fm ON fm.s = j.s AND fm.p = k.from_member
    LEFT JOIN quad de ON de.s = j.s AND de.p = k.description
    LEFT JOIN quad rp ON rp.s = j.s AND rp.p = k.replaces
    LEFT JOIN quad rl ON rl.s = rp.o AND rl.p = k.label
    LEFT JOIN asserting an ON an.judgment = j.s
    LEFT JOIN quad gb ON gb.s = j.s AND gb.p = k.generated_by
    LEFT JOIN recorders rc ON rc.act = gb.o
    UNION ALL
    SELECT DISTINCT j.s, jl.o, ma.o, NULL, au.o, al.label, NULL, r.association, r.role, NULL, NULL, NULL, de.o, NULL, NULL, NULL, NULL,
      rt.o, rtl.o, rc.recorder, rc.name, rc.is_subject, al.is_subject, rt.o, NULL, NULL
    FROM k CROSS JOIN quad j ON j.p = k.type AND j.o = k.activity_class
    CROSS JOIN quad rt ON rt.s = j.s AND rt.p = k.invalidated
    CROSS JOIN quad au ON au.s = j.s AND au.p = k.associated
    LEFT JOIN quad ma ON ma.s = j.s AND ma.p = k.started_at
    LEFT JOIN quad jl ON jl.s = j.s AND jl.p = k.label
    LEFT JOIN makers al ON al.agent = au.o
    LEFT JOIN retracting r ON r.activity = j.s AND r.author = au.o
    LEFT JOIN quad de ON de.s = j.s AND de.p = k.description
    LEFT JOIN quad rtl ON rtl.s = rt.o AND rtl.p = k.label
    LEFT JOIN recorders rc ON rc.act = j.s)
SELECT DISTINCT judgment.nt AS judgment, label.nt AS judgmentLabel, made.nt AS made, verdict.nt AS verdict, author.nt AS author,
  coalesce(author_label.nt, CASE WHEN said.author_is_subject THEN '"the patient"' END) AS authorLabel, role.nt AS role, recorder.nt AS recorder,
  coalesce(recorder_name.nt, CASE WHEN said.recorder_is_subject THEN '"the patient"' END) AS recorderLabel, member.nt AS member, member_label.nt AS memberLabel, from_member.nt AS fromMember,
  reason.nt AS reason, replaces.nt AS replaces, replaces_label.nt AS replacesLabel, retracts.nt AS retracts,
  retracts_label.nt AS retractsLabel, asserted_under.nt AS assertedUnder, about.nt AS about, motivation.nt AS motivation,
  body_text.nt AS text
FROM said CROSS JOIN term judgment ON judgment.id = said.judgment
CROSS JOIN term author ON author.id = said.author
LEFT JOIN term label ON label.id = said.label
LEFT JOIN term made ON made.id = said.made
LEFT JOIN term verdict ON verdict.id = said.verdict
LEFT JOIN term author_label ON author_label.id = said.author_label
LEFT JOIN term role ON role.id = said.role
LEFT JOIN term recorder ON recorder.id = said.recorder
LEFT JOIN term recorder_name ON recorder_name.id = said.recorder_name
LEFT JOIN term member ON member.id = said.member
LEFT JOIN term member_label ON member_label.id = said.member_label
LEFT JOIN term from_member ON from_member.id = said.from_member
LEFT JOIN term reason ON reason.id = said.reason
LEFT JOIN term replaces ON replaces.id = said.replaces
LEFT JOIN term replaces_label ON replaces_label.id = said.replaces_label
LEFT JOIN term retracts ON retracts.id = said.retracts
LEFT JOIN term retracts_label ON retracts_label.id = said.retracts_label
LEFT JOIN term asserted_under ON asserted_under.id = said.asserted_under
LEFT JOIN term about ON about.id = said.about
LEFT JOIN term motivation ON motivation.id = said.motivation
LEFT JOIN term body_text ON body_text.id = said.body_text
ORDER BY made.kind, made.instant, label.kind, label.lex, judgment.kind, judgment.lex, member_label.kind, member_label.lex,
  member.kind, member.lex, role.kind, role.lex, recorder.kind, recorder.lex, replaces.kind, replaces.lex, retracts.kind, retracts.lex,
  asserted_under.kind, asserted_under.lex, about.kind, about.lex
