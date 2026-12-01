# cascade-vocabulary — Agent Context

A design here is judged by the eight principles in [`PRINCIPLES.md`](PRINCIPLES.md). The number after each rule
below is the principle it serves.

## The rules

- **Content is on a version, not on its record, and no shape requires it but one:** every version of a medication says
  whether it came from a prescription or from a list of what the person takes. A source may omit anything else. (4)
- **Each question is asked once.** Before adding one, look under its kind in `queries/questions/` for the question that
  already returns those rows. (3)
- **Expected answers are written from the rule, never from a runtime's output.** A kit's handles and examples
  come from its scenario, and a rule's examples
  under `runtime/` from the rule they sit under. A query's expected rows come from what the query says it does, on a
  fixture under [`tests/fixtures/`](tests/fixtures) made for that behaviour. (6)
