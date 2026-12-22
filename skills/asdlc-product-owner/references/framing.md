# Framing an initiative

Read the initiative, its goals (`serves`), its existing epics, and any product document on it before
deciding anything.

## Size the work by blast radius, not by team or calendar

- **Standalone:** one capability that one actor uses. Keep it as a task, not an epic.
- **Epic:** one capability that spans several tasks. Each epic is one capability.
- **Initiative:** several capabilities that together move one goal.

Do not split rollout, pilot, or migration phases into separate epics. Those are delivery steps for one
epic, not separate outcomes.

## Outcomes, not phases

Each epic states the outcome it serves in one sentence that names the user and the change. A
"set up the database" or "build the API" epic is a phase, not an outcome: rewrite it as the capability
it enables.

## What to decide per epic

- Outcome, scope, and what is out of scope. Out of scope is required; it prevents scope creep later.
- Acceptance criteria that are verifiable and say how success is measured (a number, an observable
  behaviour, or a signal in the graph).
- The goal it serves, if it changes that goal's result.

## Coverage before finishing

- Every goal the initiative serves is covered by at least one epic.
- No two epics describe the same capability.
- No epic is left without an outcome.

## Open decisions

If scope, priority, or a trade-off is not settled by the brief, follow the open-questions protocol
(`asdlc-workflow/references/open-questions.md`). Product answers are never guessed.
