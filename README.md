# ASDLC workflow layer

Installable workflow layer for coding agents, built on [florque-memory](florque-memory/README.md).
It adds role skills that process one work item at a time and record every result in the work graph.

- `florque-memory/`: submodule. Provides the `memory-engine` CLI and the `workgraph-memory` skill.
- `asdlc/`: the `asdlc` CLI and the ASDLC ontology (`asdlc/src/asdlc/ontology/asdlc_linkml.yaml`). Routes work
  items to roles, builds execution briefs, enforces the start and finish contracts, and runs validated read-only queries.
- `skills/`: agent skills. `asdlc-workflow` is the entry point; the five `asdlc-<role>` skills do the work;
  `asdlc-observe` answers analytics questions.
- `scripts/install.sh`: the installer.
- `Florque-asdlc_spec_v1.md`: the specification.

## Install (per project, never global)

Prerequisite: [uv](https://docs.astral.sh/uv/). Nothing is installed globally.

```sh
git clone --recurse-submodules <this repo> ASDLC && cd ASDLC
scripts/install.sh [PROJECT_DIR]
```

`PROJECT_DIR` is the project to install the toolkit into. It must exist. Without it, the toolkit installs
into its own repository. Everything lands inside `PROJECT_DIR`:

| Path | What |
|---|---|
| `.asdlc/venv` | florque-memory (`memory-engine`, from the toolkit's submodule) and the `asdlc` CLI |
| `.asdlc/toolkit` | path of the toolkit that this project was installed from |
| `.asdlc/data` | graph databases and the generated `asdlc-memory` skill |
| `.asdlc/ontologies.json` | ontologies registered for this project (created on demand) |
| `.claude/skills` | links to `asdlc-memory` and the ASDLC skills, read by Claude Code |
| `scripts/asdlc` | the project's CLI wrapper, used by every skill (copied from the toolkit) |

The installer runs `uv sync --frozen` with the toolkit's lock file, builds the memory skill from the ASDLC
ontology, links the skills, and runs `scripts/asdlc doctor`. It never changes the project graph
(`.asdlc/data/asdlc.lbdb`), and it verifies that at the end. Start a new agent session in the project afterwards.

Only `.asdlc/data/asdlc.lbdb` is meant for version control. The venv, toolkit pointer and generated skills are
ignored. Note that `.claude/skills` links are absolute paths to the toolkit, so they are per machine.

## Ontology

The ASDLC ontology is owned by this project. It starts from florque-memory's `workgraph` (v0.2) and evolves
here: edit `asdlc/src/asdlc/ontology/asdlc_linkml.yaml`, then rerun `scripts/install.sh` to regenerate
`asdlc-memory`. florque-memory itself stays generic and is not changed for ASDLC.

Its database is `.asdlc/data/asdlc.lbdb`. Data from a `workgraph` database is not migrated.

```sh
scripts/asdlc ontology list                 # built-in and registered ontologies
scripts/asdlc ontology show                 # labels, properties (types, enum values), relationship types
scripts/asdlc ontology add <name> <file>    # register another ontology; <name> must equal its own name:
scripts/asdlc ontology remove <name>
```

## Queries

`scripts/asdlc query "<cypher>"` runs a free-form query. Every query is checked against the ontology first:
unknown labels, relationship types and properties are rejected with suggestions, enum values are checked, and
write keywords are refused. The database is then opened read-only, so the engine refuses any write even if the
check were bypassed. `--validate-only`, `--param name=value` and `--limit` are available. Queries see cancelled
and archived items too.

Execution is in florque-memory (`query_graph`). It runs on a read-only connection on the configured backend:
Ladybug opens the file read-only, Neo4j uses a read-mode session. The Cypher dialect is the backend's own.

## Use

Ask the agent to process a work item by id:

> Process t1.

The `asdlc-workflow` skill then:

1. runs `asdlc start t1`. It refuses items that are not `active`, so a human confirms proposed items first;
2. reads the brief (ancestors, goals, children, siblings, dependencies, documents, deliverables);
3. runs the role skill named in the output;
4. records deliverables with `asdlc deliver` and moves the item with `asdlc transition t1 done --evidence "..."`.

`done` is refused until the role's deliverables are linked. The refusal lists what is missing.

| Role | Routed from | Done requires |
|---|---|---|
| product-owner | `initiative` | at least one child `epic` |
| program-manager | `epic` | at least one child `task` or `bug` |
| engineer | `task`, `bug` (default) | a `commit` or `pull_request` deliverable |
| designer | `task`, `bug` with design words | a `document` or `other` deliverable |
| marketer | `task`, `bug` with campaign or launch words | a `document` or `other` deliverable |

Every role also requires at least one linked deliverable. Routing is deterministic. Override it
with `scripts/asdlc route <ID> --role <name>` to inspect, or `--role` on `scripts/asdlc transition`.

## Develop

```sh
cd asdlc && uv run pytest
```

Unit tests use a fake memory runner. Query validation runs against a recorded `describe` fixture. Integration
tests run the real engine in a temporary data dir.

## Sources

The role skills adapt method from BMAD-METHOD and Matt Pocock's skills (both MIT). See `skills/SOURCES.md`.
