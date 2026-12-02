"""Trusted template implementations, keyed by the manifest's implementation module (ADR-004)."""

from types import ModuleType

from fabrication.templates import (
    desk_plywood_fixed_v1,
    desk_plywood_flatpack_v1,
    desk_plywood_standing_top_v1,
    riser_monitor_v1,
)

_REGISTRY: dict[str, ModuleType] = {
    "fabrication.templates.desk_plywood_fixed_v1": desk_plywood_fixed_v1,
    "fabrication.templates.desk_plywood_flatpack_v1": desk_plywood_flatpack_v1,
    "fabrication.templates.desk_plywood_standing_top_v1": desk_plywood_standing_top_v1,
    "fabrication.templates.riser_monitor_v1": riser_monitor_v1,
}


def implementation(manifest: dict) -> ModuleType:
    """The module named by the manifest, after checking it implements that exact template version."""
    impl = manifest["implementation"]
    module = _REGISTRY.get(impl["module"])
    if module is None:
        raise LookupError(f"No trusted implementation named {impl['module']}")
    if (manifest["id"], impl["version"]) != (module.TEMPLATE_ID, module.VERSION):
        raise LookupError(
            f"{impl['module']} implements {module.TEMPLATE_ID}@{module.VERSION}, "
            f"not {manifest['id']}@{impl['version']}"
        )
    return module
