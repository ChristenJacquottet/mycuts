"""Steps 1-3 of the pipeline: request validation, catalog resolution, and parameter rules.
Imports no geometry kernel, so `fabrication resolve` stays fast enough to run on every edit."""

from typing import Any

from fabrication import templates
from fabrication.protocol.request import Catalog, Diagnostic, RequestRejected, load


def resolve_request(request: dict[str, Any]) -> tuple[Catalog, Any, Any]:
    catalog = load(request)
    try:
        impl = templates.implementation(catalog.template)
    except LookupError as error:
        raise RequestRejected(
            [Diagnostic("TEMPLATE_IMPLEMENTATION_MISSING", str(error), "template")]
        ) from error
    resolution = impl.resolve(request["designSpec"], catalog)
    if resolution.diagnostics:
        raise RequestRejected(resolution.diagnostics)
    return catalog, impl, resolution


def resolve_only(request: dict[str, Any]) -> dict[str, Any]:
    _, _, resolution = resolve_request(request)
    return {"ok": True, "parameters": resolution.parameters, "diagnostics": []}
