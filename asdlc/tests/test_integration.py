"""End to end against the real memory-engine and a temporary data dir. Skipped when the engine is missing."""

import sys
from pathlib import Path

import pytest

from asdlc import registry
from asdlc.contracts import GateError, attach_deliverable, check_start, transition
from asdlc.mem import MemClient, MemError
from asdlc.mem import MemError
from asdlc.query import validate
from asdlc.schema import Schema

ENGINE = Path(sys.executable).parent / "memory-engine"
ONTOLOGY = registry.BUILTIN["asdlc"]

pytestmark = pytest.mark.skipif(not ENGINE.exists(), reason="memory-engine is not installed in this venv")


@pytest.fixture
def mem(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_DATA_DIR", str(tmp_path / "data"))
    client = MemClient(binary=str(ENGINE), ontology=ONTOLOGY)
    client.call("remember_entity", entity_type="Project", properties={"id": "p1", "title": "P", "summary": "s", "status": "active"})
    client.call("remember_entity", entity_type="Goal", properties={
        "id": "g1", "title": "G", "summary": "s", "status": "active", "level": "objective", "part_of": "p1"})
    client.call("remember_entity", entity_type="WorkItem", properties={
        "id": "i1", "title": "Onboarding", "summary": "s", "status": "active", "kind": "initiative",
        "part_of": "p1", "serves": ["g1"]})
    client.call("remember_entity", entity_type="WorkItem", properties={
        "id": "e1", "title": "Signup", "summary": "s", "status": "active", "kind": "epic", "part_of": "i1"})
    client.call("remember_entity", entity_type="WorkItem", properties={
        "id": "t1", "title": "Build signup API", "summary": "s", "status": "active", "kind": "task", "part_of": "e1"})
    return client


def test_client_pins_the_ontology(mem):
    assert mem._base()[1:3] == ["--ontology", str(ONTOLOGY)]
    assert mem.describe()["ontology"] == "asdlc"
    assert mem.call("validate_memory")["valid"] is True


def test_done_needs_a_linked_deliverable(mem):
    with pytest.raises(GateError):
        transition(mem, "t1", "done")
    attach_deliverable(mem, "t1", "commit", uri="https://x/commit/1", summary="c")
    attach_deliverable(mem, "t1", "pull_request", uri="https://x/pr/1", summary="p")
    assert transition(mem, "t1", "done")["status"] == "done"


def test_ontology_refuses_done_without_deliverable_even_without_asdlc_gate(mem):
    with pytest.raises(MemError) as err:
        mem.call("remember_entity", entity_type="WorkItem", properties={"id": "t1", "status": "done"})
    assert any("produces" in issue for issue in err.value.issues)


def test_cancelled_needs_no_deliverable(mem):
    assert transition(mem, "t1", "cancelled", evidence="descoped")["status"] == "cancelled"


def test_tasks_cannot_sit_under_the_project(mem):
    with pytest.raises(MemError):
        mem.call("remember_entity", entity_type="WorkItem", properties={
            "id": "bad", "title": "b", "summary": "s", "status": "active", "kind": "task", "part_of": "p1"})


def test_new_items_default_to_proposed_and_are_not_started(mem):
    mem.call("remember_entity", entity_type="WorkItem", properties={
        "id": "t2", "title": "New", "summary": "s", "kind": "task", "part_of": "e1"})
    node = mem.call("get_context", id="t2")["node"]
    assert node["status"] == "proposed"
    assert check_start(node)


def test_free_form_query_runs_on_florque_memory_read_only(mem):
    schema = Schema.from_describe(mem.describe())
    cypher = "MATCH (w:WorkItem) RETURN w.kind AS kind, count(*) AS n ORDER BY kind"
    assert validate(cypher, schema) == []
    result = mem.call("query_graph", cypher=cypher)
    assert result["backend"] == "ladybug"
    assert result["columns"] == ["kind", "n"]
    assert sorted(result["rows"]) == [["epic", 1], ["initiative", 1], ["task", 1]]
    assert result["truncated"] is False


def test_limit_reports_truncation(mem):
    result = mem.call("query_graph", cypher="MATCH (w:WorkItem) RETURN w.id AS id", limit=2)
    assert len(result["rows"]) == 2 and result["truncated"] is True


def test_write_is_refused_by_the_database_even_past_the_lint(mem):
    # no validate() here on purpose: the database itself must refuse the write
    with pytest.raises(MemError) as err:
        mem.call("query_graph", cypher="CREATE (x:WorkItem {id: 'sneaky'}) RETURN x")
    assert err.value.error == "query_failed" and "read-only" in err.value.message.lower()
    assert mem.call("query_graph", cypher="MATCH (w:WorkItem {id: 'sneaky'}) RETURN w.id AS id")["rows"] == []


def test_no_database_yet(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_DATA_DIR", str(tmp_path / "fresh"))
    fresh = MemClient(binary=str(ENGINE), ontology=ONTOLOGY)
    with pytest.raises(MemError) as err:
        fresh.call("query_graph", cypher="MATCH (w:WorkItem) RETURN w.id")
    assert err.value.error == "database_unavailable"
