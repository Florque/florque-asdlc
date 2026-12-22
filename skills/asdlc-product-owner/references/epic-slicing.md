# Slicing an initiative into epics

1. List the capabilities the initiative needs, one line each, in the user's words.
2. Merge capabilities that cannot ship without each other into one epic.
3. Split any capability that would hold more than one independent outcome.
4. Order the epics by what the goals need first. Record hard prerequisites as `depends_on` only when
   one epic cannot start until another is done.
5. Check every epic against the framing rules. Rewrite phase-shaped epics as outcomes.

Each epic becomes a WorkItem with `kind=epic`, `part_of` the initiative, and `serves` the goal(s) it
moves. Its summary holds the outcome, scope, and out-of-scope list. Its acceptance criteria are plain,
checkable statements.
