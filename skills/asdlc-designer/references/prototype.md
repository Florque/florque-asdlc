# Prototypes

Build a prototype only to answer one named question, such as "does this flow make users find the
export?". Otherwise a design document is enough.

- **Throwaway and marked.** Put it near its use, name it as a prototype, and say so in the file header.
- **Runs with one command.** A single HTML file or one script beats a project.
- **No persistence by default.** Keep state in memory. Use a scratch store only when needed, named as
  a prototype.
- **Skip the polish.** No tests, no abstractions, and no error handling beyond what makes it run.
- **Surface the state.** After every action or variant switch, show what changed.
- **Capture the verdict.** Record the answer to the question on the item, and keep the prototype code
  out of the main branch (a throwaway branch, or delete it).
