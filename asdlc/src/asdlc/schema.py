"""Schema model for one ontology, built from `memory-engine describe --format json`.

ASDLC never parses LinkML itself: florque-memory is the only authority on what an ontology means.
This module only reshapes what the engine reports, so query validation and `ontology show` agree
with the database that will actually be read.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Columns every node table has, whatever the ontology says (see florque-memory core/schema.py).
SYSTEM_COLUMNS = ("created_at", "updated_at", "created_by", "updated_by")


@dataclass(frozen=True)
class Schema:
    name: str
    classes: dict[str, dict[str, Any]]  # label -> {"properties": {...}, "edges": {...}}
    enums: dict[str, tuple[str, ...]]  # enum name -> permissible values
    rel_types: dict[str, str]  # relationship type (as stored) -> edge slot name

    @classmethod
    def from_describe(cls, data: dict[str, Any]) -> Schema:
        classes = data.get("classes", {})
        rel_types: dict[str, str] = {}
        for cls_spec in classes.values():
            for slot, edge in cls_spec.get("edges", {}).items():
                rel_types[edge["rel_type"]] = slot
        enums = {name: tuple(values) for name, values in data.get("enums", {}).items()}
        return cls(
            name=str(data.get("ontology") or data.get("name") or ""),
            classes=classes,
            enums=enums,
            rel_types=rel_types,
        )

    def properties(self, label: str) -> dict[str, dict[str, Any]]:
        """Property slots of a class, plus the system columns."""
        props = dict(self.classes[label].get("properties", {}))
        for column in SYSTEM_COLUMNS:
            props.setdefault(column, {"range": ["datetime" if column.endswith("_at") else "string"]})
        return props

    def enum_of(self, label: str, prop: str) -> tuple[str, ...] | None:
        spec = self.classes[label].get("properties", {}).get(prop)
        if not spec:
            return None
        for rng in spec.get("range", []):
            if rng in self.enums:
                return self.enums[rng]
        return None

    def summary(self) -> dict[str, Any]:
        """What an agent needs to write a query: labels, properties with types and allowed values,
        relationship types and the classes they connect."""
        out_classes: dict[str, Any] = {}
        for label, spec in self.classes.items():
            props = {}
            for prop, p in self.properties(label).items():
                entry: dict[str, Any] = {"type": "/".join(p.get("range", [])) or "string"}
                if p.get("required"):
                    entry["required"] = True
                values = self.enum_of(label, prop)
                if values is not None:
                    entry["values"] = list(values)
                props[prop] = entry
            edges = {
                slot: {"rel_type": e["rel_type"], "to": "/".join(e.get("range", []))}
                for slot, e in spec.get("edges", {}).items()
            }
            out_classes[label] = {
                "description": spec.get("description", ""),
                "properties": props,
                "relationships": edges,
            }
        return {
            "ontology": self.name,
            "classes": out_classes,
            "relationship_types": sorted(self.rel_types),
            "enums": {name: list(values) for name, values in self.enums.items()},
        }
