"""Role registry and deterministic routing.

A work item is routed to a role skill from its `kind` and, for tasks and bugs, from keywords in
its title and summary. Each role declares what its finished work must contain (see `contracts`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

STATUSES = ("proposed", "active", "done", "cancelled", "archived")
DELIVERABLE_KINDS = ("commit", "pull_request", "document", "other")


@dataclass(frozen=True)
class Role:
    name: str
    skill: str
    kinds: tuple[str, ...]  # work item kinds this role executes
    keywords: tuple[str, ...] = ()  # routing hints in title/summary (tasks and bugs only)
    deliverable_kinds: tuple[str, ...] = ()  # done needs one linked deliverable of any of these kinds
    child_kinds: tuple[str, ...] = ()  # done needs at least one child work item of any of these kinds


ROLES: dict[str, Role] = {
    role.name: role
    for role in [
        Role("product-owner", "asdlc-product-owner", ("initiative",), child_kinds=("epic",)),
        Role("program-manager", "asdlc-program-manager", ("epic",), child_kinds=("task", "bug")),
        Role(
            "engineer",
            "asdlc-engineer",
            ("task", "bug"),
            deliverable_kinds=("commit", "pull_request"),
        ),
        Role(
            "designer",
            "asdlc-designer",
            ("task", "bug"),
            keywords=("design", "designs", "wireframe", "wireframes", "mockup", "prototype", "ux", "ui", "figma"),
            deliverable_kinds=("document", "other"),
        ),
        Role(
            "marketer",
            "asdlc-marketer",
            ("task", "bug"),
            keywords=(
                "campaign",
                "copy",
                "launch",
                "positioning",
                "marketing",
                "messaging",
                "go-to-market",
                "announcement",
                "newsletter",
            ),
            deliverable_kinds=("document", "other"),
        ),
    ]
}

DEFAULT_TASK_ROLE = "engineer"


def _mentions(keywords: tuple[str, ...], text: str) -> bool:
    return any(re.search(rf"(?<![\w-]){re.escape(k)}(?![\w-])", text) for k in keywords)


def route(kind: str, title: str = "", summary: str = "", override: str | None = None) -> Role:
    """Pick the role that executes a work item. `override` names a role explicitly."""
    if override is not None:
        if override not in ROLES:
            raise ValueError(f"unknown role `{override}`; known: {', '.join(ROLES)}")
        role = ROLES[override]
        if kind not in role.kinds:
            raise ValueError(f"role `{override}` executes {', '.join(role.kinds)}, not `{kind}`")
        return role

    if kind == "initiative":
        return ROLES["product-owner"]
    if kind == "epic":
        return ROLES["program-manager"]
    if kind in ("task", "bug"):
        text = f"{title} {summary}".lower()
        for name in ("designer", "marketer"):
            if _mentions(ROLES[name].keywords, text):
                return ROLES[name]
        return ROLES[DEFAULT_TASK_ROLE]
    raise ValueError(f"no role executes work items of kind `{kind}`")
