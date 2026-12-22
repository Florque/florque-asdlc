"""`asdlc` command: the deterministic helpers that role skills call.

Every command prints JSON. Refusals and graph errors print an `{"status": "error", ...}` envelope
and exit with code 1, so skills can read the reasons and act on them.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import click

from . import __version__
from .brief import assemble
from .contracts import GateError, attach_deliverable, check_start, transition
from .mem import MemClient, MemError
from .query import DEFAULT_ROWS, MAX_ROWS, QueryError, check_limit, parse_params, validate
from .registry import RegistryError, add, registered, remove, resolve
from .roles import ROLES, route
from .schema import Schema

SKILL_TARGET = Path(os.environ.get("ASDLC_SKILL_DIR") or Path.cwd() / ".claude" / "skills")


def _emit(payload: dict[str, Any], code: int = 0) -> None:
    click.echo(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    if code:
        sys.exit(code)


def _fail(error: str, message: str, issues: list[str] | None = None) -> None:
    envelope: dict[str, Any] = {"status": "error", "error": error, "message": message}
    if issues:
        envelope["issues"] = issues
    _emit(envelope, code=1)


def _mem(ctx: click.Context) -> MemClient:
    return ctx.obj["mem"]


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, package_name="asdlc")
@click.option("--memory-bin", help="memory-engine executable (default: $ASDLC_MEMORY_BIN or memory-engine).")
@click.option("--ontology", help="Registered ontology name or ontology file (default: $ASDLC_ONTOLOGY or `asdlc`).")
@click.pass_context
def main(ctx: click.Context, memory_bin: str | None, ontology: str | None) -> None:
    """ASDLC workflow layer over florque-memory. Every graph call is pinned to one registered ontology."""
    ctx.ensure_object(dict)
    try:
        name, path = resolve(ontology)
    except RegistryError as exc:
        _fail("unknown_ontology", str(exc))
    ctx.obj["ontology"] = name
    ctx.obj["ontology_path"] = path
    ctx.obj["mem"] = MemClient(binary=memory_bin, ontology=path)


@main.command()
@click.argument("item_id")
@click.pass_context
def brief(ctx: click.Context, item_id: str) -> None:
    """Print the execution brief for a work item: ancestors, goals, children, documents, deliverables."""
    try:
        _emit(assemble(_mem(ctx), item_id))
    except (MemError, ValueError) as exc:
        _fail(getattr(exc, "error", "invalid"), str(exc), getattr(exc, "issues", None))


@main.command(name="route")
@click.argument("item_id")
@click.option("--role", "override", type=click.Choice(sorted(ROLES)), help="Force a role instead of routing.")
@click.pass_context
def route_cmd(ctx: click.Context, item_id: str, override: str | None) -> None:
    """Show which role skill executes a work item, and why."""
    try:
        item = _mem(ctx).call("get_context", id=item_id)["node"]
        role = route(item.get("kind", ""), item.get("title", ""), item.get("summary", ""), override)
    except (MemError, ValueError) as exc:
        _fail(getattr(exc, "error", "invalid"), str(exc))
    _emit({"id": item_id, "kind": item.get("kind"), "role": role.name, "skill": role.skill})


@main.command()
@click.argument("item_id")
@click.pass_context
def start(ctx: click.Context, item_id: str) -> None:
    """Check that a work item may be picked up, then print its role and execution brief."""
    mem = _mem(ctx)
    try:
        brief_data = assemble(mem, item_id)
    except (MemError, ValueError) as exc:
        _fail(getattr(exc, "error", "invalid"), str(exc), getattr(exc, "issues", None))
    issues = check_start(brief_data["target"])
    if issues:
        _fail("not_ready", f"`{item_id}` cannot be picked up", issues)
    _emit({"status": "ready", "role": brief_data["role"], "skill": brief_data["skill"], "brief": brief_data})


@main.command(name="deliver")
@click.argument("item_id")
@click.option("--kind", "kind", required=True, type=click.Choice(["commit", "pull_request", "document", "other"]))
@click.option("--uri", help="Commit URL, PR link, or artifact location.")
@click.option("--summary", default="", help="What the deliverable is, in one to three sentences.")
@click.option("--title", help="Short title (defaults to the kind and item title).")
@click.pass_context
def deliver(ctx: click.Context, item_id: str, kind: str, uri: str | None, summary: str, title: str | None) -> None:
    """Record a deliverable (commit, PR, document or other) produced by a work item."""
    try:
        result = attach_deliverable(_mem(ctx), item_id, kind, uri=uri, summary=summary, title=title)
    except (MemError, ValueError) as exc:
        _fail(getattr(exc, "error", "invalid"), str(exc), getattr(exc, "issues", None))
    _emit({"status": "success", **result})


@main.command(name="transition")
@click.argument("item_id")
@click.argument("status")
@click.option("--evidence", help="What was done. Stored as an `other` deliverable linked to the item.")
@click.option("--role", "override", type=click.Choice(sorted(ROLES)), help="Force a role instead of routing.")
@click.pass_context
def transition_cmd(ctx: click.Context, item_id: str, status: str, evidence: str | None, override: str | None) -> None:
    """Move a work item to STATUS. `done` is refused until the role's deliverables are linked."""
    try:
        result = transition(_mem(ctx), item_id, status, evidence, override)
    except GateError as exc:
        _fail("contract_violation", "work item not finished", exc.issues)
    except (MemError, ValueError) as exc:
        _fail(getattr(exc, "error", "invalid"), str(exc), getattr(exc, "issues", None))
    _emit({"status": "success", **result})


@main.command(name="graph")
@click.argument("tool")
@click.argument("arguments", required=False)
@click.pass_context
def graph(ctx: click.Context, tool: str, arguments: str | None) -> None:
    """Call a florque-memory tool on this project's ontology. ARGUMENTS is a JSON object, or `-` for stdin."""
    try:
        raw = sys.stdin.read() if arguments == "-" else (arguments or "{}")
        args = json.loads(raw)
    except json.JSONDecodeError as exc:
        _fail("invalid_json", f"arguments are not valid JSON: {exc}")
    if not isinstance(args, dict):
        _fail("invalid_json", "arguments must be a JSON object")
    try:
        envelope = _mem(ctx).call(tool, **args)
    except MemError as exc:
        _fail(exc.error, exc.message, exc.issues)
    _emit(envelope)


@main.group()
def ontology() -> None:
    """Manage the ontologies this project can use: list, show, add, remove."""


@ontology.command(name="list")
def ontology_list() -> None:
    """List registered ontologies and where they live."""
    _emit({"status": "success", "ontologies": {name: str(path) for name, path in sorted(registered().items())}})


@ontology.command(name="show")
@click.argument("name", required=False)
@click.pass_context
def ontology_show(ctx: click.Context, name: str | None) -> None:
    """Print the queryable schema of an ontology: labels, properties with types and enum values, relationship types."""
    try:
        target = _client_for(ctx, name)
        _emit({"status": "success", **Schema.from_describe(target.describe()).summary()})
    except (RegistryError, MemError) as exc:
        _fail(getattr(exc, "error", "registry"), str(exc), getattr(exc, "issues", None))


@ontology.command(name="add")
@click.argument("name")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
def ontology_add(name: str, file: str) -> None:
    """Register an ontology file for this project. NAME must equal the ontology's own name."""
    try:
        entries = add(name, file)
    except RegistryError as exc:
        _fail("registry", str(exc))
    _emit({"status": "success", "registered": name, "user_ontologies": entries})


@ontology.command(name="remove")
@click.argument("name")
def ontology_remove(name: str) -> None:
    """Unregister an ontology. Its database file is kept."""
    try:
        entries = remove(name)
    except RegistryError as exc:
        _fail("registry", str(exc))
    _emit({"status": "success", "removed": name, "user_ontologies": entries})


@main.command(name="query")
@click.argument("cypher")
@click.option("--ontology", "target", help="Registered ontology name or file (default: the project ontology).")
@click.option("--param", "params", multiple=True, help="Query parameter as name=value (JSON values allowed).")
@click.option("--limit", default=DEFAULT_ROWS, show_default=True, help=f"Maximum rows (1-{MAX_ROWS}).")
@click.option("--validate-only", is_flag=True, help="Only check the query against the ontology; do not run it.")
@click.pass_context
def query_cmd(ctx: click.Context, cypher: str, target: str | None, params: tuple[str, ...], limit: int, validate_only: bool) -> None:
    """Run a free-form, read-only Cypher query, checked against the ontology first. CYPHER may be `-` for stdin."""
    try:
        text = sys.stdin.read() if cypher == "-" else cypher
        client = _client_for(ctx, target)
        schema = Schema.from_describe(client.describe())
        issues = validate(text, schema)
        if issues:
            _fail("invalid_query", "the query does not match the ontology", issues)
        if validate_only:
            _emit({"status": "valid", "ontology": schema.name})
            return
        result = client.call("query_graph", cypher=text, params=parse_params(params), limit=check_limit(limit))
    except QueryError as exc:
        _fail(exc.error, exc.message, exc.issues)
    except (RegistryError, MemError) as exc:
        _fail(getattr(exc, "error", "registry"), str(exc), getattr(exc, "issues", None))
    _emit({"status": "success", "ontology": schema.name, **result})


def _client_for(ctx: click.Context, name: str | None) -> MemClient:
    """The project's client, or one pinned to another registered ontology."""
    if not name:
        return _mem(ctx)
    _, path = resolve(name)
    return MemClient(binary=_mem(ctx).binary, ontology=path)


@main.command()
@click.pass_context
def doctor(ctx: click.Context) -> None:
    """Check the project: memory-engine, the ASDLC ontology, graph validity, skill links."""
    checks: dict[str, Any] = {}
    client = _mem(ctx)
    binary = shutil.which(client.binary)
    checks["memory_engine"] = {"ok": binary is not None, "path": binary}
    checks["ontology"] = {"name": ctx.obj["ontology"], "path": str(ctx.obj["ontology_path"])}

    if binary:
        try:
            described = client.describe()
            text = json.dumps(described)
            ok = all(token in text for token in ('"Deliverable"', '"produces"', '"cancelled"'))
            checks["ontology_v1"] = {
                "ok": ok,
                "detail": "Deliverable class, produces edge and cancelled status are present"
                if ok
                else "the ontology is missing ASDLC v1 elements; check asdlc/src/asdlc/ontology/",
            }
        except MemError as exc:
            checks["ontology_v1"] = {"ok": False, "detail": exc.message}
        try:
            valid = client.call("validate_memory")
            checks["graph_valid"] = {"ok": bool(valid.get("valid")), "issues": valid.get("issues", [])}
        except MemError as exc:
            if exc.error == "database_unavailable" and "no graph exists" in exc.message.lower():
                checks["graph_valid"] = {"ok": True, "detail": "no graph yet; it is created by the first write"}
            else:
                checks["graph_valid"] = {"ok": False, "issues": [exc.message]}

    expected = sorted({r.skill for r in ROLES.values()} | {"asdlc-workflow", "asdlc-observe"})
    missing = [name for name in expected if not (SKILL_TARGET / name).exists()]
    memory_skill = sorted(p.name for p in SKILL_TARGET.glob("*-memory")) if SKILL_TARGET.exists() else []
    checks["skills_linked"] = {
        "ok": not missing and bool(memory_skill),
        "missing": missing,
        "memory_skill": memory_skill,
        "target": str(SKILL_TARGET),
    }
    ok = all(c.get("ok") for c in checks.values() if isinstance(c, dict) and "ok" in c)
    _emit({"status": "ok" if ok else "problems", "checks": checks}, code=0 if ok else 1)


if __name__ == "__main__":
    main()
