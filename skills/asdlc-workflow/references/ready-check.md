# Ready-to-work check

Run this before a role does any work on an item. It is a gate on the agent, not a change to the
graph: the `proposed` guard and the contract checks still apply.

An item is ready when all of these hold:

1. **Actionable.** The title and summary say what changes and for whom, in one or two sentences.
2. **Testable.** Each acceptance criterion is a check someone can prove met without asking the author
   what they meant. Vague criteria ("works well", "is fast") are not ready.
3. **Complete context.** The brief has the parent epic and initiative, the goals it serves, and any
   document that fixes a decision the work depends on.
4. **No open questions.** No `Open question:` line is unresolved on the item or its ancestors.
5. **Unblocked.** Every `depends_on` target is `done`.
6. **Fits one session.** It is one user-facing outcome, sized for one working session (about 500
   changed lines excluding tests). Larger work is split first.

If any check fails, stop, name the failed checks, and return to `asdlc-workflow` step 1. Do not
start the role procedure on a partly ready item.
