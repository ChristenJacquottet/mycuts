"""The riser's cut files, re-read from disk the way CAM software reads them (ADR-022, ADR-023)."""

import json
import shutil
from itertools import combinations
from pathlib import Path
from typing import Any

import ezdxf
import ezdxf.path
import numpy as np
import pytest
from conftest import make_request, template_spec

from fabrication.compiler.pipeline import compile_package
from fabrication.export.settings import EXPORT_SETTINGS
from fabrication.export.verify import verify_package
from fabrication.geometry.contours import reach, read_contours
from fabrication.protocol.request import RequestRejected
from fabrication.templates import riser_monitor_v1

pytestmark = pytest.mark.cad


def _spec(**parameters: Any) -> dict[str, Any]:
    spec = template_spec(
        "riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json", "0.2.0"
    )
    spec["parameters"].update(parameters)
    return spec


def _build(spec: dict[str, Any], out: Path) -> dict[str, Any]:
    out.mkdir()
    compile_package(make_request(spec), out)
    return json.loads((out / "resolved-design.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def riser(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    out = tmp_path_factory.mktemp("riser") / "pkg"
    return out, _build(_spec(), out)


def _checks(package: Path, resolved: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {c["checkId"]: c for c in verify_package(package, resolved)}


def _points(entity: Any) -> np.ndarray:
    """Dense outline points from ezdxf's own path reader, independent of our contour code."""
    corners = [(v.x, v.y) for v in ezdxf.path.make_path(entity).flattening(0.01)]
    dense = [
        np.linspace(a, b, max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]))))
        for a, b in zip(corners, corners[1:], strict=False)
    ]
    return np.vstack(dense)


def test_every_dxf_holds_only_joined_closed_contours(riser: tuple[Path, dict[str, Any]]) -> None:
    package, resolved = riser
    files = sorted([*package.glob("parts/*.dxf"), *package.glob("sheets/*.dxf")])
    assert len(files) == 6 + 2
    for path in files:
        doc = ezdxf.readfile(path)
        assert not doc.audit().has_errors, path.name
        assert doc.header["$INSUNITS"] == 4
        entities = list(doc.modelspace())
        assert {e.dxftype() for e in entities} == {"LWPOLYLINE"}, path.name
        assert all(e.closed for e in entities), path.name

    deck = list(ezdxf.readfile(package / "parts" / "top-deck.dxf").modelspace())
    assert sorted(e.dxf.layer for e in deck) == ["CUT-PROFILE-INSIDE"] * 6 + ["CUT-PROFILE-OUTSIDE"]
    # Rounded corners and reliefs stay true arcs, not strings of tiny lines.
    assert all(any(abs(b) > 0 for *_, b in e.get_points("xyb")) for e in deck)
    assert max(len(e) for e in deck) < 40
    versions = resolved["provenance"]["exportSettings"]
    assert versions["dxfConvention"]["version"] == "0.3.0"
    assert versions == EXPORT_SETTINGS


@pytest.mark.parametrize("bit", [3.0, 6.0, 9.525, 12.0])
def test_every_accepted_bit_can_follow_every_cut_edge(bit: float, tmp_path: Path) -> None:
    resolved = _build(_spec(cutterDiameterMm=bit), tmp_path / "pkg")
    assert resolved["nesting"]["cutterDiameterMm"] == bit
    for path in (tmp_path / "pkg" / "parts").glob("*.dxf"):
        for e in ezdxf.readfile(path).modelspace():
            waste = "outside" if e.dxf.layer == "CUT-PROFILE-OUTSIDE" else "inside"
            contour = read_contours([e], joined_only=True)[0]
            assert reach(contour, waste, bit / 2).ok, f"{path.name} {e.dxf.layer}"
    status = {c["checkId"]: c["status"] for c in resolved["checks"]}
    assert status["machining.cutter-reach"] == "pass"
    assert status["machining.cutter-cutting-length"] == "review_required"


def test_a_corner_the_bit_cannot_cut_stops_the_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fault both audits found: a fixed 5 mm foot corner with a bit of larger radius."""
    monkeypatch.setattr(riser_monitor_v1, "min_inside_radius", lambda _bit: 0.0)
    out = tmp_path / "pkg"
    out.mkdir()
    with pytest.raises(RequestRejected) as error:
        compile_package(make_request(_spec(cutterDiameterMm=12.0)), out)
    message = error.value.diagnostics[0].message
    assert "machining.cutter-reach" in message
    assert "side-leg" in message and "largest bit that can is 10 mm" in message
    assert not (out / "manifest.json").exists(), "a refused build must not look like a package"


@pytest.mark.parametrize("bit", [6.35, 12.0])
def test_nested_sheets_keep_parts_apart_inside_the_sheet_and_unmirrored(
    bit: float, tmp_path: Path
) -> None:
    package = tmp_path / "pkg"
    resolved = _build(_spec(cutterDiameterMm=bit), package)
    nesting = resolved["nesting"]
    length, width = nesting["sheetSizeMm"]["length"], nesting["sheetSizeMm"]["width"]
    assert (length, width) == (1219.2, 609.6)

    outlines, stock = [], []
    for path in sorted(package.glob("sheets/*.dxf")):
        for e in ezdxf.readfile(path).modelspace():
            if e.dxf.layer == "REFERENCE-STOCK-DO-NOT-CUT":
                stock.append(_points(e))
            elif e.dxf.layer == "CUT-PROFILE-OUTSIDE":
                outlines.append(_points(e))
    assert len(stock) == 2, "the coupon and riser files share one stock rectangle and origin"
    assert all(np.allclose([p.min(0), p.max(0)], [[0, 0], [length, width]]) for p in stock)
    assert len(outlines) == sum(p["quantity"] for p in resolved["parts"]) == 7

    for points in outlines:
        assert points.min() > bit, "the bit must stay on the sheet all the way round"
        assert points[:, 0].max() < length - bit and points[:, 1].max() < width - bit
    for a, b in combinations(outlines, 2):
        gap = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)).min()
        assert gap > bit, "cutting one part must not touch another"

    legs = [p for p in nesting["placements"] if p["partId"] == "side-leg"]
    assert [p["rotated"] for p in legs] == [True, True], "leg grain follows the sheet"
    assert _checks(package, resolved)["export.sheets-roundtrip"]["status"] == "pass"


def _tampered(source: Path, target: Path, file: str, change: Any) -> Path:
    shutil.copytree(source, target)
    doc = ezdxf.readfile(target / file)
    change(doc.modelspace())
    doc.saveas(target / file)
    return target


def _outlines(msp: Any) -> list[Any]:
    return [e for e in msp if e.dxf.layer == "CUT-PROFILE-OUTSIDE"]


def test_tampered_sheets_and_opened_outlines_are_caught(
    riser: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    package, resolved = riser
    sheet = "sheets/sheet-1.dxf"

    def nudge(msp: Any) -> None:
        _outlines(msp)[0].translate(0.5, 0, 0)

    def drop(msp: Any) -> None:
        msp.delete_entity(_outlines(msp)[1])

    def crowd(msp: Any) -> None:
        _outlines(msp)[0].translate(4, 0, 0)
        _outlines(msp)[1].translate(-4, 9, 0)

    for name, change in (("nudge", nudge), ("drop", drop), ("crowd", crowd)):
        check = _checks(_tampered(package, tmp_path / name, sheet, change), resolved)
        assert check["export.sheets-roundtrip"]["status"] == "fail", name
        assert check["export.dxf-roundtrip"]["status"] == "pass", name

    def open_outline(msp: Any) -> None:
        _outlines(msp)[0].closed = False

    opened = _tampered(package, tmp_path / "open", "parts/side-leg.dxf", open_outline)
    check = _checks(opened, resolved)["export.dxf-roundtrip"]
    assert check["status"] == "fail" and "open LWPOLYLINE" in check["explanation"]


def test_a_relief_that_no_longer_matches_the_step_solid_is_caught(
    riser: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    """Same slot center, extents, and layer; only the reliefs' shape differs."""
    package, resolved = riser

    def flatten_one_arc(msp: Any) -> None:
        slot = next(e for e in msp if e.dxf.layer == "CUT-PROFILE-INSIDE")
        points = slot.get_points("xyb")
        index = next(i for i, p in enumerate(points) if abs(p[2]) > 0.5)
        x, y, bulge = points[index]
        points[index] = (x, y, bulge * 0.97)
        slot.set_points(points, format="xyb")

    changed = _tampered(package, tmp_path / "pkg", "parts/top-deck.dxf", flatten_one_arc)
    check = _checks(changed, resolved)["export.dxf-roundtrip"]
    assert check["status"] == "fail", check["explanation"]


def test_coupon_advice_matches_whether_a_coupon_exists(tmp_path: Path) -> None:
    resolved = _build(_spec(includeFitCoupon=False), tmp_path / "pkg")
    text = next(
        c["explanation"]
        for c in resolved["checks"]
        if c["checkId"] == "fit.dogbone-tab-slot-clearance"
    )
    assert "This design has no fit coupon" in text
    assert [f["purpose"] for f in resolved["nesting"]["files"]] == ["parts"]
    assert not list((tmp_path / "pkg" / "sheets").glob("*coupon*"))
