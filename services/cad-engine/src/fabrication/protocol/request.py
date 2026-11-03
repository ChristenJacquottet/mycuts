"""Validates a compile request before any template code runs (SPEC §11.1 steps 1-2)."""

from dataclasses import dataclass
from typing import Any

from fabrication.protocol import schemas
from fabrication.protocol.canonical import canonical_sha256


@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    field: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "field": self.field}


class RequestRejected(Exception):
    def __init__(self, diagnostics: list[Diagnostic]):
        super().__init__("; ".join(d.message for d in diagnostics))
        self.diagnostics = diagnostics


@dataclass(frozen=True)
class Catalog:
    """Catalog entries delivered by value in the request, keyed by (id, version)."""

    template: dict[str, Any]
    materials: dict[tuple[str, str], dict[str, Any]]
    hardware: dict[tuple[str, str], dict[str, Any]]

    def material(self, ref_id: str, version: str) -> dict[str, Any]:
        return self.materials[(ref_id, version)]

    def hardware_profile(self, ref_id: str) -> dict[str, Any]:
        matches = [h for (i, _), h in self.hardware.items() if i == ref_id]
        if len(matches) != 1:
            raise KeyError(f"Hardware profile {ref_id} is not pinned exactly once")
        return matches[0]


def load(request: dict[str, Any]) -> Catalog:
    found = schemas.issues("compile-request", request)
    if found:
        raise RequestRejected(
            [
                Diagnostic("INVALID_REQUEST", f"{i['path'] or '(root)'}: {i['message']}", i["path"])
                for i in found
            ]
        )
    template = request["template"]
    catalog = Catalog(
        template=template,
        materials={(m["id"], m["version"]): m for m in request["materials"]},
        hardware={(h["id"], h["version"]): h for h in request["hardware"]},
    )
    _verify_lock(request, catalog)
    _verify_selection(request["designSpec"], catalog)
    return catalog


def _verify_lock(request: dict[str, Any], catalog: Catalog) -> None:
    entries: list[tuple[str, dict[str, Any]]] = [("template", catalog.template)]
    entries += [("material", m) for m in catalog.materials.values()]
    entries += [("hardware", h) for h in catalog.hardware.values()]
    lock = {(e["kind"], e["id"], e["version"]): e["sha256"] for e in request["catalogLock"]}
    problems = []
    for kind, entry in entries:
        key = (kind, entry["id"], entry["version"])
        if key not in lock:
            problems.append(
                Diagnostic(
                    "CATALOG_VERSION_MISSING",
                    f"{kind} {entry['id']}@{entry['version']} is not in the catalog lock",
                )
            )
        elif lock[key] != canonical_sha256(entry):
            problems.append(
                Diagnostic(
                    "CATALOG_HASH_MISMATCH",
                    f"{kind} {entry['id']}@{entry['version']} does not match its locked hash",
                )
            )
    if problems:
        raise RequestRejected(problems)


def _verify_selection(spec: dict[str, Any], catalog: Catalog) -> None:
    template = catalog.template
    problems = []
    if (spec["template"]["id"], spec["template"]["version"]) != (
        template["id"],
        template["version"],
    ):
        problems.append(
            Diagnostic(
                "CATALOG_VERSION_MISSING",
                "The request's template does not match the spec's template reference",
                "template",
            )
        )
    pinned = {(r["id"], r["version"]) for r in template["compatibleMaterials"]}
    selection = (
        spec["materialSelection"]["profileId"],
        spec["materialSelection"]["profileVersion"],
    )
    if selection not in pinned:
        problems.append(
            Diagnostic(
                "UNSUPPORTED_CONFIGURATION",
                f"Material {selection[0]}@{selection[1]} is not compatible with this template",
                "materialSelection.profileId",
            )
        )
    elif selection not in catalog.materials:
        problems.append(
            Diagnostic(
                "CATALOG_VERSION_MISSING",
                f"Material {selection[0]}@{selection[1]} was not supplied",
                "materialSelection.profileId",
            )
        )
    finish = {
        "id": spec["finishSelection"]["profileId"],
        "version": spec["finishSelection"]["version"],
    }
    if finish not in template["finishes"]:
        problems.append(
            Diagnostic(
                "UNSUPPORTED_CONFIGURATION",
                f"Finish {finish['id']}@{finish['version']} is not offered by this template",
                "finishSelection.profileId",
            )
        )
    for issue in schemas.issues_with(template["parameterSchema"], spec["parameters"], "parameters"):
        problems.append(
            Diagnostic(
                "UNSUPPORTED_CONFIGURATION", f"{issue['path']}: {issue['message']}", issue["path"]
            )
        )
    if problems:
        raise RequestRejected(problems)
