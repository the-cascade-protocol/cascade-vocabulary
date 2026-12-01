-- A list question over the observations screen, paged as queries/statements.sql says.
WITH
  page (entry, iri, sort_key, name, value, unit, performed, label) AS (
    SELECT r.entry, r.iri, r.sort_key, r.name, r.value, r.unit, r.performed, r.label
    FROM observation r
    WHERE r.sort_key > coalesce(:after, '')
      AND (NOT EXISTS (SELECT 1 FROM asked)
           OR EXISTS (SELECT 1 FROM observation_member m JOIN asked ON asked.term = m.record WHERE m.entry = r.entry))
    ORDER BY r.sort_key
    LIMIT coalesce(:page_size, -1))
SELECT performed.nt AS performed, name.nt AS name, code.nt AS code, page.value AS value, unit.nt AS unit,
  '"' || (SELECT count(*) FROM observation_member m WHERE m.entry = page.entry
          AND (NOT EXISTS (SELECT 1 FROM asked) OR m.record IN (SELECT term FROM asked)))
    || '"^^<http://www.w3.org/2001/XMLSchema#integer>' AS records,
  page.iri AS entry, label.nt AS entryLabel,
  (SELECT '"' || group_concat(s.shown, '\u001F' ORDER BY s.line) || '"'
   FROM observation_source s WHERE s.entry = page.entry) AS sources,
  page.sort_key AS page_key
FROM page
LEFT JOIN term performed ON performed.id = page.performed
LEFT JOIN term name ON name.id = page.name
LEFT JOIN term unit ON unit.id = page.unit
LEFT JOIN term label ON label.id = page.label
LEFT JOIN observation_code c ON c.entry = page.entry
LEFT JOIN term code ON code.id = c.code
ORDER BY page.sort_key, code.kind, code.lex
