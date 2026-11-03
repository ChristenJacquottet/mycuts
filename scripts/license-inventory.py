"""Prints name, version, and declared license of every installed Python distribution."""

from importlib.metadata import distributions

rows = []
for dist in distributions():
    meta = dist.metadata
    license_ = meta.get("License-Expression") or ""
    if not license_:
        classifiers = [c.split(" :: ")[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
        license_ = "; ".join(classifiers) or (meta.get("License") or "UNKNOWN").splitlines()[0][:60]
    rows.append((meta["Name"], dist.version, license_))
for name, version, license_ in sorted(rows, key=lambda r: r[0].lower()):
    print(f"{name}=={version}\t{license_}")
