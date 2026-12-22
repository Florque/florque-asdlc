# Designing modules

Use these terms exactly when you describe a design choice in a PR or spec.

- **Module:** anything with an interface and an implementation. Avoid "unit", "component", "service" for this.
- **Interface:** everything a caller must know: inputs, outputs, invariants, ordering, error modes,
  configuration, and performance expectations. Avoid "API" and "signature" for this.
- **Depth:** the leverage a module gives callers: much behaviour behind a small interface.
- **Seam:** where a module's interface lives, and where tests and adapters attach.

Principles:

- Depth is a property of the interface, not of the implementation size.
- Deletion test: if deleting a module makes its complexity vanish, it was a pass-through. If the
  complexity reappears across many callers, the module earned its place.
- The interface is the test surface.
- One adapter is a hypothetical seam. Two adapters make it a real one.

Testability: accept dependencies rather than creating them, return results rather than mutating shared
state, and keep the surface area small.
