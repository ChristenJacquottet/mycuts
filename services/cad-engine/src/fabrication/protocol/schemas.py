"""Loads the canonical JSON Schemas from packages/design-schema (ADR-002, ADR-017)."""

import json
import os
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ID_BASE = "https://christenjacquottet.github.io/mycuts/schemas/"


def schema_dir() -> Path:
    override = os.environ.get("MYCUTS_SCHEMA_DIR")
    if override:
        return Path(override)
    bundled = Path(__file__).resolve().parent / "_schemas"
    if bundled.is_dir() and any(bundled.glob("*.schema.json")):
        return bundled
    return Path(__file__).resolve().parents[5] / "packages" / "design-schema" / "schemas"


@cache
def _registry() -> Registry:
    resources = []
    for path in sorted(schema_dir().glob("*.schema.json")):
        contents = json.loads(path.read_text(encoding="utf-8"))
        resources.append((contents["$id"], Resource.from_contents(contents)))
    return Registry().with_resources(resources)


@cache
def validator(name: str) -> Draft202012Validator:
    schema = _registry().contents(f"{ID_BASE}{name}.schema.json")
    return Draft202012Validator(schema, registry=_registry())


def issues(name: str, value: Any) -> list[dict[str, str]]:
    """Validation issues as {path, message}; empty when the value is valid."""
    return _to_issues(validator(name).iter_errors(value))


def issues_with(schema: dict[str, Any], value: Any, prefix: str = "") -> list[dict[str, str]]:
    return _to_issues(Draft202012Validator(schema).iter_errors(value), prefix)


def _to_issues(errors: Any, prefix: str = "") -> list[dict[str, str]]:
    out = []
    for error in sorted(errors, key=lambda e: list(e.absolute_path)):
        path = ".".join([prefix, *[str(p) for p in error.absolute_path]]).strip(".")
        out.append({"path": path, "message": error.message})
    return out
