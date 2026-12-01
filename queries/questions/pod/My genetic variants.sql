-- A list question over the variants screen, paged as queries/statements.sql says.
WITH
  page (entry, iri, sort_key) AS (
    SELECT v.entry, v.iri, v.sort_key FROM variant v
    WHERE v.sort_key > coalesce(:after, '')
      AND EXISTS (SELECT 1 FROM variant_member m WHERE m.entry = v.entry)
    ORDER BY v.sort_key
    LIMIT coalesce(:page_size, -1)),
  shaped (entry, gene, hgvs, variation) AS (
    SELECT page.entry, g.gene, h.hgvs, NULL FROM page
      JOIN variant_hgvs h ON h.entry = page.entry LEFT JOIN variant_gene g ON g.entry = page.entry
    UNION SELECT page.entry, g.gene, NULL, x.variation FROM page
      JOIN variant_variation x ON x.entry = page.entry LEFT JOIN variant_gene g ON g.entry = page.entry
    UNION SELECT page.entry, g.gene, NULL, NULL FROM page
      LEFT JOIN variant_gene g ON g.entry = page.entry
      WHERE NOT EXISTS (SELECT 1 FROM variant_hgvs h WHERE h.entry = page.entry)
        AND NOT EXISTS (SELECT 1 FROM variant_variation x WHERE x.entry = page.entry)),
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
    FROM page JOIN variant_member m ON m.entry = page.entry  JOIN term r ON r.id = m.record CROSS JOIN wk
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
SELECT page.iri AS variant, gene.nt AS gene, hgvs.nt AS hgvs, variation.nt AS variation,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"'
   FROM variant_source s WHERE s.entry = page.entry) AS sources,
  (SELECT '"' || group_concat(w.shown, '\u001F' ORDER BY w.line) || '"' FROM withdrawals w WHERE w.entry = page.entry) AS withdrawn,
  page.sort_key AS page_key
FROM page JOIN shaped ON shaped.entry = page.entry
LEFT JOIN term gene ON gene.id = shaped.gene
LEFT JOIN term hgvs ON hgvs.id = shaped.hgvs
LEFT JOIN term variation ON variation.id = shaped.variation
ORDER BY page.sort_key, hgvs.kind, hgvs.lex, variation.kind, variation.lex
