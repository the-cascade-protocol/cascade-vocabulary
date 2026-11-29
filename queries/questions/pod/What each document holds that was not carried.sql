WITH
  k (has_body, not_carried, has_target, place_in_source_schema, occurrence_count, has_source, type, document_import, used,
     started_at, qualified_association, had_plan, label, version, has_selector, value, retrieved_from) AS (
    SELECT (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasBody>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#SourcePlaceNotCarried>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasTarget>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#placeInSourceSchema>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#occurrenceCount>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasSource>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'),
      (SELECT id FROM term WHERE nt = '<https://ns.cascadeprotocol.org/cascade#DocumentImport>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#used>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#startedAtTime>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#qualifiedAssociation>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/prov#hadPlan>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/2000/01/rdf-schema#label>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/version>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/ns/oa#hasSelector>'),
      (SELECT id FROM term WHERE nt = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#value>'),
      (SELECT id FROM term WHERE nt = '<http://purl.org/pav/retrievedFrom>'))
SELECT DISTINCT document.nt AS document, retrieved_from.nt AS retrievedFrom, import_iri.nt AS import, import_label.nt AS importLabel, imported.nt AS imported,
  adapter.nt AS adapter, adapter_version.nt AS adapterVersion, place.nt AS place, count.nt AS count, first.nt AS first
FROM k CROSS JOIN quad b ON b.p = k.has_body AND b.o = k.not_carried
CROSS JOIN quad t ON t.s = b.s AND t.p = k.has_target
CROSS JOIN quad pl ON pl.s = b.s AND pl.p = k.place_in_source_schema
CROSS JOIN quad c ON c.s = b.s AND c.p = k.occurrence_count
CROSS JOIN quad src ON src.s = t.o AND src.p = k.has_source
CROSS JOIN quad u ON u.o = src.o AND u.p = k.used
CROSS JOIN quad i ON i.s = u.s AND i.p = k.type AND i.o = k.document_import
CROSS JOIN quad st ON st.s = u.s AND st.p = k.started_at
CROSS JOIN quad qa ON qa.s = u.s AND qa.p = k.qualified_association
CROSS JOIN quad hp ON hp.s = qa.o AND hp.p = k.had_plan
CROSS JOIN quad al ON al.s = hp.o AND al.p = k.label
CROSS JOIN quad av ON av.s = hp.o AND av.p = k.version
CROSS JOIN term document ON document.id = src.o
CROSS JOIN term import_iri ON import_iri.id = u.s
CROSS JOIN term imported ON imported.id = st.o
CROSS JOIN term adapter ON adapter.id = al.o
CROSS JOIN term adapter_version ON adapter_version.id = av.o
CROSS JOIN term place ON place.id = pl.o
CROSS JOIN term count ON count.id = c.o
LEFT JOIN quad il ON il.s = u.s AND il.p = k.label
LEFT JOIN term import_label ON import_label.id = il.o
LEFT JOIN quad sel ON sel.s = t.o AND sel.p = k.has_selector
LEFT JOIN quad fv ON fv.s = sel.o AND fv.p = k.value
LEFT JOIN term first ON first.id = fv.o
LEFT JOIN quad rf ON rf.s = src.o AND rf.p = k.retrieved_from
LEFT JOIN term retrieved_from ON retrieved_from.id = rf.o
ORDER BY document.kind, document.lex, CAST(count.lex AS INTEGER) DESC, place.kind, place.lex
