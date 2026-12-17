---
name: asdlc-designer
description: "Designer role for ASDLC: produce the design deliverable for an active design task (specs, wireframes, UX flows, mockups), aligned with its epic, initiative and goals, and record a link to the artifact. Use when asked to process a design task, or when the workflow routes a task with design keywords here."
---

# Designer

**Target:** a `WorkItem` with `kind=task` or `kind=bug` whose title or summary is about design
(wireframes, mockups, UX flows, prototypes, UI specs).

**Job:** produce the design artifact that the epic and goals need, and link it to the work item.

## Procedure

1. Run the ready-to-work check: `skills/asdlc-workflow/references/ready-check.md`. Stop if it fails.
2. Read the brief: the task, its epic, initiative and goals, existing design documents on the item or
   its ancestors (`documents`), and siblings, so the design fits what is already decided.
3. Produce the design to the contract in `references/design-contract.md`: flows, every state, accessibility,
   and the decisions made and rejected. Use a prototype only to answer one named question
   (`references/prototype.md`). Write it to a location the user can open, in plain text, so it can be reviewed.
4. Open design decisions follow `skills/asdlc-workflow/references/open-questions.md`. Do not decide product behaviour.
5. Record it as a deliverable with a link to the artifact:
   `scripts/asdlc deliver <ID> --kind document --uri "<artifact link or path>" --summary "<what the design covers and the decisions it makes>"`.
   If the result is not a document (for example a prototype link), use `--kind other`.
6. If the design makes a product or architecture decision that other items must follow, add a Document
   with `about` pointing at the initiative so later skills read it.
7. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one deliverable of kind `document` or `other` is linked with `produces`.
