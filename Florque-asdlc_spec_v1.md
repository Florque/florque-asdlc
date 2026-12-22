# Technical Specification: Graph-Native Idea-to-Execution Delivery Pipeline (`florque-memory` + Role-Based Skills)

**Version:** 1.0 (Inverted / Graph-First Architecture)

**Status:** Draft Specification

**Scope:** An end-to-end idea-to-execution delivery application built directly on top of `florque-memory` using its **default work-graph ontology**, where specialized role skills process graph work items on user request in v1, assemble scoped ancestor/goal/neighbor context, and persist state transitions plus role-specific deliverables back into the work graph.

---

## 1. Architectural Shift & Core Premise

Instead of retrofitting `florque-memory` into Markdown-heavy BMad conventions, this specification inverts the architecture:

1. **`florque-memory` is the foundation:** It provides the persistence layer, graph query/mutation interface, and the **default work-graph ontology** (initiatives, epics, tasks, goals, relationships, artifacts/links, and work-item states). No custom BMad file conventions or `sprint-status.yaml` are introduced.
2. **Code-first application & skills:** Role behaviors live as structured, composable **role skills** (e.g., Product Owner, Program/Project Manager, Engineer, Designer, Marketer) backed by deterministic graph read/write helpers and validation checks—easy to inspect, test, and evolve in source code.
3. **User-driven v1 execution:** In v1, the human user directs the agent/system to pick a specific work item (`Initiative`, `Epic`, `Task`, etc.) and execute it according to the matching role skill. Automated background daemon loops or multi-worker swarms are deferred until the single-item skill execution contract is solid.

---

## 2. System Overview (v1)

```text
User ("Process <work-item-id> / pick <work-item>")
   │
   ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Orchestrator / Skill Router                   │
│  - Resolves target work item & role skill (explicit or inferred) │
│  - Enforces pre-execution & post-execution contract checks       │
└───────────────────────────────┬─────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌───────────────┐     ┌───────────────┐       ┌───────────────┐
│ Context       │     │ Specialized   │       │ Graph State & │
│ Assembler     │────▶│ Role Skill    │──────▶│ Deliverable   │
│ (Reads Graph) │     │ (LLM + Tools) │       │ Committer     │
└───────┬───────┘     └───────────────┘       └───────┬───────┘
        │                                             │
        ▼                                             ▼
┌─────────────────────────────────────────────────────────────────┐
│            florque-memory (Default Work-Graph Ontology)          │
│   Goals · Initiatives · Epics · Tasks · Relations · Artifacts   │
└─────────────────────────────────────────────────────────────────┘

```

---

## 3. Working with `florque-memory`'s Default Work-Graph Ontology

The application uses `florque-memory`'s **default work-graph ontology** directly rather than inventing a parallel schema:

* **Hierarchy & Work Items:** `WorkItem` with `kind` = `initiative` $\rightarrow$ `epic` $\rightarrow$ `task` (or `bug`). Spec names map as: Initiative = `WorkItem(kind=initiative)`, Epic = `WorkItem(kind=epic)`, Task = `WorkItem(kind=task)`. `Goal` with `level` = `objective` / `key_result`.
* **Alignment & Context Nodes:** Associated `Goal` entities, ancestor items (parent `Initiative` for an `Epic`; parent `Epic` and grandparent `Initiative` for a `Task`), sibling/related work items, and attached documents/links/deliverables.
* **Lifecycle States:** `proposed` (created by an agent, not yet confirmed by a human; agents must not pick it up) $\rightarrow$ `active` (confirmed; eligible for agent execution) $\rightarrow$ `done` or `cancelled`. `archived` is kept for history only. Blocking is expressed with `depends_on`, not a status.
* **Ontology ownership:** ASDLC owns its ontology (`asdlc/src/asdlc/ontology/asdlc_linkml.yaml`), derived from florque-memory's `workgraph` (v0.2). florque-memory stays generic and is not changed for ASDLC. Further ontology changes are made in ASDLC.
* **Ontology extensions (v1):** a `cancelled` status, a `Deliverable` class with `DeliverableKind` (`commit`, `pull_request`, `document`, `other`), a `produces` edge from `WorkItem` to `Deliverable`, and a rule that a `done` work item must have at least one `produces` deliverable.

### Ontology Adapter Contract

To keep application code clean and decoupled from raw storage calls, wrap `florque-memory` operations behind a thin repository/adapter layer:

* `get_work_item(id)`
* `get_context_neighborhood(work_item_id)` — fetches ancestors (`Initiative`, `Epic`), linked `Goal`s, child/downstream items, and related/dependent work items.
* `create_work_item(...)` / `update_work_item(...)` — creates or mutates downstream work items (`Epic`s, `Task`s). No assignee is stored; the executing skill is chosen at run time.
* `attach_deliverable(work_item_id, deliverable)` — creates a `Deliverable` (`kind`, `uri` such as a commit URL or PR link, `summary`) and links it to the work item with `produces`.
* `transition_status(work_item_id, next_status, evidence)` — updates status. The graph has no evidence field, so `evidence` is written into the `Deliverable` summary or the item summary. Moving to `done` is rejected by the ontology unless at least one deliverable is linked.

---

### Retrieval beyond the workflow

Workflow commands cover state transitions and deliverables. Analytics and observation use two more paths, both
bound to the registered ontology:

* **Generic tools:** `recall_context`, `search_memory`, `get_entity`, `get_context`, passed through `asdlc graph`.
* **Validated free-form query:** `asdlc query` checks Cypher against the ontology (labels, relationship types,
  properties, enum values, write keywords), then runs it on a read-only handle, so the database refuses writes.

---

## 4. Context Assembly Protocol

Whenever the user asks the agent to pick and process a work item, the **Context Assembler** builds a structured execution brief from the graph before role reasoning begins:

1. **Target Work Item:** ID, type (`Initiative`, `Epic`, `Task`, etc.), title, description/acceptance criteria, current status, and existing attachments.
2. **Ancestor Chain:**
* If processing an `Epic`: parent `Initiative` (goal, scope, constraints).
* If processing a `Task`: parent `Epic` and grandparent `Initiative`.


3. **Linked Goals:** Any `Goal` nodes connected to the target item or its ancestors so decisions stay aligned with measurable outcomes.
4. **Related & Downstream Work Items:**
* Existing child items (e.g., `Epic`s under an `Initiative`, `Task`s under an `Epic`).
* Sibling, dependency, or related work items that constrain scope, sequencing, or interfaces.


5. **Existing Attachments / Docs:** Previously linked specs, design docs, notes, or prior commits/PRs on the item or ancestors.

---

## 5. Role-Based Skills & Deliverable Contracts

Each role is implemented as a skill module defining:

1. **Trigger / Scope:** Which work-item type(s) and task descriptions it handles.
2. **Context Focus:** Which parts of the assembled graph neighborhood it prioritizes.
3. **Required Graph Mutations & Deliverables:** What must be written to `florque-memory` before the work item can be marked completed.

### 5.1 Product Owner (`product-owner`)

* **Primary Target:** `WorkItem` with `kind=initiative` (or top-level product framing items).
* **Responsibility:** Translates initiative intent, linked goals, and context into well-scoped `Epic`s.
* **Required Graph Outputs:**
* Creates or updates downstream `Epic` work items linked to the `Initiative`, with clear scope, value/outcome framing, and acceptance criteria.
* Attaches or links product/requirements documentation (`doc` link/reference) if produced or updated.
* Updates the `Initiative` status in the work graph.



### 5.2 Program / Project Manager (`program-manager` / `project-manager`)

* **Primary Target:** `WorkItem` with `kind=epic`.
* **Responsibility:** Breaks an `Epic` down into actionable `Task`s, sequences/relates them appropriately, and **determines which specialist skill fits each `Task` from its description and requirements** (e.g., UI/UX specs to `designer`, implementation to `engineer`, go-to-market/copy/launch docs to `marketer`). The skill is selected at execution time; no assignee is stored.
* **Required Graph Outputs:**
* Creates or modifies downstream `Task` work items under the `Epic`.
* Writes a task description and acceptance criteria clear enough for skill selection and for the required deliverable type to be inferred.
* Wires relevant relationships/dependencies between tasks and attaches planning/coordination doc links if applicable.
* Updates the `Epic` status in the work graph.



### 5.3 Engineer (`engineer`)

* **Primary Target:** Implementation `WorkItem`s with `kind=task` (or `bug`).
* **Responsibility:** Implements the requested code/technical change grounded in the task, parent `Epic`/`Initiative`, linked `Goal`s, and related items/contracts.
* **Required Graph Outputs:**
* Creates a `Deliverable` (`kind`: `commit` and/or `pull_request`; `uri`: commit URL or PR link) and links it to the `Task` with `produces`.
* Updates the `Task` status in the work graph.



### 5.4 Designer, Marketer & Other Specialist Roles (`designer`, `marketer`, etc.)

* **Primary Target:** Non-code specialist `WorkItem`s (`kind=task`), with the skill chosen from the task description (e.g., design specs, wireframes, campaigns, positioning/launch docs).
* **Responsibility:** Produces the domain deliverable aligned with parent `Epic`/`Initiative` context and linked `Goal`s.
* **Required Graph Outputs:**
* Creates a `Deliverable` (`kind`: `document` or `other`; `uri`: link to the artifact) and links it to the `Task` with `produces`.
* Updates the `Task` status in the work graph.



---

## 6. End-to-End v1 Execution Flow

1. **User Invocation:** User asks the agent to pick a specific work item by ID/name (or pick the next eligible item of a given type) and process it.
2. **Item & Role Resolution:**
* Fetch target work item from `florque-memory`.
* Only `active` items are eligible. `proposed` items are refused until a human confirms them, and `cancelled`, `done` and `archived` items are refused too.
* Select the role skill dynamically from item kind and description (e.g., `initiative` $\rightarrow$ `product-owner`, `epic` $\rightarrow$ `program-manager`, `task` $\rightarrow$ specialist skill chosen from its description).


3. **Context Hydration:** Fetch ancestors (`Initiative`, `Epic`), linked `Goal`s, related/existing child work items, and attached docs/links.
4. **Role Execution:** Run the role skill with the hydrated context and available tools (repo/git/PR tools, doc creation/linking tools, graph mutation tools).
5. **Post-Execution Contract Validation (Before Finalizing State):**
* Verify role-specific deliverable requirements are present:
* `product-owner`: downstream `Epic`s created/updated (and doc link attached if applicable).
* `program-manager`: downstream `Task`s created/updated with a description sufficient for skill selection.
* `engineer`: at least one `Deliverable` (commit or PR) linked with `produces`.
* `designer` / `marketer` / other non-code roles: at least one `Deliverable` (document or other) linked with `produces`.
* Ontology-enforced for every role: a `done` work item must have at least one `produces` deliverable.


* If a required deliverable is missing, prompt/retry the skill to attach it rather than silently marking the item done.


6. **Graph State Commit:** Persist status update, created/modified work items, relationships, and deliverable attachments in `florque-memory`, then return a concise summary of what changed in the graph.

---

## 7. v1 Scope & Deferrals

### In Scope for v1

* Direct usage of `florque-memory`'s default work-graph ontology.
* User-triggered execution of individual work items (`Initiative`, `Epic`, `Task`, etc.).
* Full ancestor (`Initiative`, `Epic`), `Goal`, and related-item context assembly.
* Role skills for `product-owner`, `program-manager` (task breakdown with description-driven skill fit), `engineer` (commit/PR deliverable), and specialist roles such as `designer` / `marketer` (document deliverable).
* Graph state updates and deliverable recording on completion.

### Explicitly Out of Scope for v1 (Future Iterations)

* Unattended continuous background loop / autonomous queue daemon.
* Multi-agent parallel execution or Git worktree isolation/merge queues.
* Custom ontology extensions beyond the v1 changes listed in section 3.
* Role-based access enforcement. `member_of` roles are not checked by the engine in v1. Agents are gated by `proposed` status instead.