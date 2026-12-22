"""Context Assembler: builds the execution brief for one work item from florque-memory.

The brief is what a role skill reads before it does any work (spec section 4): the target item,
its ancestor chain, linked goals, children, siblings, dependencies, documents, signals and the
deliverables already produced.
"""

from __future__ import annotations

from typing import Any

from .mem import MemClient
from .roles import Role, route

_DROP = {"created_at", "updated_at", "created_by", "updated_by"}


def _brief_node(node: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in node.items() if k not in _DROP}


def assemble(mem: MemClient, item_id: str) -> dict[str, Any]:
    ctx = mem.call("get_context", id=item_id)
    target = ctx["node"]
    if target.get("class") != "WorkItem":
        raise ValueError(f"`{item_id}` is a {target.get('class')}, not a WorkItem")

    ancestors = [_brief_node(a) for a in ctx["ancestors"]]  # nearest parent first, Project last
    links = ctx["links"]

    goals = [_brief_node(l["node"]) for l in links if l["node"]["class"] == "Goal"]
    documents = [
        _brief_node(l["node"])
        for l in links
        if l["node"]["class"] in ("Document", "Signal") and l["direction"] == "in"
    ]
    dependencies = [
        _brief_node(l["node"])
        for l in links
        if l["slot"] == "depends_on" and l["direction"] == "out" and l["via"] is None
    ]
    deliverables = [
        _brief_node(l["node"])
        for l in links
        if l["node"]["class"] == "Deliverable" and l["slot"] == "produces" and l["via"] is None
    ]
    children = [_brief_node(c) for c in ctx["children"]]

    siblings: list[dict[str, Any]] = []
    parent = next((a for a in ancestors if a["class"] == "WorkItem"), None)
    if parent is not None:
        found = mem.call(
            "recall_context",
            entity_type="WorkItem",
            filters={"part_of": parent["id"]},
            limit=200,
        )["data"]
        siblings = [_brief_node(s) for s in found if s["id"] != item_id]

    role: Role = route(target.get("kind", ""), target.get("title", ""), target.get("summary", ""))
    return {
        "target": _brief_node(target),
        "role": role.name,
        "skill": role.skill,
        "ancestors": ancestors,
        "goals": goals,
        "children": children,
        "siblings": siblings,
        "dependencies": dependencies,
        "documents": documents,
        "deliverables": deliverables,
    }
