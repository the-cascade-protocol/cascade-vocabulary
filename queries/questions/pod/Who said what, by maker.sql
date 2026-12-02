WITH
  k (type, revision_of, generated_by, derived_from, qualified_association, agent, had_role, author_role, enterer_role, verdict, agreed,
     declined, same, different, from_member, attributed, associated, invalidated, judgment_class, annotation_class, label, version,
     current_version, relationship, subject, related_person, organization, software_agent) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#revisionOf>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasGeneratedBy>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasDerivedFrom>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#agent>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#AuthorRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#EntererRole>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#verdict>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Agreed>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Declined>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Same>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Different>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#fromMember>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAttributedTo>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAssociatedWith>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Judgment>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#Annotation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/version>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/hasCurrentVersion>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#relationshipToSubject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#RelatedPerson>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Organization>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#SoftwareAgent>')),
  acted (maker, what, thing) AS (
    SELECT ag.o, 'said', rv.o
    FROM k CROSS JOIN quad rv ON rv.p = k.revision_of
    CROSS JOIN quad gb ON gb.s = rv.s AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.qualified_association
    CROSS JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    UNION
    SELECT ag.o, 'said', rv.o
    FROM k CROSS JOIN quad rv ON rv.p = k.revision_of
    CROSS JOIN quad df ON df.s = rv.s AND df.p = k.derived_from
    CROSS JOIN quad gb ON gb.s = df.o AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.qualified_association
    CROSS JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    UNION
    SELECT au.o, 'agreed', v.s
    FROM k CROSS JOIN quad v ON v.p = k.verdict AND v.o = k.agreed
    CROSS JOIN quad au ON au.s = v.s AND au.p = k.attributed
    UNION
    SELECT au.o, 'declined', v.s
    FROM k CROSS JOIN quad v ON v.p = k.verdict AND v.o = k.declined
    CROSS JOIN quad au ON au.s = v.s AND au.p = k.attributed
    UNION
    SELECT au.o, 'linked', fm.s
    FROM k CROSS JOIN quad fm ON fm.p = k.from_member
    CROSS JOIN quad au ON au.s = fm.s AND au.p = k.attributed
    UNION
    SELECT au.o, 'noted', n.s
    FROM k CROSS JOIN quad n ON n.p = k.type AND n.o = k.annotation_class
    CROSS JOIN quad au ON au.s = n.s AND au.p = k.attributed
    UNION
    SELECT au.o, 'joined', v.s
    FROM k CROSS JOIN quad v ON v.p = k.verdict AND v.o IN (k.same, k.different)
    CROSS JOIN quad au ON au.s = v.s AND au.p = k.attributed
    UNION
    SELECT au.o, 'withdrew', iv.o
    FROM k CROSS JOIN quad iv ON iv.p = k.invalidated
    CROSS JOIN quad au ON au.s = iv.s AND au.p = k.associated
    UNION
    SELECT rg.o, 'wrote down', rv.o
    FROM k CROSS JOIN quad rv ON rv.p = k.revision_of
    CROSS JOIN quad gb ON gb.s = rv.s AND gb.p = k.generated_by
    CROSS JOIN quad qa ON qa.s = gb.o AND qa.p = k.qualified_association
    CROSS JOIN quad ro ON ro.s = qa.o AND ro.p = k.had_role AND ro.o = k.author_role
    CROSS JOIN quad ag ON ag.s = qa.o AND ag.p = k.agent
    CROSS JOIN quad qb ON qb.s = gb.o AND qb.p = k.qualified_association
    CROSS JOIN quad rr ON rr.s = qb.o AND rr.p = k.had_role AND rr.o = k.enterer_role
    CROSS JOIN quad rg ON rg.s = qb.o AND rg.p = k.agent AND rg.o IS NOT ag.o
    UNION
    SELECT rg.o, 'wrote down', j.s
    FROM k CROSS JOIN quad j ON j.p = k.type AND j.o IN (k.judgment_class, k.annotation_class)
    CROSS JOIN quad au ON au.s = j.s AND au.p = k.attributed
    CROSS JOIN quad gb ON gb.s = j.s AND gb.p = k.generated_by
    CROSS JOIN quad qb ON qb.s = gb.o AND qb.p = k.qualified_association
    CROSS JOIN quad rr ON rr.s = qb.o AND rr.p = k.had_role AND rr.o = k.enterer_role
    CROSS JOIN quad rg ON rg.s = qb.o AND rg.p = k.agent AND rg.o IS NOT au.o
    UNION
    SELECT rg.o, 'wrote down', iv.s
    FROM k CROSS JOIN quad iv ON iv.p = k.invalidated
    CROSS JOIN quad au ON au.s = iv.s AND au.p = k.associated
    CROSS JOIN quad qb ON qb.s = iv.s AND qb.p = k.qualified_association
    CROSS JOIN quad rr ON rr.s = qb.o AND rr.p = k.had_role AND rr.o = k.enterer_role
    CROSS JOIN quad rg ON rg.s = qb.o AND rg.p = k.agent AND rg.o IS NOT au.o),
  counted (maker, label, said, agreed, declined, linked, noted, joined, withdrew, wrote_down) AS (
    SELECT CASE WHEN mt.kind = 1 THEN NULL ELSE acted.maker END, CASE WHEN mt.kind = 1 THEN bl.o END,
      count(DISTINCT CASE WHEN what = 'said' THEN thing END), count(DISTINCT CASE WHEN what = 'agreed' THEN thing END),
      count(DISTINCT CASE WHEN what = 'declined' THEN thing END), count(DISTINCT CASE WHEN what = 'linked' THEN thing END),
      count(DISTINCT CASE WHEN what = 'noted' THEN thing END), count(DISTINCT CASE WHEN what = 'joined' THEN thing END),
      count(DISTINCT CASE WHEN what = 'withdrew' THEN thing END), count(DISTINCT CASE WHEN what = 'wrote down' THEN thing END)
    FROM acted CROSS JOIN k CROSS JOIN term mt ON mt.id = acted.maker
    LEFT JOIN quad bl ON bl.s = acted.maker AND bl.p = k.label AND mt.kind = 1
    GROUP BY CASE WHEN mt.kind = 1 THEN NULL ELSE acted.maker END, CASE WHEN mt.kind = 1 THEN bl.o END)
SELECT DISTINCT maker.nt AS maker,
  CASE WHEN st.s IS NOT NULL THEN '"the patient"' ELSE coalesce(name.nt, blank_name.nt) END AS name, kind.nt AS kind, version.nt AS version,
  relationship.nt AS relationship,
  '"' || counted.said || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS said,
  '"' || counted.agreed || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS agreed,
  '"' || counted.declined || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS declined,
  '"' || counted.linked || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS linked,
  '"' || counted.noted || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS noted,
  '"' || counted.joined || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS joined,
  '"' || counted.withdrew || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS withdrew,
  '"' || counted.wrote_down || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS wroteDown
FROM counted CROSS JOIN k
LEFT JOIN term maker ON maker.id = counted.maker
LEFT JOIN term blank_name ON blank_name.id = counted.label
LEFT JOIN quad st ON st.s = counted.maker AND st.p = k.type AND st.o = k.subject
LEFT JOIN quad nm ON nm.s = counted.maker AND nm.p = k.label AND st.s IS NULL
LEFT JOIN term name ON name.id = nm.o
LEFT JOIN quad ty ON ty.s = counted.maker AND ty.p = k.type AND ty.o IN (k.subject, k.related_person, k.organization, k.software_agent)
LEFT JOIN term kind ON kind.id = ty.o
LEFT JOIN quad vs ON vs.s = counted.maker AND vs.p = k.version
LEFT JOIN term version ON version.id = vs.o
LEFT JOIN quad cv ON cv.s = counted.maker AND cv.p = k.current_version
LEFT JOIN quad rl ON rl.s = cv.o AND rl.p = k.relationship
LEFT JOIN term relationship ON relationship.id = rl.o
ORDER BY maker.kind, maker.lex
