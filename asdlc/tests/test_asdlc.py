"""Unit tests for routing, contract checks, brief assembly and transitions. No database needed."""

import pytest

from asdlc.brief import assemble
from asdlc.contracts import GateError, check_finish, check_start, transition
from asdlc.mem import MemClient, MemError
from asdlc.roles import ROLES, route


def node(id, cls="WorkItem", **props):
    return {"class": cls, "id": id, "title": props.pop("title", id), "summary": "s", **props}


class Scripted:
    """Replays canned envelopes per tool and records every call."""

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def __call__(self, tool, args):
        self.calls.append((tool, args))
        response = self.responses[tool]
        return response(args) if callable(response) else response


def ok(**body):
    return {"status": "success", **body}


# ---------------------------------------------------------------- routing


@pytest.mark.parametrize(
    "kind,title,summary,role",
    [
        ("initiative", "Onboarding", "", "product-owner"),
        ("epic", "Signup", "", "program-manager"),
        ("task", "Build signup form", "API wiring", "engineer"),
        ("bug", "Login fails on Safari", "", "engineer"),
        ("task", "Design onboarding wireframes", "", "designer"),
        ("task", "Launch campaign copy", "email sequence", "marketer"),
        ("task", "Redesign the cache layer", "", "engineer"),  # word boundary: not "design"
    ],
)
def test_route(kind, title, summary, role):
    assert route(kind, title, summary).name == role


def test_route_override_and_errors():
    assert route("task", override="designer").name == "designer"
    with pytest.raises(ValueError, match="executes"):
        route("initiative", override="engineer")
    with pytest.raises(ValueError, match="unknown role"):
        route("task", override="wizard")
    with pytest.raises(ValueError, match="no role"):
        route("goal")


def test_every_routed_role_has_a_skill_name():
    assert {r.skill for r in ROLES.values()} == {
        "asdlc-product-owner", "asdlc-program-manager", "asdlc-engineer", "asdlc-designer", "asdlc-marketer",
    }


# ---------------------------------------------------------------- contracts


def test_start_only_for_active():
    assert check_start({"status": "active"}) == []
    issues = check_start({"status": "proposed"})
    assert issues and "proposed" in issues[0]


def brief(deliverables=(), children=()):
    return {"deliverables": list(deliverables), "children": list(children)}


def test_finish_requires_a_deliverable_for_every_role():
    engineer = ROLES["engineer"]
    assert "at least one deliverable" in check_finish(brief(), engineer)[0]
    assert check_finish(brief([{"kind": "commit"}]), engineer) == []


def test_engineer_needs_commit_or_pull_request_not_document():
    issues = check_finish(brief([{"kind": "document"}]), ROLES["engineer"])
    assert issues == ["engineer needs a deliverable of kind commit or pull_request"]


def test_designer_accepts_document_and_marketer_other():
    assert check_finish(brief([{"kind": "document"}]), ROLES["designer"]) == []
    assert check_finish(brief([{"kind": "other"}]), ROLES["marketer"]) == []


def test_product_owner_needs_epics_and_pm_needs_tasks():
    po = ROLES["product-owner"]
    assert check_finish(brief([{"kind": "document"}], children=[{"kind": "task"}]), po) == [
        "product-owner needs at least one child of kind epic"
    ]
    assert check_finish(brief([{"kind": "document"}], children=[{"kind": "epic"}]), po) == []
    pm = ROLES["program-manager"]
    assert check_finish(brief([{"kind": "other"}], children=[{"kind": "task"}]), pm) == []


def test_pending_evidence_counts_toward_the_gate():
    assert check_finish(brief(), ROLES["designer"], pending=[{"kind": "other"}]) == []


# ---------------------------------------------------------------- brief


def context_for(target, **extra):
    base = {
        "node": target,
        "ancestors": [node("i1", kind="initiative"), node("p1", cls="Project", summary="s")],
        "children": [],
        "links": [],
    }
    base.update(extra)
    return base


def test_brief_collects_goals_documents_deliverables_and_siblings():
    task = node("t1", kind="task", title="Build form", status="active")
    links = [
        {"direction": "out", "slot": "serves", "via": "i1", "node": {"class": "Goal", "id": "g1", "level": "objective"}},
        {"direction": "in", "slot": "about", "via": "i1", "node": {"class": "Document", "id": "d1", "kind": "spec"}},
        {"direction": "out", "slot": "produces", "via": None, "node": {"class": "Deliverable", "id": "r1", "kind": "commit"}},
        {"direction": "out", "slot": "depends_on", "via": None, "node": node("t0", kind="task")},
    ]
    responses = {
        "get_context": ok(**context_for(task, links=links)),
        "recall_context": ok(data=[node("t1", kind="task"), node("t2", kind="task")]),
    }
    runner = Scripted(responses)
    result = assemble(MemClient(runner=runner), "t1")

    assert result["role"] == "engineer" and result["skill"] == "asdlc-engineer"
    assert [g["id"] for g in result["goals"]] == ["g1"]
    assert [d["id"] for d in result["documents"]] == ["d1"]
    assert [d["id"] for d in result["deliverables"]] == ["r1"]
    assert [d["id"] for d in result["dependencies"]] == ["t0"]
    assert [s["id"] for s in result["siblings"]] == ["t2"]  # the target itself is excluded
    assert ("recall_context", {"entity_type": "WorkItem", "filters": {"part_of": "i1"}, "limit": 200}) in runner.calls


def test_brief_rejects_non_work_items():
    runner = Scripted({"get_context": ok(**context_for(node("g1", cls="Goal")))})
    with pytest.raises(ValueError, match="not a WorkItem"):
        assemble(MemClient(runner=runner), "g1")


# ---------------------------------------------------------------- transition


def test_done_without_deliverable_is_refused_and_writes_nothing():
    task = node("t1", kind="task", title="Build form", status="active")
    runner = Scripted({"get_context": ok(**context_for(task)), "recall_context": ok(data=[])})
    with pytest.raises(GateError) as err:
        transition(MemClient(runner=runner), "t1", "done")
    assert any("deliverable" in issue for issue in err.value.issues)
    assert {tool for tool, _ in runner.calls} <= {"get_context", "recall_context"}  # reads only, no writes


def test_designer_done_with_evidence_writes_deliverable_link_and_status():
    task = node("t1", kind="task", title="Design onboarding wireframes", status="active")
    runner = Scripted({
        "get_context": ok(**context_for(task)),
        "recall_context": ok(data=[]),
        "remember_entity": lambda args: ok(node={"id": "r9"}),
        "link_entities": ok(),
    })
    result = transition(MemClient(runner=runner), "t1", "done", evidence="Wireframes in Figma")
    assert result == {"id": "t1", "status": "done", "role": "designer", "evidence_id": "r9"}
    writes = [(tool, args) for tool, args in runner.calls if tool in ("remember_entity", "link_entities")]
    assert writes[0][1]["entity_type"] == "Deliverable"
    assert writes[0][1]["properties"]["part_of"] == "p1"  # Project is the last ancestor
    assert writes[1] == ("link_entities", {"from_id": "t1", "relation_type": "produces", "to_id": "r9"})
    assert writes[2] == ("remember_entity", {"entity_type": "WorkItem", "properties": {"id": "t1", "status": "done"}})


def test_cancelled_needs_no_deliverable():
    task = node("t1", kind="task", title="Dropped", status="active")
    runner = Scripted({
        "get_context": ok(**context_for(task)),
        "recall_context": ok(data=[]),
        "remember_entity": ok(node={"id": "t1"}),
    })
    assert transition(MemClient(runner=runner), "t1", "cancelled")["status"] == "cancelled"


def test_unknown_status_is_rejected_before_any_call():
    runner = Scripted({})
    with pytest.raises(ValueError, match="unknown status"):
        transition(MemClient(runner=runner), "t1", "blocked")
    assert runner.calls == []


def test_memory_errors_surface_with_issues():
    envelope = {"status": "error", "error": "validation_error", "message": "not saved", "issues": ["x"]}
    client = MemClient(runner=Scripted({"get_context": envelope}))
    with pytest.raises(MemError) as err:
        client.call("get_context", id="nope")
    assert err.value.issues == ["x"] and err.value.error == "validation_error"


def test_attach_deliverable_creates_node_and_produces_link():
    from asdlc.contracts import attach_deliverable

    task = node("t1", kind="task", title="Build form", status="active")
    runner = Scripted({
        "get_context": ok(**context_for(task)),
        "recall_context": ok(data=[]),
        "remember_entity": ok(node={"id": "r1"}),
        "link_entities": ok(),
    })
    result = attach_deliverable(MemClient(runner=runner), "t1", "pull_request", uri="https://x/pr/1")
    assert result == {"id": "r1", "item": "t1", "kind": "pull_request"}
    props = next(args["properties"] for tool, args in runner.calls if tool == "remember_entity")
    assert props["kind"] == "pull_request" and props["uri"] == "https://x/pr/1" and props["part_of"] == "p1"
    assert ("link_entities", {"from_id": "t1", "relation_type": "produces", "to_id": "r1"}) in runner.calls


def test_attach_deliverable_rejects_unknown_kind():
    from asdlc.contracts import attach_deliverable

    with pytest.raises(ValueError, match="unknown deliverable kind"):
        attach_deliverable(MemClient(runner=Scripted({})), "t1", "spreadsheet")
