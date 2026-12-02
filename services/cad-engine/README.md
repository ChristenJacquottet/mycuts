# mycuts (Python CAD Compiler)

Parametric CNC CAD compiler for **mycuts**, built on `build123d` / OpenCascade, `ezdxf`, and `trimesh`.

## CLI commands

```bash
mycuts-cad identity
mycuts-cad resolve --request request.json
mycuts-cad compile --request request.json --out ./package-out
mycuts-cad verify --package ./package-out
```

`mycuts-cad-engine` is also installed as a compatibility alias, and `python -m fabrication <command>` runs the same entrypoint.

Canonical JSON Schemas are bundled directly inside the wheel (`fabrication/protocol/_schemas/`), so standalone installations work outside the monorepo with no external environment variables.

## Licensing

- Software: **Apache-2.0**
- Parametric templates and generated drawings: **CERN-OHL-P-2.0**
