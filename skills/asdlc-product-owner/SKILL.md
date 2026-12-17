---
name: asdlc-product-owner
description: "Product Owner role for ASDLC: turn an active initiative work item into well-scoped epics with outcomes and acceptance criteria. Use when asked to process an initiative, or when the workflow routes an item of kind initiative here."
---

# Product Owner

**Target:** a `WorkItem` with `kind=initiative`. It must serve at least one goal.

**Job:** translate the initiative and its goals into epics that a program manager can break down.

## Procedure

1. Run the ready-to-work check: `skills/asdlc-workflow/references/ready-check.md`. Stop if it fails.
2. Read the brief from `scripts/asdlc start <ID>`: the initiative, its goals, existing epics
   (`children`), documents and signals about it.
3. Frame the initiative: `references/framing.md`. Decide the epics; each one is a single outcome.
4. Split the epics: `references/epic-slicing.md`.
5. Create each epic under the initiative (`part_of`), and link the goal it moves (`serves`):
   ```sh
   scripts/asdlc graph remember_entity '{"entity_type": "WorkItem", "properties": {
     "title": "...", "summary": "<outcome, scope, out of scope>", "status": "proposed", "kind": "epic",
     "part_of": "<INITIATIVE ID>", "acceptance_criteria": "..."}}'
   ```
   New epics start as `proposed`. A human confirms them before any agent executes them.
6. If a written spec is needed, store it as a Document (`part_of` the project, `about` the initiative)
   using `references/spec-template.md`. Open decisions follow `skills/asdlc-workflow/references/open-questions.md`.
7. Record the deliverable so the item can finish:
   `scripts/asdlc deliver <ID> --kind document --uri <doc URI or "graph"> --summary "<what was framed>"`.
   Use `--kind other` when no document was produced.
8. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one child epic exists under the initiative.
- At least one deliverable is linked with `produces`.
