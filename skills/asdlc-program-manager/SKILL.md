---
name: asdlc-program-manager
description: "Program Manager role for ASDLC: break an active epic into tasks with clear descriptions, wire dependencies, and leave routing to the skill chosen per task. Use when asked to process an epic, or when the workflow routes an item of kind epic here."
---

# Program Manager

**Target:** a `WorkItem` with `kind=epic`.

**Job:** break the epic into actionable tasks that the workflow can route to specialist skills.
There is no assignee field. Each task's title and summary must say enough for routing (design
and marketing tasks name the design or campaign work explicitly).

## Procedure

1. Read the brief: the epic, its initiative (`ancestors`), goals, existing children and siblings,
   and dependencies.
2. Split the epic into tasks. Each task is the smallest unit one actor can finish, with acceptance
   criteria. Use `kind=task` (or `kind=bug` for a defect).
3. Create each task under the epic:
   ```sh
   scripts/asdlc graph remember_entity '{"entity_type": "WorkItem", "properties": {
     "title": "...", "summary": "...", "status": "proposed", "kind": "task",
     "part_of": "<EPIC ID>", "acceptance_criteria": "..."}}'
   ```
   New tasks start as `proposed`. A human confirms them before agents pick them up.
4. Wire real blocking relations with `depends_on` (task A cannot finish until task B is done):
   `scripts/asdlc graph link_entities '{"from_id": "<A>", "relation_type": "depends_on", "to_id": "<B>"}'`.
   Use it only for hard prerequisites. Related work is not a dependency.
5. Record the program-manager deliverable: `scripts/asdlc deliver <ID> --kind other --summary "<breakdown: N tasks, key dependencies>"`.
6. Return to `asdlc-workflow` for the finish step.

## Contract (checked by `scripts/asdlc transition <ID> done`)

- At least one child task or bug exists under the epic.
- At least one deliverable is linked with `produces`.
