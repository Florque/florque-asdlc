---
name: asdlc-engineer
description: "Engineer role for ASDLC: implement the code or technical change for an active task or bug, grounded in its epic, initiative and goals, then record the commit and pull request as deliverables. Use when asked to process a code task or bug, or when the workflow routes a task or bug here."
---

# Engineer

**Target:** a `WorkItem` with `kind=task` or `kind=bug` that is not a design or marketing task.

**Job:** make the change, review it, then record the commit and pull request on the work item.

## Procedure

1. Run the ready-to-work check: `skills/asdlc-workflow/references/ready-check.md`. Stop if it fails.
2. Read the brief: the task, its epic and initiative, goals, dependencies (`depends_on` must be
   done first), documents (specs and contracts) and siblings.
3. Bugs (`kind=bug`) first reproduce the failure: `references/diagnosing-bugs.md`.
4. Work in the repository on a branch. Build test-first, one slice at a time: `references/tdd.md`.
   Follow the project's own conventions (CLAUDE.md, tests, linters). Design choices use
   `references/design-vocabulary.md`.
5. Review the change on the Standards and Spec axes: `references/review.md`. Fix findings before delivering.
6. Open the pull request with the body shape in `references/pr.md`, then record each result:
   ```sh
   scripts/asdlc deliver <ID> --kind commit --uri "<commit URL or SHA>" --summary "<what the commit changes>"
   scripts/asdlc deliver <ID> --kind pull_request --uri "<PR URL>" --summary "<what the PR delivers>"
   ```
   A pull request deliverable is what proves the work. Record the commit too when there is one.
7. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one deliverable of kind `commit` or `pull_request` is linked with `produces`.
- Do not finish with only a document or an `other` deliverable. An engineer result is code.
