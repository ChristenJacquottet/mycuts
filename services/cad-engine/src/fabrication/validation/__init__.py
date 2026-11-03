"""Structured check results (SPEC §12.2). A software pass is never evidence of structural safety."""

from typing import Any

RULE_VERSION = "0.1.0"


def check(
    check_id: str,
    layer: str,
    status: str,
    severity: str,
    scope: str,
    explanation: str,
    *,
    affected: list[str] | None = None,
    observed: Any = None,
    expected: str = "",
    gates: list[str] | None = None,
    evidence: str | None = None,
) -> dict[str, Any]:
    return {
        "checkId": check_id,
        "ruleVersion": RULE_VERSION,
        "layer": layer,
        "status": status,
        "severity": severity,
        "scope": scope,
        "affectedIds": sorted(affected or []),
        "observed": observed,
        "expected": expected,
        "evidenceRef": evidence,
        "explanation": explanation,
        "blocksGates": gates or [],
    }
