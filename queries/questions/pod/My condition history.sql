-- A list question over the conditions screen, paged as queries/statements.sql says.
WITH
  page (entry, iri, sort_key, name, status, verification, onset, abatement, label, refuted) AS (
    SELECT c.entry, c.iri, c.sort_key, c.name, c.status, c.verification, c.onset, c.abatement, c.label,
      coalesce(c.verification = (SELECT id FROM term WHERE nt = '"refuted"'), 0)
    FROM condition c
    WHERE c.sort_key > coalesce(:after, '')
      AND c.name IS NOT NULL
      AND EXISTS (SELECT 1 FROM condition_member r WHERE r.entry = c.entry)
      AND (NOT EXISTS (SELECT 1 FROM asked)
           OR EXISTS (SELECT 1 FROM condition_member r JOIN asked ON asked.term = r.record WHERE r.entry = c.entry))
    ORDER BY c.sort_key
    LIMIT coalesce(:page_size, -1)),
  strings (id, said) AS NOT MATERIALIZED (
    SELECT id, CASE kind WHEN 2 THEN lex WHEN 3 THEN substr(nt, 2, length(nt) - 2 - CASE WHEN lang IS NOT NULL
      THEN length(lang) + 1 WHEN datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0
      ELSE length(datatype) + 4 END) END FROM term),
  statuses (entry, line, shown) AS (
    SELECT v.entry,
      m.lex || ' ' || CASE WHEN v.ruled_out THEN 'ruled out' ELSE coalesce(st.lex, 'with no status') END
        || CASE WHEN v.ruled_out THEN '' ELSE coalesce(', abated ' || ab.lex, '') END || char(31),
      m.lex || ' ' || CASE WHEN v.ruled_out THEN 'ruled out' ELSE coalesce(st_said.said, 'with no status') END
        || CASE WHEN v.ruled_out THEN '' ELSE coalesce(', abated ' || ab_said.said, '') END
    FROM (SELECT v.*, coalesce(v.verification = (SELECT id FROM term WHERE nt = '"refuted"'), 0) AS ruled_out
          FROM condition_member_values v) v
    JOIN page ON page.entry = v.entry JOIN term m ON m.id = v.member
    LEFT JOIN term st ON st.id = v.status LEFT JOIN strings st_said ON st_said.id = v.status
    LEFT JOIN term ab ON ab.id = v.abatement LEFT JOIN strings ab_said ON ab_said.id = v.abatement),
  categories (entry, line, shown) AS (
    SELECT v.entry, m.lex || ' ' || cat.lex || char(31), m.lex || ' ' || cat_said.said
    FROM condition_member_values v JOIN page ON page.entry = v.entry JOIN term m ON m.id = v.member
    JOIN term cat ON cat.id = v.category JOIN strings cat_said ON cat_said.id = v.category),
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
      r.lex || ', withdrawn by ' || coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, CASE nm.kind WHEN 2 THEN nm.lex WHEN 3 THEN substr(nm.nt, 2, length(nm.nt) - 2 - CASE WHEN nm.lang IS NOT NULL THEN length(nm.lang) + 1 WHEN nm.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0 ELSE length(nm.datatype) + 4 END) END, CASE WHEN agt.kind = 2 THEN agt.lex END)
        || coalesce(' at ' || CASE t.kind WHEN 2 THEN t.lex WHEN 3 THEN substr(t.nt, 2, length(t.nt) - 2 - CASE WHEN t.lang IS NOT NULL THEN length(t.lang) + 1 WHEN t.datatype = 'http://www.w3.org/2001/XMLSchema#string' THEN 0 ELSE length(t.datatype) + 4 END) END, '')
    FROM page JOIN condition_member m ON m.entry = page.entry  JOIN term r ON r.id = m.record CROSS JOIN wk
    JOIN quad iv ON iv.o = m.record AND iv.p = wk.invalidated
    JOIN quad wa ON wa.s = iv.s AND wa.p = wk.associated
    JOIN term agt ON agt.id = wa.o
    LEFT JOIN quad st ON st.s = wa.o AND st.p = wk.type AND st.o = wk.subject
    LEFT JOIN quad lb ON lb.s = wa.o AND lb.p = wk.label AND st.s IS NULL
    LEFT JOIN term nm ON nm.id = lb.o AND nm.kind IN (2, 3) AND NOT EXISTS
      (SELECT 1 FROM quad lb2 JOIN term n2 ON n2.id = lb2.o AND n2.kind IN (2, 3)
       WHERE lb2.s = wa.o AND lb2.p = wk.label AND n2.lex < nm.lex)
    LEFT JOIN quad sa ON sa.s = iv.s AND sa.p = wk.started
    LEFT JOIN term t ON t.id = sa.o
    WHERE (lb.o IS NULL OR nm.id IS NOT NULL) AND coalesce(CASE WHEN st.s IS NOT NULL THEN 'the patient' END, nm.lex, CASE WHEN agt.kind = 2 THEN agt.lex END) IS NOT NULL)
SELECT name.nt AS condition, code.nt AS conditionCode,
  CASE WHEN page.refuted THEN '"ruled out"' ELSE status.nt END AS status,
  verification.nt AS verificationStatus, onset.nt AS onset,
  CASE WHEN NOT page.refuted THEN abated.nt END AS abated,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"' FROM statuses s WHERE s.entry = page.entry)
    AS statuses,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"' FROM categories s WHERE s.entry = page.entry)
    AS categories,
  (SELECT '"' || group_concat(f.shown, '\u001F' ORDER BY f.name_key, f.for_entry) || '"'
   FROM condition_for f WHERE f.entry = page.entry) AS entriesForIt,
  '"' || (SELECT count(*) FROM condition_member m WHERE m.entry = page.entry
          AND (NOT EXISTS (SELECT 1 FROM asked) OR m.record IN (SELECT term FROM asked)))
    || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS records,
  page.iri AS entry, label.nt AS entryLabel,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"'
   FROM condition_source s WHERE s.entry = page.entry) AS sources,
  (SELECT '"' || group_concat(w.shown, '\u001F' ORDER BY w.line) || '"' FROM withdrawals w WHERE w.entry = page.entry) AS withdrawn,
  page.sort_key AS page_key
FROM page
JOIN term name ON name.id = page.name
LEFT JOIN term status ON status.id = page.status
LEFT JOIN term verification ON verification.id = page.verification
LEFT JOIN term onset ON onset.id = page.onset
LEFT JOIN term abated ON abated.id = page.abatement
LEFT JOIN term label ON label.id = page.label
LEFT JOIN condition_code first ON first.entry = page.entry
  AND NOT EXISTS (SELECT 1 FROM condition_code y JOIN term u ON u.id = y.code JOIN term t ON t.id = first.code
                  WHERE y.entry = first.entry AND u.lex < t.lex)
LEFT JOIN term code ON code.id = first.code
ORDER BY page.sort_key, code.kind, code.lex
