WITH
  k (type, document_import, hand_entry_session, connect, sync, matcher_run, migration, judgment, annotation, activity, started_at,
     generated_at, generated_by, revision_of, association, had_role, had_plan, agent, label, used, attributed,
     current_version, foaf_name, informed_by, invalidated, associated, had_member, author_role, enterer_role,
     proposer_role, subject) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#DocumentImport>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#HandEntrySession>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ConnectToServer>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#SyncFromAnotherWriter>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#MatcherRun>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RuleListVersionMigration>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Judgment>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#Annotation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#Activity>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#generatedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#revisionOf>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadPlan>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#used>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>'),
      (SELECT id FROM term WHERE nt = '<http://xmlns.com/foaf/0.1/name>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasInformedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAssociatedWith>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#ModelProposerRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>')),
  -- An agent is named by its label, or as the patient where it is the subject.
  recorders (holder, agent, name, name_kind, name_lex) AS (
    SELECT DISTINCT qa.s, ag.o, coalesce(lt.nt, CASE WHEN st.s IS NOT NULL THEN '"the patient"' END),
      coalesce(lt.kind, CASE WHEN st.s IS NOT NULL THEN 3 END), coalesce(lt.lex, CASE WHEN st.s IS NOT NULL THEN 'the patient' END)
    FROM k CROSS JOIN quad er ON er.p = k.had_role AND er.o = k.enterer_role
    CROSS JOIN quad qa ON qa.o = er.s AND qa.p = k.association
    CROSS JOIN quad ag ON ag.s = er.s AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL
    LEFT JOIN term lt ON lt.id = lb.o),
  proposers (holder) AS (
    SELECT DISTINCT qa.s FROM k CROSS JOIN quad pr ON pr.p = k.had_role AND pr.o = k.proposer_role
    CROSS JOIN quad qa ON qa.o = pr.s AND qa.p = k.association),
  acts (act, kind, started) AS (
    SELECT DISTINCT t.s, t.o, st.o FROM k
    CROSS JOIN quad t ON t.p = k.type
      AND t.o IN (k.document_import, k.hand_entry_session, k.connect, k.sync, k.matcher_run, k.migration)
    CROSS JOIN quad st ON st.s = t.s AND st.p = k.started_at),
  authors (act, agent, name, name_kind, name_lex) AS (
    SELECT DISTINCT acts.act, ag.o, coalesce(lt.nt, CASE WHEN st.s IS NOT NULL THEN '"the patient"' END),
      coalesce(lt.kind, CASE WHEN st.s IS NOT NULL THEN 3 END), coalesce(lt.lex, CASE WHEN st.s IS NOT NULL THEN 'the patient' END)
    FROM acts CROSS JOIN k
    CROSS JOIN quad qa ON qa.s = acts.act AND qa.p = k.association
    CROSS JOIN quad ar ON ar.s = qa.o AND ar.p = k.had_role AND ar.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    LEFT JOIN quad st ON st.s = ag.o AND st.p = k.type AND st.o = k.subject
    LEFT JOIN quad lb ON lb.s = ag.o AND lb.p = k.label AND st.s IS NULL
    LEFT JOIN term lt ON lt.id = lb.o),
  hospitals (act, kind, name, name_kind, name_lex) AS (
    SELECT acts.act, acts.kind, nt.nt, nt.kind, nt.lex FROM acts CROSS JOIN k
    CROSS JOIN quad u ON u.s = acts.act AND u.p = k.used
    CROSS JOIN quad a ON a.s = u.o AND a.p = k.attributed
    CROSS JOIN quad l ON l.s = a.o AND l.p = k.label
    CROSS JOIN term nt ON nt.id = l.o
    WHERE acts.kind = k.document_import
    UNION SELECT acts.act, acts.kind, nt.nt, nt.kind, nt.lex FROM acts CROSS JOIN k
    CROSS JOIN quad u ON u.s = acts.act AND u.p = k.used
    CROSS JOIN quad a ON a.s = u.o AND a.p = k.attributed
    CROSS JOIN quad c ON c.s = a.o AND c.p = k.current_version
    CROSS JOIN quad n ON n.s = c.o AND n.p = k.foaf_name
    CROSS JOIN term nt ON nt.id = n.o
    WHERE acts.kind = k.document_import),
  runtimes (act, agent) AS (
    SELECT DISTINCT acts.act, aw.o FROM acts CROSS JOIN k
    CROSS JOIN quad aw ON aw.s = acts.act AND aw.p = k.associated
    CROSS JOIN term at ON at.id = aw.o AND at.kind = 2
    WHERE acts.kind = k.matcher_run),
  adapters (act, adapter) AS (
    SELECT DISTINCT acts.act, pt.lex FROM acts CROSS JOIN k
    CROSS JOIN quad qa ON qa.s = acts.act AND qa.p = k.association
    CROSS JOIN quad hp ON hp.s = qa.o AND hp.p = k.had_plan
    CROSS JOIN quad pl ON pl.s = hp.o AND pl.p = k.label
    CROSS JOIN term pt ON pt.id = pl.o),
  revised (act, records) AS (
    SELECT acts.act, count(DISTINCT rv.o) FROM acts CROSS JOIN k
    CROSS JOIN quad g ON g.o = acts.act AND g.p = k.generated_by
    CROSS JOIN quad rv ON rv.s = g.s AND rv.p = k.revision_of
    GROUP BY acts.act),
  judged (act, started, said_by, generation) AS (
    SELECT DISTINCT j.s, ga.o, at.o, gb.o FROM k
    CROSS JOIN quad j ON j.p = k.type AND j.o IN (k.judgment, k.annotation)
    CROSS JOIN quad ga ON ga.s = j.s AND ga.p = k.generated_at
    CROSS JOIN quad at ON at.s = j.s AND at.p = k.attributed
    LEFT JOIN quad gb ON gb.s = j.s AND gb.p = k.generated_by),
  members (act, records) AS (
    SELECT j.act, count(DISTINCT m.o) FROM (SELECT DISTINCT act FROM judged) j CROSS JOIN k
    CROSS JOIN quad m ON m.s = j.act AND m.p = k.had_member
    GROUP BY j.act),
  retracted (act, started, said_by) AS (
    SELECT DISTINCT r.s, st.o, aw.o FROM k
    CROSS JOIN quad iv ON iv.p = k.invalidated
    CROSS JOIN quad r ON r.s = iv.s AND r.p = k.type AND r.o = k.activity
    CROSS JOIN quad aw ON aw.s = iv.s AND aw.p = k.associated
    CROSS JOIN quad st ON st.s = iv.s AND st.p = k.started_at),
  taken (act, records) AS (
    SELECT r.act, count(DISTINCT iv.o) FROM (SELECT DISTINCT act FROM retracted) r CROSS JOIN k
    CROSS JOIN quad iv ON iv.s = r.act AND iv.p = k.invalidated
    GROUP BY r.act),
  happened (act, started, channel, said_by, said_name, said_kind, said_lex, written_by, written_name, written_kind,
            written_lex, records, cause) AS (
    SELECT acts.act, acts.started,
      CASE WHEN EXISTS (SELECT 1 FROM proposers WHERE proposers.holder = acts.act) THEN 'Model proposal'
        WHEN acts.kind = k.hand_entry_session THEN 'Entered in an app'
        WHEN acts.kind = k.matcher_run THEN 'Matcher'
        WHEN acts.kind = k.connect THEN 'Connect to a server'
        WHEN acts.kind = k.sync THEN 'Sync from another writer'
        WHEN acts.kind = k.migration THEN 'Rule list version migration'
        WHEN ad.adapter = 'fhir-r4' THEN 'FHIR import'
        WHEN ad.adapter = 'ccda' THEN 'C-CDA import'
        ELSE 'Document import' END,
      coalesce(au.agent, rt.agent), coalesce(au.name, ho.name, CASE WHEN rt.agent IS NOT NULL THEN '"Cascade matcher"' END),
      coalesce(au.name_kind, ho.name_kind, CASE WHEN rt.agent IS NOT NULL THEN 3 END),
      coalesce(au.name_lex, ho.name_lex, CASE WHEN rt.agent IS NOT NULL THEN 'Cascade matcher' END),
      rec.agent, rec.name, rec.name_kind, rec.name_lex, rv.records, cs.o
    FROM acts CROSS JOIN k
    LEFT JOIN adapters ad ON ad.act = acts.act
    LEFT JOIN authors au ON au.act = acts.act
    LEFT JOIN runtimes rt ON rt.act = acts.act
    LEFT JOIN hospitals ho ON ho.act = acts.act AND ho.kind = acts.kind AND (au.name IS NULL OR ho.name = au.name)
    LEFT JOIN recorders rec ON rec.holder = acts.act
    LEFT JOIN revised rv ON rv.act = acts.act
    LEFT JOIN quad cs ON cs.s = acts.act AND cs.p = k.informed_by AND acts.kind = k.matcher_run
    UNION ALL
    SELECT judged.act, judged.started,
      CASE WHEN EXISTS (SELECT 1 FROM proposers WHERE proposers.holder = judged.generation) THEN 'Model proposal'
        ELSE 'Entered in an app' END,
      judged.said_by, NULL, NULL, NULL, rec.agent, rec.name, rec.name_kind, rec.name_lex, mb.records, NULL
    FROM judged
    LEFT JOIN recorders rec ON rec.holder = judged.generation
    LEFT JOIN members mb ON mb.act = judged.act
    UNION ALL
    SELECT retracted.act, retracted.started,
      CASE WHEN EXISTS (SELECT 1 FROM proposers WHERE proposers.holder = retracted.act) THEN 'Model proposal'
        ELSE 'Entered in an app' END,
      retracted.said_by, NULL, NULL, NULL, rec.agent, rec.name, rec.name_kind, rec.name_lex, tk.records, NULL
    FROM retracted
    LEFT JOIN recorders rec ON rec.holder = retracted.act
    LEFT JOIN taken tk ON tk.act = retracted.act),
  -- Who said a judgment or a retraction is named here, as recorders names an agent; an act's author was named above.
  named (act, started, channel, said_by, said_name, said_kind, said_lex, written_by, written_name, written_kind,
         written_lex, records, cause) AS (
    SELECT DISTINCT h.act, h.started, h.channel, h.said_by,
      coalesce(h.said_name, lt.nt, CASE WHEN st.s IS NOT NULL THEN '"the patient"' END),
      coalesce(h.said_kind, lt.kind, CASE WHEN st.s IS NOT NULL THEN 3 END),
      coalesce(h.said_lex, lt.lex, CASE WHEN st.s IS NOT NULL THEN 'the patient' END),
      h.written_by, h.written_name, h.written_kind, h.written_lex, h.records, h.cause
    FROM happened h CROSS JOIN k
    LEFT JOIN quad st ON st.s = h.said_by AND st.p = k.type AND st.o = k.subject AND h.said_name IS NULL
    LEFT JOIN quad lb ON lb.s = h.said_by AND lb.p = k.label AND st.s IS NULL AND h.said_name IS NULL
    LEFT JOIN term lt ON lt.id = lb.o)
SELECT DISTINCT started.nt AS started, act.nt AS act, act_label.nt AS actLabel, '"' || named.channel || '"' AS channel,
  said_by.nt AS saidBy, named.said_name AS saidByName, written_by.nt AS writtenDownBy,
  named.written_name AS writtenDownByName,
  '"' || named.records || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS records, cause.nt AS cause
FROM named CROSS JOIN k
CROSS JOIN term started ON started.id = named.started
CROSS JOIN term act ON act.id = named.act
LEFT JOIN quad al ON al.s = named.act AND al.p = k.label
LEFT JOIN term act_label ON act_label.id = al.o
LEFT JOIN term said_by ON said_by.id = named.said_by
LEFT JOIN term written_by ON written_by.id = named.written_by
LEFT JOIN term cause ON cause.id = named.cause
ORDER BY started.kind, started.instant, cause.kind, cause.lex, act.kind, act.lex, named.channel, named.said_kind,
  named.said_lex, said_by.kind, said_by.lex, named.written_kind, named.written_lex, written_by.kind, written_by.lex
