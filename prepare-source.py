#!/usr/bin/env python3
"""Recreate the Frame source from a specific upstream revision in a new directory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
meta = json.loads((root / "source.json").read_text())
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("directory", type=Path)
cli.add_argument("--skip-submodules", action="store_true", help="review only")
args = cli.parse_args()
target = args.directory.resolve()
patch = root / "frame.patch"
if hashlib.sha256(patch.read_bytes()).hexdigest() != meta["patch_sha256"]:
    raise SystemExit("Patch checksum mismatch. Extract a fresh copy.")
target.mkdir(parents=True)


def git(*cmd):
    subprocess.run(["git", "-C", target, *cmd], check=True)


git("init", "-q")
git("remote", "add", "origin", meta["upstream"])
git("fetch", "--depth=1", "--no-tags", "origin", meta["base"])
git("checkout", "--detach", meta["base"])
# Apply to Git blobs first. Some upstream files use EUC-JP in the working tree.
git("apply", "--cached", "--whitespace=nowarn", patch)
git("checkout-index", "--force", "--all")
if not args.skip_submodules and (target / ".gitmodules").exists():
    git("submodule", "update", "--init", "--recursive")
print("The Frame changes are staged in", target)
