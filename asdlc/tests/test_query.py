"""Query validation against the ASDLC ontology schema (fixture = real `memory-engine describe` output)."""

import json
from pathlib import Path

import pytest

from asdlc.query import DEFAULT_ROWS, QueryError, check_limit, parse_params, validate
from asdlc.schema import Schema

FIXTURE = Path(__file__).parent / "fixtures" / "asdlc_describe.json"


@pytest.fixture(scope="module")
def schema():
    return Schema.from_describe(json.loads(FIXTURE.read_text()))


def test_valid_queries_pass(schema):
    assert validate("MATCH (w:WorkItem) RETURN w.kind AS kind, w.status AS status, count(*) AS items", schema) == []
    assert validate("MATCH (w:WorkItem)-[:PRODUCES]->(d:Deliverable) WHERE w.status = 'done' RETURN w.id, d.kind", schema) == []
    assert validate("MATCH (w:WorkItem) WHERE w.status IN ['proposed', 'active'] RETURN w.id", schema) == []


def test_unknown_label_suggests_the_closest(schema):
    [issue] = validate("MATCH (w:Wrkitem) RETURN w.id", schema)
    assert "unknown node label `Wrkitem`" in issue and "did you mean WorkItem" in issue


def test_unknown_relationship_type_suggests(schema):
    [issue] = validate("MATCH (w:WorkItem)-[:PRODUCS]->(d:Deliverable) RETURN d.kind", schema)
    assert "unknown relationship type `PRODUCS`" in issue and "PRODUCES" in issue


def test_unknown_property_on_a_bound_variable(schema):
    [issue] = validate("MATCH (w:WorkItem) WHERE w.stauts = 'done' RETURN w.id", schema)
    assert "`w.stauts`" in issue and "did you mean status" in issue


def test_unbound_variables_are_not_guessed(schema):
    assert validate("MATCH (w:WorkItem) RETURN x.id", schema) == []


def test_enum_values_are_checked_in_equality_and_in_lists(schema):
    [eq] = validate("MATCH (w:WorkItem) WHERE w.status = 'doen' RETURN w.id", schema)
    assert "not a value of WorkItem.status" in eq and "done" in eq
    [inlist] = validate("MATCH (w:WorkItem) WHERE w.status IN ['proposed', 'actve'] RETURN w.id", schema)
    assert "'actve'" in inlist


def test_string_contents_do_not_count_as_code(schema):
    assert validate("MATCH (w:WorkItem) WHERE w.title = 'CREATE me; MATCH (x:Nope)' RETURN w.id", schema) == []


def test_comments_are_ignored(schema):
    assert validate("MATCH (w:WorkItem) RETURN w.id // MATCH (x:Nope) RETURN x", schema) == []


@pytest.mark.parametrize("word", ["CREATE", "MERGE", "SET", "DELETE", "DETACH DELETE", "DROP", "CALL", "COPY"])
def test_write_keywords_are_rejected(schema, word):
    issues = validate(f"MATCH (w:WorkItem) {word} w RETURN w.id", schema)
    assert any("read-only" in i for i in issues)


def test_must_start_with_a_read_clause_and_return(schema):
    assert any("must start with" in i for i in validate("CREATE (x:WorkItem {id:'z'}) RETURN x", schema))
    assert any("must RETURN" in i for i in validate("MATCH (w:WorkItem)", schema))


def test_one_statement_only(schema):
    assert any("one statement" in i for i in validate("MATCH (w:WorkItem) RETURN w.id; MATCH (x) RETURN x", schema))
    assert validate("MATCH (w:WorkItem) RETURN w.id;", schema) == []


def test_empty_query(schema):
    assert validate("   ", schema) == ["the query is empty"]


def test_schema_summary_lists_values_and_relationships(schema):
    summary = schema.summary()
    assert summary["classes"]["WorkItem"]["properties"]["status"]["values"] == [
        "proposed", "active", "done", "cancelled", "archived",
    ]
    assert "PRODUCES" in summary["relationship_types"]
    assert summary["classes"]["WorkItem"]["relationships"]["produces"]["rel_type"] == "PRODUCES"


def test_params_and_limits():
    assert parse_params(("n=3", "s=active", "xs=[1,2]")) == {"n": 3, "s": "active", "xs": [1, 2]}
    with pytest.raises(QueryError):
        parse_params(("novalue",))
    assert check_limit(DEFAULT_ROWS) == DEFAULT_ROWS
    with pytest.raises(QueryError):
        check_limit(0)
    with pytest.raises(QueryError):
        check_limit(5000)
