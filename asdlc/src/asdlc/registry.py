"""Ontology registry for this project.

Built-in: `asdlc` (packaged, src/asdlc/ontology/asdlc_linkml.yaml). Other ontologies can be registered
per project in $ASDLC_HOME/ontologies.json (the wrapper sets ASDLC_HOME to <project>/.asdlc). A
registered name must equal the ontology's own `name:`, because florque-memory names the database
after it.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import yaml

DEFAULT_ONTOLOGY = "asdlc"
BUILTIN: dict[str, Path] = {
    DEFAULT_ONTOLOGY: Path(__file__).parent / "ontology" / "asdlc_linkml.yaml",
}
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class RegistryError(ValueError):
    pass


def home() -> Path:
    return Path(os.environ.get("ASDLC_HOME") or Path.cwd() / ".asdlc")


def _user_file(base: Path) -> Path:
    return base / "ontologies.json"


def _user(base: Path) -> dict[str, str]:
    path = _user_file(base)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RegistryError(f"registry {path} is not valid JSON: {exc}") from exc
    return {str(k): str(v) for k, v in data.items()}


def registered(base: Path | None = None) -> dict[str, Path]:
    """All ontologies this project can use: name -> file."""
    base = base or home()
    out = {name: path for name, path in BUILTIN.items()}
    out.update({name: Path(path) for name, path in _user(base).items()})
    return out


def ontology_name(path: Path) -> str:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise RegistryError(f"cannot read ontology {path}: {exc}") from exc
    name = data.get("name") if isinstance(data, dict) else None
    if not isinstance(name, str) or not name:
        raise RegistryError(f"ontology {path} has no `name:`")
    return name


def resolve(ref: str | None = None, base: Path | None = None) -> tuple[str, Path]:
    """Name or file path -> (ontology name, file). Default: $ASDLC_ONTOLOGY, else `asdlc`."""
    base = base or home()
    ref = ref or os.environ.get("ASDLC_ONTOLOGY") or DEFAULT_ONTOLOGY
    known = registered(base)
    if ref in known:
        return ref, known[ref].resolve()
    path = Path(ref).expanduser()
    if path.is_file():
        return ontology_name(path), path.resolve()
    raise RegistryError(f"unknown ontology `{ref}`; registered: {', '.join(sorted(known))}")


def add(name: str, file: str, base: Path | None = None) -> dict[str, str]:
    base = base or home()
    if not _NAME.match(name):
        raise RegistryError(f"ontology name `{name}` must be lowercase letters, digits and underscores")
    if name in BUILTIN:
        raise RegistryError(f"`{name}` is built in and cannot be replaced")
    path = Path(file).expanduser()
    if not path.is_file():
        raise RegistryError(f"ontology file {file} does not exist")
    actual = ontology_name(path)
    if actual != name:
        raise RegistryError(f"the ontology's own name is `{actual}`; register it as `{actual}`")
    entries = _user(base)
    entries[name] = str(path.resolve())
    base.mkdir(parents=True, exist_ok=True)
    _user_file(base).write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return entries


def remove(name: str, base: Path | None = None) -> dict[str, str]:
    base = base or home()
    if name in BUILTIN:
        raise RegistryError(f"`{name}` is built in and cannot be removed")
    entries = _user(base)
    if name not in entries:
        raise RegistryError(f"`{name}` is not registered in this project")
    del entries[name]
    _user_file(base).write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return entries
