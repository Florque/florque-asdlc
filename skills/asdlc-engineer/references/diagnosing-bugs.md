# Diagnosing a bug (kind=bug)

Do not propose a fix before you can reproduce the bug with a command.

## Phases

1. **Build a feedback loop.** One command that goes red on the bug, is deterministic, runs in seconds,
   and that you can run yourself. Ways to build one, most preferred first: a failing test at a seam;
   an HTTP or CLI script against a fixture; a replay of a captured trace; a bisection harness for
   `git bisect run`; a differential check of old versus new behaviour. For a non-deterministic bug,
   raise the reproduction rate first (loop, parallelise, add stress). If you cannot build any loop, say
   so and ask for the missing access, artifact, or permission to add instrumentation.
2. **Reproduce and minimise.** Confirm the exact symptom from the report. Remove inputs one at a time
   until every remaining element is needed for the failure.
3. **Hypothesise.** Write 3-5 ranked, falsifiable hypotheses in the form: "If <X> is the cause, then
   changing <Y> makes the bug disappear." Show the ranked list before testing.
4. **Instrument.** Each probe tests one prediction. Change one variable at a time. Prefer a debugger,
   then targeted logs. Never "log everything and grep". Tag every temporary log (for example
   `[DEBUG-<id>]`) so cleanup is mechanical.
5. **Fix with a regression test.** Write the regression test at the seam that exercises the real bug
   pattern, watch it fail, fix, watch it pass, then re-run the phase 1 loop. If no correct seam
   exists, that is itself a finding to record.
6. **Clean up.** The loop no longer reproduces the bug, the regression test passes, every debug tag is
   removed (grep for it), throwaway files are deleted, and the confirmed cause is in the commit or PR
   message.

Skip a phase only when you can state why it does not apply.
