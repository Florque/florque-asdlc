# Slicing an epic into tasks

## Vertical slices, not layers

Each task is a narrow but complete path through every layer the outcome needs (for example: one
screen, its API route, and its storage), so it can be demonstrated or verified on its own. Do not
split by layer ("set up the database", then "write the API", then "build the UI"): no task is
verifiable until all of them are done.

## Sizing

- One task is one outcome a single fresh working session can finish (about 500 changed lines
  excluding tests).
- If a task needs a refactor first, make it its own prefactor task: "make the change easy, then make
  the easy change".
- A wide refactor that touches many callers uses expand-contract: add the new path, migrate callers,
  remove the old path, each as its own task.

## Task contents

- Title and summary that say what changes, enough for routing (design and launch tasks name the design
  or campaign work explicitly).
- Acceptance criteria as atomic, checkable statements. Each one is something a reviewer can confirm
  without reading the code's intent from the author.
- `depends_on` only for hard blockers: task A cannot be finished until task B is done. Related work
  is not a dependency.

## Checks before finishing the breakdown

- Every acceptance criterion of the epic is covered by at least one task.
- No dependency cycle, and no task depends on a task that must come after it.
- No task is a horizontal micro-step with no verifiable outcome.
