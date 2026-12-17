"""Pre- and post-execution contract checks, and the one state-changing path for work items.

Start: only `active` items are picked up. `proposed` items wait for a human to confirm them.
Finish: moving to `done` needs at least one linked deliverable (also enforced by the ontology)
and the role's own deliverable requirements from `roles.Role`.
"""

from __future__ import annotations

from typing import Any

from .brief import assemble
from .mem import MemClient
from .roles import DELIVERABLE_KINDS, STATUSES, Role, route


class GateError(Exception):
    """A contract check refused the change. `issues` says why."""

    def __init__(self, issues: list[str]):
        super().__init__("; ".join(issues))
        self.issues = issues


def check_start(target: dict[str, Any]) -> list[str]:
    status = target.get("status")
    if status != "active":
        return [f"status is `{status}`; only `active` items are picked up (a human confirms proposed items)"]
    return []


def check_finish(brief: dict[str, Any], role: Role, pending: list[dict[str, Any]] = ()) -> list[str]:
    """Why the item cannot be `done` yet. `pending` are deliverables about to be written (evidence)."""
    issues: list[str] = []
    deliverables = [*brief["deliverables"], *pending]
    if not deliverables:
        issues.append("`done` needs at least one deliverable linked with `produces`")
    if role.deliverable_kinds and not any(d.get("kind") in role.deliverable_kinds for d in deliverables):
        issues.append(f"{role.name} needs a deliverable of kind {' or '.join(role.deliverable_kinds)}")
    if role.child_kinds and not any(c.get("kind") in role.child_kinds for c in brief["children"]):
        issues.append(f"{role.name} needs at least one child of kind {' or '.join(role.child_kinds)}")
    return issues


def transition(
    mem: MemClient,
    item_id: str,
    status: str,
    evidence: str | None = None,
    role_override: str | None = None,
) -> dict[str, Any]:
    """Move a work item to `status`. `done` is refused until the role's contract is met.

    `evidence` is stored as an `other` Deliverable linked to the item, so it counts as a result.
    """
    if status not in STATUSES:
        raise ValueError(f"unknown status `{status}`; known: {', '.join(STATUSES)}")

    brief = assemble(mem, item_id)
    target = brief["target"]
    role = route(target.get("kind", ""), target.get("title", ""), target.get("summary", ""), role_override)

    if status == "done":
        pending = [{"kind": "other"}] if evidence else []
        issues = check_finish(brief, role, pending)
        if issues:
            raise GateError(issues)

    evidence_id: str | None = None
    if evidence:
        evidence_id = attach_deliverable(mem, item_id, "other", summary=evidence)["id"]

    mem.call("remember_entity", entity_type="WorkItem", properties={"id": item_id, "status": status})
    return {"id": item_id, "status": status, "role": role.name, "evidence_id": evidence_id}


def attach_deliverable(
    mem: MemClient,
    item_id: str,
    kind: str,
    uri: str | None = None,
    summary: str = "",
    title: str | None = None,
) -> dict[str, Any]:
    """Record what a work item produced: a Deliverable node linked with `produces`.

    `kind` is commit, pull_request, document or other. `uri` is the commit URL, PR link or artifact location.
    """
    if kind not in DELIVERABLE_KINDS:
        raise ValueError(f"unknown deliverable kind `{kind}`; known: {', '.join(DELIVERABLE_KINDS)}")
    brief = assemble(mem, item_id)
    project = brief["ancestors"][-1]
    if not title:
        title = f"{kind}: {brief['target'].get('title', item_id)}"[:79]
    properties: dict[str, Any] = {
        "title": title,
        "summary": summary or title,
        "status": "active",
        "kind": kind,
        "part_of": project["id"],
    }
    if uri:
        properties["uri"] = uri
    deliverable_id = mem.call("remember_entity", entity_type="Deliverable", properties=properties)["node"]["id"]
    mem.call("link_entities", from_id=item_id, relation_type="produces", to_id=deliverable_id)
    return {"id": deliverable_id, "item": item_id, "kind": kind}
