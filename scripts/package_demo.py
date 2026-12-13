"""Package the checked-in examples and the matching Windows executable."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from habitat.pipeline import audit, digest


def main():
    binary = ROOT / "Build/habitat_erosion.exe"
    for preset in ("marsh", "highland"):
        folder = ROOT / "examples" / preset
        if audit(folder):
            raise SystemExit(f"Invalid example artifacts: {preset}")
        manifest = json.loads((folder / "manifest.json").read_text())
        if manifest["native_sha256"] != digest(binary):
            raise SystemExit("Regenerate examples with the current executable first.")
    output = ROOT / "Releases/habitat-forge-0.1.0-windows-x64.zip"
    output.parent.mkdir(exist_ok=True)
    if output.exists():
        raise SystemExit("Archive already exists; choose a new release version.")
    files = [
        ROOT / name
        for name in (
            "README.md",
            "LICENSE",
            "CHANGELOG.md",
            "CMakeLists.txt",
            "tests_pipeline.py",
        )
    ]
    files.append(binary)
    for folder in ("habitat", "native", "preview", "examples", "docs", "scripts"):
        files.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(files):
            archive.write(path, str(Path("HabitatForge") / path.relative_to(ROOT)))
    checksum = digest(output)
    output.with_suffix(".zip.sha256").write_text(f"{checksum}  {output.name}\n")
    print(
        json.dumps(
            {
                "archive": str(output),
                "bytes": output.stat().st_size,
                "sha256": checksum,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
