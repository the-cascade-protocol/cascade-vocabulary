WITH
  k (label, preferred) AS (SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
                                  (SELECT id FROM term WHERE nt = '<http://www.w3.org/2004/02/skos/core#prefLabel>')),
  named (thing, label) AS (
    SELECT l.s, l.o FROM k CROSS JOIN quad l ON l.p = k.label
    UNION
    SELECT l.s, l.o FROM k CROSS JOIN quad l ON l.p = k.preferred
    WHERE NOT EXISTS (SELECT 1 FROM quad n WHERE n.s = l.s AND n.p = k.label))
SELECT DISTINCT thing.nt AS thing, label.nt AS label
FROM named
CROSS JOIN term thing ON thing.id = named.thing AND thing.kind = 2
CROSS JOIN term label ON label.id = named.label
ORDER BY thing.lex, label.kind, label.lex
