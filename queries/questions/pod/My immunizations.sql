-- A list question over the immunizations screen, paged as queries/statements.sql says.
WITH page (entry, iri, sort_key, name, status, date, label) AS (
  SELECT i.entry, i.iri, i.sort_key, i.name, i.status, i.date, i.label FROM immunization i
  WHERE i.sort_key > coalesce(:after, '')
    AND EXISTS (SELECT 1 FROM immunization_member m WHERE m.entry = i.entry)
    AND (NOT EXISTS (SELECT 1 FROM asked)
         OR EXISTS (SELECT 1 FROM immunization_member m JOIN asked ON asked.term = m.record WHERE m.entry = i.entry))
  ORDER BY i.sort_key
  LIMIT coalesce(:page_size, -1)),
  strings (id, said) AS NOT MATERIALIZED (
    SELECT id, CASE kind WHEN 2 THEN lex WHEN 3 THEN substr(nt, 2, length(nt) - 2 - CASE WHEN lang IS NOT NULL
      THEN length(lang) + 1 WHEN datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
      ELSE length(datatype) + 4 END) END FROM term),
  wk (invalidated, associated, started, type, subject, label) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#invalidated>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#wasAssociatedWith>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#Subject>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>')),
  withdrawals ( entry, line, shown) AS (
    SELECT DISTINCT  m.entry,
      r.lex || ', withdrawn by ' || coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, nm.lex, CASE WHEN agt.kind = 2 THEN agt.lex END)
        || coalesce(' at ' || t.lex, ''),
      r.lex || ', withdrawn by ' || coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, nm_said.said, CASE WHEN agt.kind = 2 THEN agt.lex END)
        || coalesce(' at ' || t_said.said, '')
    FROM page JOIN immunization_member m ON m.entry = page.entry  JOIN term r ON r.id = m.record CROSS JOIN wk
    JOIN quad iv ON iv.o = m.record AND iv.p = wk.invalidated
    JOIN quad wa ON wa.s = iv.s AND wa.p = wk.associated
    JOIN term agt ON agt.id = wa.o
    LEFT JOIN quad st ON st.s = wa.o AND st.p = wk.type AND st.o = wk.subject
    LEFT JOIN quad lb ON lb.s = wa.o AND lb.p = wk.label AND st.s IS NULL
    LEFT JOIN term nm ON nm.id = lb.o AND nm.kind IN (2, 3)
    LEFT JOIN strings nm_said ON nm_said.id = nm.id
    LEFT JOIN quad sa ON sa.s = iv.s AND sa.p = wk.started
    LEFT JOIN term t ON t.id = sa.o
    LEFT JOIN strings t_said ON t_said.id = t.id
    WHERE (lb.o IS NULL OR nm.id IS NOT NULL) AND coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, nm.lex, CASE WHEN agt.kind = 2 THEN agt.lex END) IS NOT NULL)
SELECT given.nt AS given, name.nt AS vaccine, code.nt AS code, status.nt AS status,
  '"' || (SELECT count(*) FROM immunization_member m WHERE m.entry = page.entry
          AND (NOT EXISTS (SELECT 1 FROM asked) OR m.record IN (SELECT term FROM asked)))
    || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS records,
  page.iri AS entry, label.nt AS entryLabel,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"'
   FROM immunization_source s WHERE s.entry = page.entry) AS sources,
  (SELECT '"' || group_concat(w.shown, '\u001F' ORDER BY w.line) || '"' FROM withdrawals w WHERE w.entry = page.entry) AS withdrawn,
  page.sort_key AS page_key
FROM page
LEFT JOIN term given ON given.id = page.date
LEFT JOIN term name ON name.id = page.name
LEFT JOIN term status ON status.id = page.status
LEFT JOIN term label ON label.id = page.label
LEFT JOIN immunization_code c ON c.entry = page.entry
LEFT JOIN term code ON code.id = c.code
ORDER BY page.sort_key, code.kind, code.lex
