# Open questions: ask, else log and stop

Use this when a decision is needed that the brief does not settle (scope, product behaviour, design
choice, a trade-off only the owner can make). Facts are never questions: look them up in the graph or
the repository first. Decisions belong to the user.

## When a human is in the session

Ask in rounds. Each round contains every decision whose prerequisites are already settled, numbered,
each with a recommended answer:

```
Q1 - <short title>: <the question>
  Recommended: <your answer>
```

Word each question so that "yes" accepts the recommended answer. Do not act on a decision until the
user has answered it. Stop when no open decision remains, then continue the role procedure.

## When no human is available (headless or unattended run)

1. Do not invent answers. Product and UX answers are never guessed.
2. Record each open question on the item: re-run `scripts/asdlc graph remember_entity` with the item's
   own id and its existing summary plus an `Open question: <text>` line (remember_entity upserts by id).
3. Report the list and stop. Do not deliver or transition the item.
