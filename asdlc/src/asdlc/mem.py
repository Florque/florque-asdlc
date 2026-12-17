"""Thin client for florque-memory's CLI (`memory-engine --ontology <file> <command>`).

Every call is pinned to one ontology file, so ASDLC graphs never reach florque-memory's bundled
ontologies by accident. Tool calls return an envelope: `{"status": "success", ...}` or
`{"status": "error", "error", "message", "issues"}`. `MemClient.call` returns successful envelopes and
raises `MemError` otherwise. `runner` can be injected for tests.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

Runner = Callable[[str, dict[str, Any]], dict[str, Any]]


class MemError(RuntimeError):
    """A florque-memory call failed. `issues` lists ontology violations when there are any."""

    def __init__(self, error: str, message: str, issues: list[str] | None = None):
        super().__init__(message)
        self.error = error
        self.message = message
        self.issues = issues or []


class MemClient:
    def __init__(
        self,
        binary: str | None = None,
        ontology: str | Path | None = None,
        runner: Runner | None = None,
    ):
        self.binary = binary or os.environ.get("ASDLC_MEMORY_BIN", "memory-engine")
        self.ontology = str(ontology) if ontology is not None else None
        self._runner = runner or self._run_cli

    def _base(self) -> list[str]:
        cmd = [self.binary]
        if self.ontology:
            cmd += ["--ontology", self.ontology]
        return cmd

    def _run_cli(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        proc = subprocess.run(
            [*self._base(), "call", tool, json.dumps(args)],
            capture_output=True,
            text=True,
        )
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError:
            detail = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
            return {"status": "error", "error": "cli_failure", "message": detail}

    def call(self, tool: str, **args: Any) -> dict[str, Any]:
        envelope = self._runner(tool, args)
        if envelope.get("status") != "success":
            raise MemError(
                envelope.get("error", "error"),
                envelope.get("message", "florque-memory call failed"),
                envelope.get("issues"),
            )
        return envelope

    def describe(self) -> dict[str, Any]:
        """The ontology's schema as florque-memory reports it (classes, enums, edges)."""
        proc = subprocess.run([*self._base(), "describe", "--format", "json"], capture_output=True, text=True)
        if proc.returncode != 0:
            raise MemError("describe_failed", proc.stderr.strip() or proc.stdout.strip())
        return json.loads(proc.stdout)
