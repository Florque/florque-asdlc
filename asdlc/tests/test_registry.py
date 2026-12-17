"""Ontology registry: built-in `asdlc`, per-project additions, name rules."""

import pytest

from asdlc import registry
from asdlc.registry import RegistryError

ASDLC_FILE = registry.BUILTIN["asdlc"]


def test_builtin_is_the_default_and_resolves(tmp_path, monkeypatch):
    monkeypatch.delenv("ASDLC_ONTOLOGY", raising=False)
    name, path = registry.resolve(None, tmp_path)
    assert name == "asdlc" and path == ASDLC_FILE.resolve()


def test_add_list_resolve_remove_roundtrip(tmp_path):
    other = tmp_path / "family.yaml"
    other.write_text("name: family\nclasses: {}\n")
    registry.add("family", str(other), tmp_path)
    assert "family" in registry.registered(tmp_path)
    assert registry.resolve("family", tmp_path) == ("family", other.resolve())
    registry.remove("family", tmp_path)
    assert "family" not in registry.registered(tmp_path)


def test_name_must_match_the_ontology_name(tmp_path):
    other = tmp_path / "x.yaml"
    other.write_text("name: family\n")
    with pytest.raises(RegistryError, match="own name is `family`"):
        registry.add("other", str(other), tmp_path)


def test_builtin_cannot_be_replaced_or_removed(tmp_path):
    with pytest.raises(RegistryError, match="built in"):
        registry.remove("asdlc", tmp_path)
    other = tmp_path / "x.yaml"
    other.write_text("name: asdlc\n")
    with pytest.raises(RegistryError, match="built in"):
        registry.add("asdlc", str(other), tmp_path)


def test_invalid_name_and_unknown_reference(tmp_path):
    other = tmp_path / "x.yaml"
    other.write_text("name: Bad-Name\n")
    with pytest.raises(RegistryError, match="lowercase"):
        registry.add("Bad-Name", str(other), tmp_path)
    with pytest.raises(RegistryError, match="unknown ontology"):
        registry.resolve("nothing", tmp_path)
