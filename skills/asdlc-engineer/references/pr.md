# Pull request body

```
## Summary
<smallest view that makes the key point: diff sketch, call tree, or file tree; use the repo's terms>

## Evidence
- Before: <failing test output or before-screenshot>
  After: <passing test output or after-screenshot>

## Merge danger
Door: <one-way or two-way>
Blast radius: <one phrase>
<ramifications, if any>
```

Rank evidence: a screenshot or a before-and-after run of the exact test beats a description. Name the
test that failed and passed. Two-way doors can be undone by a revert; one-way doors (data migrations,
published contracts, deleted data) need an explicit note and rollback plan.
