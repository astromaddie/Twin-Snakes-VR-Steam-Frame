#!/usr/bin/env python3
"""Make an installer ZIP from the release source and an optional reviewed ARM64 build."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import zipfile

root = Path(__file__).resolve().parent
port = json.loads((root / "port.json").read_text())
version = json.loads((root / "source.json").read_text())["version"]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path, help="destination ZIP file (must be new)")
if not port["local_build"]:
    parser.add_argument("--program", type=Path, required=True, help="reviewed ARM64 program directory")
args = parser.parse_args()

files = {n: root / n for n in ("install.py", "install.sh", "steam.py", "README.md",
                              "BUILDING.md", "LICENSE", "source.json", "frame.patch",
                              "prepare-source.py", "port.json")}
if port["local_build"]:
    files["build-runtime.sh"] = root / "build-runtime.sh"
else:
    for name in port["files"]:
        files["program/" + name] = args.program / name
for folder in ("notices", "launchers", "toolchain"):
    for path in (root / folder).rglob("*"):
        if path.is_file() and not path.name.startswith("."):
            files[str(path.relative_to(root))] = path
for name, path in files.items():
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f"Missing or linked input {name}")
    if name.startswith("program/") and path.name.endswith((".exe", ".iso", ".xbe")):
        raise SystemExit(f"Unexpected program file {name}")


def item(name, executable=False):
    info = zipfile.ZipInfo(f'{port["folder"]}-{version}/{name}')
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


checks = []
with zipfile.ZipFile(args.output, "x") as archive:
    for name, path in sorted(files.items()):
        digest = hashlib.sha256()
        with path.open("rb") as src, archive.open(item(name, name.endswith(".sh")), "w") as dst:
            for block in iter(lambda: src.read(262144), b""):
                dst.write(block)
                digest.update(block)
        checks.append(f"{digest.hexdigest()}  {name}\n")
    archive.writestr(item("files.sha256"), "".join(checks))
print(args.output)
