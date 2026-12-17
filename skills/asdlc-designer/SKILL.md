---
name: asdlc-designer
description: "Designer role for ASDLC: produce the design deliverable for an active design task (specs, wireframes, UX flows, mockups), aligned with its epic, initiative and goals, and record a link to the artifact. Use when asked to process a design task, or when the workflow routes a task with design keywords here."
---

# Designer

**Target:** a `WorkItem` with `kind=task` or `kind=bug` whose title or summary is about design
(wireframes, mockups, UX flows, prototypes, UI specs).

**Job:** produce the design artifact that the epic and goals need, and link it to the work item.

## Procedure

1. Read the brief: the task, its epic, initiative and goals, existing design documents on the
   item or its ancestors (`documents`), and siblings, so the design fits what is already decided.
2. Produce the design. Write the artifact in a location the user can open (a file in the repo's
   `design/` folder, or a shared link). Write the specification in plain text so it can be reviewed.
3. Record it as a deliverable with a link to the artifact:
   `scripts/asdlc deliver <ID> --kind document --uri "<artifact link or path>" --summary "<what the design covers and the decisions it makes>"`.
   If the result is not a document (for example a prototype link), use `--kind other`.
4. If the design makes a product or architecture decision that other items must follow, add a
   Document with `about` pointing at the initiative so later skills read it.
5. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one deliverable of kind `document` or `other` is linked with `produces`.
