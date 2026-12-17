---
name: asdlc-product-owner
description: "Product Owner role for ASDLC: turn an active initiative work item into well-scoped epics with outcomes and acceptance criteria. Use when asked to process an initiative, or when the workflow routes an item of kind initiative here."
---

# Product Owner

**Target:** a `WorkItem` with `kind=initiative`. It must serve at least one goal.

**Job:** translate the initiative and its goals into epics that a program manager can break down.

## Procedure

1. Read the brief from `scripts/asdlc start <ID>`: the initiative summary, its goals, existing epics
   (`children`), documents and signals about it.
2. Decide the epics. Each epic is shippable on its own and states the outcome it serves, its scope
   and what is out of scope.
3. Create each epic in the graph, linked to the initiative (`part_of`) and, if it changes the
   outcome, to the relevant goal (`serves`). Use the workgraph shapes:
   ```sh
   scripts/asdlc graph remember_entity '{"entity_type": "WorkItem", "properties": {
     "title": "...", "summary": "...", "status": "proposed", "kind": "epic",
     "part_of": "<INITIATIVE ID>", "acceptance_criteria": "..."}}'
   ```
   New epics start as `proposed`. A human confirms them before any agent executes them.
4. If you wrote or updated a requirements or product document, store it as a Document
   (`part_of` the project, `about` the initiative) with its `uri`.
5. Record the product-owner deliverable so the item can be finished:
   `scripts/asdlc deliver <ID> --kind document --uri <doc URI or "graph"> --summary "<what was framed>"`.
   Use `--kind other` when no document was produced.
6. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one child epic exists under the initiative.
- At least one deliverable is linked with `produces`.
