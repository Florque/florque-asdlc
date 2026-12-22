---
name: asdlc-marketer
description: "Marketer role for ASDLC: produce go-to-market deliverables (positioning, campaign copy, launch and announcement materials) for an active task, aligned with its epic, initiative and goals, and record a link to each artifact. Use when asked to process a marketing task, or when the workflow routes a task with campaign or launch keywords here."
---

# Marketer

**Target:** a `WorkItem` with `kind=task` or `kind=bug` whose title or summary is about go-to-market
work (campaigns, copy, positioning, launch or announcement materials, messaging).

**Job:** produce the marketing artifact that the initiative's goals need, and link it to the item.

## Procedure

1. Run the ready-to-work check: `skills/asdlc-workflow/references/ready-check.md`. Stop if it fails.
2. Read the brief: the task, its epic and initiative, the goals it serves (`goals`), signals about them
   (`documents` include signals and research), and sibling launch items, so the messaging matches.
3. Set the measurable target first, then the channels: `references/launch-plan.md`. Claims must trace to a
   signal or document in the graph; if a fact is missing, research it or ask the owner
   (`skills/asdlc-workflow/references/open-questions.md`).
4. Produce the artifact in a file the user can review (for example `marketing/` in the repo) or a shared link.
5. Record each artifact:
   `scripts/asdlc deliver <ID> --kind document --uri "<artifact link or path>" --summary "<what it is for, audience, channel>"`.
   Use `--kind other` for anything that is not a document, such as a scheduled post.
6. Do not publish or send anything outside the repository without explicit user approval.
7. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one deliverable of kind `document` or `other` is linked with `produces`.
