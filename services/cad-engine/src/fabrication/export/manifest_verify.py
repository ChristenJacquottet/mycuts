"""Standalone manifest, schema, file-hash, unlisted-file, provenance, and qualification
verification (no geometry kernel import so unit checks stay fast)."""

import json
from pathlib import Path
from typing import Any

from fabrication.protocol import schemas
from fabrication.protocol.canonical import sha256_hex
from fabrication.validation import check


def verify_manifest(package: Path) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Validates manifest.json, resolved-design.json, provenance.json, file SHA-256 hashes,
    unlisted/missing files, and qualification consistency."""
    problems: list[str] = []
    package_root = package.resolve()
    resolved: dict[str, Any] | None = None

    def _read_json(rel: str) -> Any | None:
        path = package_root / rel
        if not path.is_file():
            problems.append(f"{rel} is missing from the package")
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{rel} is not valid JSON ({exc})")
            return None

    manifest = _read_json("manifest.json")
    if isinstance(manifest, dict):
        schema_issues = schemas.issues("artifact-manifest", manifest)
        if schema_issues:
            problems.append(
                "manifest.json violates artifact-manifest schema: "
                + "; ".join(f"{i['path'] or '(root)'} {i['message']}" for i in schema_issues[:5])
            )
        qual = manifest.get("qualification")
        if not isinstance(qual, dict) or (
            qual.get("status") != "unqualified"
            or qual.get("orderable") is not False
            or qual.get("orderableParameterDomain") != {}
        ):
            problems.append(
                "manifest.json qualification must declare unqualified / orderable=false"
            )

        artifacts = manifest.get("artifacts")
        if isinstance(artifacts, list):
            listed: set[str] = set()
            for entry in artifacts:
                rel_path = entry.get("path") if isinstance(entry, dict) else None
                if not isinstance(rel_path, str):
                    problems.append("manifest.json contains an artifact with no path")
                    continue
                listed.add(rel_path)
                target = (package_root / rel_path).resolve()
                try:
                    target.relative_to(package_root)
                except ValueError:
                    problems.append(f"artifact path {rel_path!r} escapes package directory")
                    continue
                if not target.is_file():
                    problems.append(f"listed artifact {rel_path} is missing on disk")
                    continue
                data = target.read_bytes()
                if len(data) != entry.get("bytes") or sha256_hex(data) != entry.get("sha256"):
                    problems.append(f"{rel_path} does not match its manifest size or SHA-256")

            present = {
                p.relative_to(package_root).as_posix()
                for p in package_root.rglob("*")
                if p.is_file() and p.relative_to(package_root).as_posix() != "manifest.json"
            }
            unlisted = sorted(present - listed)
            if unlisted:
                problems.append(f"unlisted files present in package: {', '.join(unlisted)}")

    resolved_raw = _read_json("resolved-design.json")
    if isinstance(resolved_raw, dict):
        resolved_issues = schemas.issues("resolved-design", resolved_raw)
        if resolved_issues:
            problems.append(
                "resolved-design.json violates resolved-design schema: "
                + "; ".join(f"{i['path'] or '(root)'} {i['message']}" for i in resolved_issues[:5])
            )
        else:
            resolved = resolved_raw
        if isinstance(manifest, dict):
            m_id = manifest.get("identity", {})
            r_id = resolved_raw.get("identity", {})
            for key in ("projectId", "revisionId", "buildId", "buildKey"):
                if m_id.get(key) != r_id.get(key):
                    problems.append(f"resolved-design.json {key} does not match manifest.json")
            if manifest.get("qualification") != resolved_raw.get("qualification"):
                problems.append("resolved-design.json qualification differs from manifest.json")

    provenance = _read_json("provenance.json")
    if isinstance(provenance, dict):
        prov_issues = schemas.issues("provenance", provenance)
        if prov_issues:
            problems.append(
                "provenance.json violates provenance schema: "
                + "; ".join(f"{i['path'] or '(root)'} {i['message']}" for i in prov_issues[:5])
            )
        elif isinstance(manifest, dict):
            m_id = manifest.get("identity", {})
            if provenance.get("buildKey") != m_id.get("buildKey") or provenance.get(
                "template", {}
            ).get("sha256") != m_id.get("template", {}).get("sha256"):
                problems.append("provenance.json does not match manifest.json identity")

    ok = not problems
    manifest_check = check(
        "export.manifest-integrity",
        "export",
        "pass" if ok else "fail",
        "info" if ok else "error",
        "artifact",
        "Manifest hashes, schemas, provenance, and qualification matched every file on disk."
        if ok
        else "; ".join(problems),
        expected="manifest.json hashes, schemas, provenance, and qualification match every file on disk with no unlisted files",
        gates=[] if ok else ["manufacturing"],
    )
    return manifest_check, resolved
