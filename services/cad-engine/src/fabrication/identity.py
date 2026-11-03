"""Toolchain identity recorded in provenance and folded into the build key (SPEC §9.6)."""

import os
import platform
import sys
from importlib.metadata import version
from typing import Any

from fabrication import __version__
from fabrication.export.settings import EXPORT_SETTINGS

PINNED = ("build123d", "cadquery-ocp-novtk", "ezdxf", "jsonschema", "numpy", "trimesh")


def toolchain() -> dict[str, Any]:
    return {
        "compiler": "mycuts-cad-engine",
        "compilerVersion": __version__,
        "python": platform.python_version(),
        "packages": {name: version(name) for name in PINNED},
        "platform": f"{sys.platform}-{platform.machine()}",
        "imageDigest": os.environ.get("MYCUTS_IMAGE_DIGEST") or None,
    }


def describe() -> dict[str, Any]:
    return {
        "toolchain": toolchain(),
        "exportSettings": EXPORT_SETTINGS,
        "ruleSetVersion": RULE_SET_VERSION,
    }


RULE_SET_VERSION = "0.1.0"
