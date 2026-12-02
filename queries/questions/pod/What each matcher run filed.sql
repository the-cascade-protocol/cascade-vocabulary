WITH
  k (type, matcher_run, started_at, generated_by, added, asserted_judgment, asserted_under, had_member, justification, label,
     storage) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#MatcherRun>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#fileAddedToSet>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#assertedJudgment>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#assertedUnderRuleListVersion>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadMember>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#justification>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/pim/space#storage>'))
SELECT DISTINCT started.nt AS started, run.nt AS run, judgment.nt AS judgment, member.nt AS member,
  member_label.nt AS memberLabel, justification.nt AS justification, under.nt AS ruleListVersion
FROM k CROSS JOIN quad s ON s.p = k.storage
CROSS JOIN term root ON root.id = s.o AND root.kind <> 1
CROSS JOIN quad r ON r.p = k.type AND r.o = k.matcher_run
CROSS JOIN quad g ON g.p = k.generated_by AND g.o = r.s
CROSS JOIN quad fa ON fa.s = g.s AND fa.p = k.added
CROSS JOIN term path ON path.id = fa.o AND path.kind = 3
CROSS JOIN term file ON file.nt = '<' || root.lex || path.lex || '>'
CROSS JOIN quad aj ON aj.g = file.id AND aj.p = k.asserted_judgment
CROSS JOIN quad au ON au.g = file.id AND au.s = aj.s AND au.p = k.asserted_under
CROSS JOIN quad hm ON hm.s = aj.o AND hm.p = k.had_member
CROSS JOIN term run ON run.id = r.s
CROSS JOIN term judgment ON judgment.id = aj.o
CROSS JOIN term member ON member.id = hm.o
CROSS JOIN term under ON under.id = au.o
LEFT JOIN quad st ON st.s = r.s AND st.p = k.started_at
LEFT JOIN term started ON started.id = st.o
LEFT JOIN quad jj ON jj.s = aj.o AND jj.p = k.justification
LEFT JOIN term justification ON justification.id = jj.o
LEFT JOIN quad ml ON ml.s = hm.o AND ml.p = k.label
LEFT JOIN term member_label ON member_label.id = ml.o
ORDER BY started.kind, started.instant, run.kind, run.lex, judgment.kind, judgment.lex, under.kind, under.lex,
  member_label.kind, member_label.lex, member.kind, member.lex
