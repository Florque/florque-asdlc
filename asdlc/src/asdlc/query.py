"""Free-form, read-only graph queries, checked against a registered ontology.

Two layers, deliberately:
1. `validate` (here) is a lint against the ontology: it names unknown labels, relationship types and
   properties, and wrong enum values, with suggestions, so an agent can fix and retry. Write keywords
   are rejected here too, for a clear message.
2. Execution belongs to florque-memory's `query_graph` tool. It runs on a read-only connection on
   whichever backend is configured, so the database refuses writes even if the lint were bypassed.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from typing import Any

from .schema import Schema

MAX_ROWS = 1000
DEFAULT_ROWS = 200

WRITE_WORDS = (
    "CREATE", "MERGE", "SET", "DELETE", "DETACH", "REMOVE", "DROP", "ALTER",
    "COPY", "LOAD", "INSTALL", "ATTACH", "CALL", "EXPORT", "IMPORT",
)
READ_START = ("MATCH", "OPTIONAL", "WITH", "UNWIND", "RETURN")

# string literals (kept in `text`, blanked in `code`) and comments (removed from both)
_TOKEN = re.compile(
    r"(?P<str>'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")|(?P<com>//[^\n]*|/\*.*?\*/)",
    re.S,
)


class QueryError(ValueError):
    def __init__(self, error: str, message: str, issues: list[str] | None = None):
        super().__init__(message)
        self.error = error
        self.message = message
        self.issues = issues or []


@dataclass
class Cleaned:
    text: str  # comments removed, string literals intact (for enum checks)
    code: str  # comments removed, string contents blanked (for keyword and name checks)


def clean(cypher: str) -> Cleaned:
    def keep(m: re.Match) -> str:
        return m.group(0) if m.group("str") else " "

    text = _TOKEN.sub(keep, cypher)

    def blank(m: re.Match) -> str:
        if m.group("str"):
            quote = m.group(0)[0]
            return f"{quote}{quote}"
        return " "

    code = _TOKEN.sub(blank, cypher)
    return Cleaned(text=text, code=code)


def _suggest(word: str, options: list[str]) -> str:
    close = difflib.get_close_matches(word, options, n=3, cutoff=0.6)
    return f" (did you mean {', '.join(close)}?)" if close else ""


def validate(cypher: str, schema: Schema) -> list[str]:
    """Every problem found, in the order a reader would hit them. Empty when the query is acceptable."""
    issues: list[str] = []
    cleaned = clean(cypher)
    code, text = cleaned.code, cleaned.text
    stripped = code.strip().rstrip(";").strip()

    if not stripped:
        return ["the query is empty"]
    if ";" in stripped:
        issues.append("one statement per query: remove the `;` between statements")
    first = re.match(r"[A-Za-z]+", stripped)
    if not first or first.group(0).upper() not in READ_START:
        issues.append(f"a query must start with one of {', '.join(READ_START)}")
    if not re.search(r"\bRETURN\b", code, re.I):
        issues.append("the query must RETURN something")

    for word in WRITE_WORDS:
        if re.search(rf"\b{word}\b", code, re.I):
            issues.append(f"`{word.upper()}` is not allowed: this query is read-only")

    labels = set(schema.classes)
    rel_types = set(schema.rel_types)

    # variable -> node labels it is bound to, and relationship variables
    node_bindings: dict[str, set[str]] = {}
    for var, label in re.findall(r"\(\s*([A-Za-z_]\w*)?\s*:\s*([A-Za-z_]\w*)", code):
        if label not in labels:
            issues.append(f"unknown node label `{label}`{_suggest(label, sorted(labels))}")
        if var:
            node_bindings.setdefault(var, set()).add(label)
    for _, rel in re.findall(r"\[\s*([A-Za-z_]\w*)?\s*:\s*([A-Za-z_]\w*)", code):
        if rel not in rel_types:
            issues.append(
                f"unknown relationship type `{rel}`{_suggest(rel, sorted(rel_types))}"
            )
    rel_vars = set(re.findall(r"\[\s*([A-Za-z_]\w*)\s*:", code))

    # var.prop must exist on the labels the variable is bound to (unbound variables are not guessed)
    seen: set[tuple[str, str]] = set()
    for var, prop in re.findall(r"(?<![\w.$])([A-Za-z_]\w*)\.([A-Za-z_]\w*)", code):
        if var not in node_bindings or (var, prop) in seen:
            continue
        seen.add((var, prop))
        known = {p for label in node_bindings[var] if label in labels for p in schema.properties(label)}
        if known and prop not in known:
            issues.append(
                f"`{var}.{prop}`: no such property on {', '.join(sorted(node_bindings[var]))}"
                f"{_suggest(prop, sorted(known))}"
            )

    # enum values: `n.status = 'x'`, `n.status <> 'x'`, `n.status IN ['x', 'y']`
    def check_enum(var: str, prop: str, literals: list[str]) -> None:
        for label in node_bindings.get(var, ()):
            if label not in labels:
                continue
            values = schema.enum_of(label, prop)
            if values is None:
                continue
            for lit in literals:
                if lit not in values:
                    issues.append(
                        f"`{var}.{prop}` = '{lit}': not a value of {label}.{prop}; "
                        f"allowed: {', '.join(values)}{_suggest(lit, list(values))}"
                    )
            return

    for var, prop, _op, lit in re.findall(
        r"(?<![\w.$])([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s*(=|<>|!=)\s*'((?:\\.|[^'\\])*)'", text
    ):
        if var in rel_vars:
            continue
        check_enum(var, prop, [lit])
    for var, prop, body in re.findall(
        r"(?<![\w.$])([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s+IN\s*\[([^\]]*)\]", text, re.I
    ):
        check_enum(var, prop, re.findall(r"'((?:\\.|[^'\\])*)'", body))

    return issues


def parse_params(pairs: tuple[str, ...]) -> dict[str, Any]:
    """`--param name=value`: the value is JSON when it parses (numbers, booleans, lists), else a string."""
    out: dict[str, Any] = {}
    for pair in pairs:
        name, sep, raw = pair.partition("=")
        if not sep or not name:
            raise QueryError("invalid_param", f"`--param {pair}` must look like name=value")
        try:
            out[name] = json.loads(raw)
        except json.JSONDecodeError:
            out[name] = raw
    return out


def check_limit(limit: int) -> int:
    if not 1 <= limit <= MAX_ROWS:
        raise QueryError("invalid_limit", f"--limit must be between 1 and {MAX_ROWS}")
    return limit


__all__ = [
    "DEFAULT_ROWS", "MAX_ROWS", "QueryError", "check_limit", "clean", "parse_params", "validate",
]
