---
name: asdlc-workflow
description: "Process one florque work item end to end: check it is active, read its execution brief, run the matching role skill (product-owner, program-manager, engineer, designer, marketer), record deliverables and move it to done or cancelled. Use when the user asks to process, pick, run or execute a work item by id, or to continue an item."
---

# ASDLC workflow

Executes exactly one work item per request, chosen by the user. Work items live in the florque-memory
work graph (`workgraph-memory` skill). All graph reads and writes go through the `asdlc` CLI so the
contract checks always run.

## Steps

1. **Start check.** `scripts/asdlc start <ID>`
   - If it refuses with `not_ready`, stop and report the reason. A `proposed` item needs a human to
     confirm it first (`scripts/asdlc transition <ID> active` is a human decision, so ask before running it).
     Do not work on an item the user has not confirmed.
2. **Ready check.** Apply `references/ready-check.md`. If an item is not ready (vague criteria, open
   questions, unfinished dependencies, too big), stop and report what is missing.
3. **Read the brief.** The output has `role`, `skill` and `brief` (target, ancestors, goals, children,
   siblings, dependencies, documents, deliverables). Use the brief as the only context for planning.
   Pull more from the graph with `scripts/asdlc graph search_memory '{"text": "..."}'` when the brief
   is not enough.
4. **Run the role skill** named in `skill` (for example `asdlc-engineer`). Follow that skill's
   instructions; it records its deliverables with `scripts/asdlc deliver`.
5. **Open questions.** If a decision is needed that no source settles, follow
   `references/open-questions.md`: ask the user in rounds, or log and halt when no one is there.
6. **Finish.** Mark the item done with the evidence that backs it:
   `scripts/asdlc transition <ID> done --evidence "<one-line summary of what was done>"`.
   - A refusal (`contract_violation`) lists what is missing. Fix it (usually a deliverable) and retry.
     Do not bypass the gate and do not write `done` directly.
   - If the work is abandoned, use `scripts/asdlc transition <ID> cancelled --evidence "<why>"`.
7. **Report.** Say what changed in the graph: status, deliverables created, children created, and any
   open questions left.

## Rules

- One item per request. Do not pick up other items on your own.
- Never write status or deliverables with `memory-engine` directly when `asdlc` can do it, because
  `asdlc` checks the contract first.
- If `asdlc` is not found or `scripts/asdlc doctor` reports problems, stop and tell the user to run
  `scripts/install.sh` from the ASDLC repository.
- The role is chosen from the item kind (initiative -> product-owner, epic -> program-manager) or,
  for tasks and bugs, from design and marketing keywords in the title or summary. To override, use
  `scripts/asdlc start` after `scripts/asdlc route <ID> --role <name>` shows the routing.
