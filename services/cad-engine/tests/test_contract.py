"""Cross-language contract: Python accepts and rejects exactly the fixtures TypeScript does, and
serializes to the same canonical bytes (ADR-002, ADR-017, ADR-020)."""

import json
from pathlib import Path

import pytest

from fabrication.protocol import schemas
from fabrication.protocol.canonical import canonical_json, sha256_hex

FIXTURES = Path(__file__).resolve().parents[3] / "packages" / "design-schema" / "fixtures"


def _cases(kind: str) -> list[Path]:
    return sorted((FIXTURES / kind).glob("*.json"))


@pytest.mark.parametrize("path", _cases("accepted"), ids=lambda p: p.name)
def test_accepted_fixture_validates(path: Path) -> None:
    schema = path.name.split(".")[0]
    assert schemas.issues(schema, json.loads(path.read_text(encoding="utf-8"))) == []


@pytest.mark.parametrize("path", _cases("rejected"), ids=lambda p: p.name)
def test_rejected_fixture_is_rejected(path: Path) -> None:
    schema = path.name.split(".")[0]
    assert schemas.issues(schema, json.loads(path.read_text(encoding="utf-8"))) != []


def test_canonical_serialization_matches_typescript() -> None:
    values = json.loads((FIXTURES / "canonical" / "values.json").read_text(encoding="utf-8"))[
        "values"
    ]
    expected = json.loads((FIXTURES / "canonical" / "expected.json").read_text(encoding="utf-8"))
    assert len(values) == len(expected)
    for value, want in zip(values, expected, strict=True):
        assert canonical_json(value) == want["canonical"]
        assert sha256_hex(canonical_json(value)) == want["sha256"]
