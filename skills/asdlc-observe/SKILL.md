---
name: asdlc-observe
description: "Answer analytics and observation questions about the ASDLC work graph (counts, status breakdowns, lead times, stuck items, deliverable coverage) with free-form read-only queries checked against the ASDLC ontology. Use when asked how work is going, for reports, metrics or anything that needs aggregation or joins across items."
---

# ASDLC observe

Read-only analysis of the work graph. Use it when the question needs counting, grouping, joins or
ranges that the workflow commands do not answer. Do not use it to change anything: write through
`scripts/asdlc transition`, `deliver` and `graph` only.

## Procedure

1. **Read the ontology first.** `scripts/asdlc ontology show` prints every label, its properties
   (with types and allowed enum values), and the relationship types. Write the query from that map only.
2. **Write Cypher** over the labels and relationship types the schema lists. Node labels are the class
   names (`WorkItem`, `Deliverable`, ...). Relationship types are the edge names in upper case
   (`PART_OF`, `PRODUCES`, `DEPENDS_ON`, ...). Filter a work item by kind with `w.kind = 'task'`.
3. **Check, then run.**
   - `scripts/asdlc query "<cypher>" --validate-only` checks the query against the ontology without running it.
   - `scripts/asdlc query "<cypher>"` runs it. Default limit 200 rows, maximum 1000 (`--limit`).
   - Parameters: `--param name=value`, referenced as `$name` in the query.
4. **Fix validation errors.** Each error names the problem and the closest valid names. Fix and rerun.
   Do not work around the check.
5. **Interpret the result** for the user: say what the numbers mean, what they do not show, and how
   many rows were returned (`truncated` tells you if there were more).

## Notes

- Raw queries see every node, including `cancelled` and `archived` ones. Filter them out yourself
  (`WHERE w.status <> 'cancelled'`) when the question is about live work.
- Only the ASDLC project's graph is read. Use `--ontology <name>` only for another ontology the
  project has registered (`scripts/asdlc ontology list`).
- Writes are impossible: the lint rejects write keywords, and the database is opened read-only.

## Example queries

Work items by kind and status:

```cypher
MATCH (w:WorkItem) RETURN w.kind AS kind, w.status AS status, count(*) AS items
```

Items waiting for a human to confirm:

```cypher
MATCH (w:WorkItem) WHERE w.status = 'proposed' RETURN w.id AS id, w.kind AS kind, w.title AS title
```

Done items and the kinds of deliverable they produced:

```cypher
MATCH (w:WorkItem)-[:PRODUCES]->(d:Deliverable)
WHERE w.status = 'done'
RETURN w.id AS id, d.kind AS deliverable_kind, count(*) AS deliverables
```

Open tasks per epic:

```cypher
MATCH (t:WorkItem)-[:PART_OF]->(e:WorkItem)
WHERE t.kind = 'task' AND t.status IN ['proposed', 'active'] AND e.kind = 'epic'
RETURN e.id AS epic, count(*) AS open_tasks
```

Lead time from creation to last update, for done items (the difference is an interval):

```cypher
MATCH (w:WorkItem) WHERE w.status = 'done'
RETURN w.id AS id, w.updated_at - w.created_at AS lead_time
```

Dialects differ between backends: `duration.between(...)` is not available on the Ladybug backend, so prefer
subtraction. Each result carries the `backend` it ran on.

Done tasks with no recorded result (a task marked done without a deliverable should not exist; this
finds the ones that slipped past the contract, for example after a manual edit):

```cypher
MATCH (t:WorkItem)-[:PART_OF]->(e:WorkItem)
WHERE t.status = 'done' AND e.kind = 'epic' AND NOT (t)-[:PRODUCES]->(:Deliverable)
RETURN e.id AS epic, t.id AS task
```
