# Test-first delivery

Work one vertical slice at a time. A slice is one behaviour through the public interface the caller
uses, at a seam the team has agreed.

## The loop

1. Red: write one test for the behaviour and run it. It must fail for the right reason.
2. Green: write the least code that makes the test pass.
3. Repeat for the next behaviour. Refactoring is separate: do it after green, when the tests pin the
   behaviour, and keep it out of the red-green steps.

Do not write all tests first and all code second. That is horizontal slicing and it hides design
mistakes until the end.

## Good tests

- Verify behaviour through the public interface, not implementation details. The test should survive a
  refactor that keeps the behaviour.
- Use expected values from an independent source (a specification, a hand-worked example, a known
  input and output), never by recomputing the code's own logic.
- Mock only at the boundary you do not control, and take the mock's behaviour from the real dependency's
  contract, not from what the code expects.

## Anti-patterns to reject

- **Implementation-coupled:** the test mocks internals or reads storage directly. Symptom: it breaks on a
  refactor while behaviour is unchanged.
- **Tautological:** `expect(add(a, b)).toBe(a + b)` restates the code.
- **Mock drift:** the mock returns what the real dependency would never return.
- **Horizontal slicing:** all tests, then all code.
