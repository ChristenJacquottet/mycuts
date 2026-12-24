"""Fast unit tests for viewer.py: byte determinism, XSS escaping, and explode vectors."""

from fabrication.export.viewer import build_part_map, render_viewer_html


def _sample_resolved(template_id: str = "riser.monitor.v1", stmt: str = "Unqualified.") -> dict:
    return {
        "template": {"id": template_id, "version": "0.1.0", "sha256": "a" * 64},
        "identity": {
            "projectId": "prj_view-test-01",
            "revisionId": "rev_view-test-01",
            "buildId": "bld_view-test-01",
            "buildKey": "b" * 64,
            "specSha256": "c" * 64,
        },
        "qualification": {
            "status": "unqualified",
            "orderable": False,
            "orderableParameterDomain": {},
            "statement": stmt,
        },
        "parts": [
            {
                "partId": "top-deck",
                "name": "Top <script>alert(1)</script> deck",
                "role": "Shelf",
                "process": "sheet-cnc",
                "material": {"id": "plywood.reference.nominal-18", "version": "0.1.0"},
                "nominalSizeMm": {"length": 900, "width": 240, "thickness": 18},
                "thicknessBasis": "nominal",
                "grainDirection": "length",
                "quantity": 1,
                "massEstimate": {"kg": 2.2, "basis": "nominal"},
                "instances": [
                    {
                        "instanceId": "top-deck",
                        "transform": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 92, 0, 0, 0, 1],
                    }
                ],
                "files": {
                    "step": "parts/top-deck.step",
                    "dxf": "parts/top-deck.dxf",
                    "svg": "drawings/top-deck.svg",
                    "shaperSvg": "drawings/shaper/top-deck.svg",
                },
            }
        ],
        "operations": [],
    }


def test_viewer_is_deterministic_zero_cdn_and_escapes_html_xss() -> None:
    resolved = _sample_resolved(
        template_id='riser"><script>alert(1)</script>',
        stmt='Unqualified <img src=x onerror="alert(2)">',
    )
    pm1 = build_part_map(resolved)
    pm2 = build_part_map(resolved)
    assert pm1 == pm2

    html1 = render_viewer_html(resolved)
    html2 = render_viewer_html(resolved)
    assert html1 == html2, "viewer.html must be 100% byte-deterministic"

    # Zero external CDN links
    assert "http://" not in html1 and "https://" not in html1
    # XSS payloads must be strictly escaped in HTML output
    assert "<script>alert(1)</script>" not in html1
    assert '<img src=x onerror="alert(2)">' not in html1
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html1
    assert "NOT ORDERABLE" in html1


def test_showcase_config_cannot_close_its_script_tag() -> None:
    page = render_viewer_html(_sample_resolved(), showcase={"samples": [], "x": "</script><b>"})
    assert "</script><b>" not in page
    assert "\\u003c/script>" in page
    assert "@@" not in page
