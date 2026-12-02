"""Worker entry point. Reads a request file, writes JSON results to stdout, and logs to stderr,
so the TypeScript adapter gets one machine-readable answer per invocation.

    python -m fabrication identity
    python -m fabrication resolve --request req.json
    python -m fabrication compile --request req.json --out <empty dir>
    python -m fabrication verify --package <dir>
"""

import argparse
import json
import sys
import traceback
from pathlib import Path
from typing import Any

from fabrication.protocol.request import RequestRejected

EXIT_INVALID_PACKAGE = 1
EXIT_REJECTED = 2
EXIT_FAILED = 3


def _emit(value: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(value) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fabrication")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("identity")
    resolve = sub.add_parser("resolve")
    resolve.add_argument("--request", type=Path, required=True)
    compile_ = sub.add_parser("compile")
    compile_.add_argument("--request", type=Path, required=True)
    compile_.add_argument("--out", type=Path, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--package", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "identity":
            from fabrication.identity import describe

            _emit({"ok": True, **describe()})
        elif args.command == "resolve":
            from fabrication.compiler.resolve import resolve_only

            _emit(resolve_only(json.loads(args.request.read_text(encoding="utf-8"))))
        elif args.command == "compile":
            from fabrication.compiler.pipeline import compile_package

            _emit(compile_package(json.loads(args.request.read_text(encoding="utf-8")), args.out))
        else:
            from fabrication.export.verify import verify_manifest, verify_package

            manifest_check, resolved = verify_manifest(args.package)
            checks = [manifest_check]
            if resolved is not None:
                checks.extend(verify_package(args.package, resolved))
            ok = all(c["status"] == "pass" for c in checks)
            _emit(
                {
                    "ok": ok,
                    "checks": checks,
                    "diagnostics": [],
                }
            )
            return 0 if ok else EXIT_INVALID_PACKAGE
        return 0
    except RequestRejected as rejected:
        _emit({"ok": False, "diagnostics": [d.as_dict() for d in rejected.diagnostics]})
        return EXIT_REJECTED
    except Exception as error:  # noqa: BLE001 - reported as a structured compiler failure
        traceback.print_exc(file=sys.stderr)
        _emit(
            {
                "ok": False,
                "diagnostics": [{"code": "COMPILER_ERROR", "message": str(error), "field": None}],
            }
        )
        return EXIT_FAILED
