# Reviewing a change before delivery

Review the change since its fixed point (the branch's base commit), on two separate axes, and keep the
findings separate so one cannot hide the other.

## The two axes

- **Standards:** violations of the repository's documented standards (cite the rule), plus a short
  smell baseline applied when no documented rule overrides it: mysterious name, duplicated code,
  feature envy (a method that uses another object's data more than its own), data clumps, primitive
  obsession, repeated switches, shotgun surgery, divergent change, speculative generality, message
  chains, middle man, refused bequest. Quote the hunk for each finding.
- **Spec:** every acceptance criterion of the task is met (missing or partial requirements), no work
  outside the task (scope creep), and each requirement is implemented as the spec says (wrong
  implementation). Quote the spec line for each finding.

## Rating findings

1. Verify before rating. A finding that says "this crashes when X" is real only if you can show X happens.
2. Severity: **high** means data loss or corruption, a security exposure, a silently wrong result, or a
   path broken with no workaround. **medium** means broken or wrong but worked around. **low** means
   cosmetic or a minor inconvenience. If unsure between medium and low, pick medium.
3. Drop findings that do not verify. Drop a low finding whose fix adds more complexity than it removes.
4. Deduplicate by root cause, not by location: the same line can hide two causes.

## Loop

Fix high and medium findings, then review again. Stop after five fix iterations and escalate to the
user with the remaining findings; do not keep iterating on the same problem.
