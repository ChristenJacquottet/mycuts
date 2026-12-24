"""Steps 1-3 of the pipeline: request validation, catalog resolution, and parameter rules.
Imports no geometry kernel, so `fabrication resolve` stays fast enough to run on every edit."""

from typing import Any

from fabrication import templates
from fabrication.protocol.request import Catalog, Diagnostic, RequestRejected, load

# Assumption: sheets sold under one nominal thickness vary by well under this. A bigger gap means a
# different sheet or a typing mistake, and every slot in the design would be wrong.
MAX_THICKNESS_DEVIATION_MM = 1.5


def _thickness_diagnostics(spec: dict[str, Any], catalog: Catalog) -> list[Diagnostic]:
    selection = spec["materialSelection"]
    measured = selection["stockThicknessMeasuredMm"]
    sheet = catalog.material(selection["profileId"], selection["profileVersion"])
    nominal = sheet["nominalThicknessMm"]
    if measured is None or abs(measured - nominal) <= MAX_THICKNESS_DEVIATION_MM:
        return []
    return [
        Diagnostic(
            "UNSUPPORTED_CONFIGURATION",
            f"{measured:g} mm is not plausible for {sheet['name']}. Expected "
            f"{nominal - MAX_THICKNESS_DEVIATION_MM:g} to {nominal + MAX_THICKNESS_DEVIATION_MM:g} mm. "
            "Measure the sheet again, in millimetres.",
            "materialSelection.stockThicknessMeasuredMm",
        )
    ]


def resolve_request(request: dict[str, Any]) -> tuple[Catalog, Any, Any]:
    catalog = load(request)
    try:
        impl = templates.implementation(catalog.template)
    except LookupError as error:
        raise RequestRejected(
            [Diagnostic("TEMPLATE_IMPLEMENTATION_MISSING", str(error), "template")]
        ) from error
    wrong_stock = _thickness_diagnostics(request["designSpec"], catalog)
    if wrong_stock:
        raise RequestRejected(wrong_stock)
    resolution = impl.resolve(request["designSpec"], catalog)
    if resolution.diagnostics:
        raise RequestRejected(resolution.diagnostics)
    return catalog, impl, resolution


def resolve_only(request: dict[str, Any]) -> dict[str, Any]:
    _, _, resolution = resolve_request(request)
    return {"ok": True, "parameters": resolution.parameters, "diagnostics": []}
