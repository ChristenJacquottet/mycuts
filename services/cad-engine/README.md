# mycuts-cad-engine

Parametric CNC CAD compiler for **mycuts**, built on `build123d` / OpenCascade, `ezdxf`, and `trimesh`.

## CLI commands

```bash
mycuts-cad-engine identity
mycuts-cad-engine resolve --request request.json
mycuts-cad-engine compile --request request.json --out ./package-out
mycuts-cad-engine verify --package ./package-out
```

Or via `python -m fabrication <command>`.

Canonical JSON Schemas are bundled directly inside the wheel (`fabrication/protocol/_schemas/`), so standalone installations work outside the monorepo with no external environment variables.

## Licensing

- Software: **Apache-2.0**
- Parametric templates and generated drawings: **CERN-OHL-P-2.0**
