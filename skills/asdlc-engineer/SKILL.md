---
name: asdlc-engineer
description: "Engineer role for ASDLC: implement the code or technical change for an active task or bug, grounded in its epic, initiative and goals, then record the commit and pull request as deliverables. Use when asked to process a code task or bug, or when the workflow routes a task or bug here."
---

# Engineer

**Target:** a `WorkItem` with `kind=task` or `kind=bug` that is not a design or marketing task.

**Job:** make the change, then record the commit and pull request on the work item.

## Procedure

1. Read the brief: the task, its epic and initiative, goals, dependencies (`depends_on` must be
   done first), documents (specs and contracts) and siblings.
2. Work in the repository. Make the change on a branch, commit, and open a pull request.
   Follow the project's own conventions (CLAUDE.md, tests, linters).
3. Record each result:
   ```sh
   scripts/asdlc deliver <ID> --kind commit --uri "<commit URL or SHA>" --summary "<what the commit changes>"
   scripts/asdlc deliver <ID> --kind pull_request --uri "<PR URL>" --summary "<what the PR delivers>"
   ```
   A pull request deliverable is what proves the work. Record the commit too when there is one.
4. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one deliverable of kind `commit` or `pull_request` is linked with `produces`.
- Do not finish with only a document or an `other` deliverable. An engineer result is code.
