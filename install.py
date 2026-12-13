"""Install an ARM64 Frame port without moving the player's game files."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time
import zipfile

from steam import register, stopped

ROOT = Path(__file__).resolve().parent
PORT = json.loads((ROOT / "port.json").read_text())
HOME = Path.home()
TARGET = HOME / "Games/FramePorts" / PORT["folder"]
STATE = HOME / ".local/share" / PORT["folder"]
STEAM = HOME / ".local/share/Steam"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    expected = set()
    for line in (ROOT / "files.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(), name)
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                    f"Checksum mismatch for {name}. Extract a fresh download.")
        expected.add(name)
    for folder in ("program", "launchers"):
        for path in (ROOT / folder).rglob("*"):
            require(not path.is_symlink() and (path.is_dir() or str(path.relative_to(ROOT)) in expected),
                    f"Unexpected file in {folder}. Extract a fresh download.")


def external(path):
    actual = Path(path).expanduser().resolve(strict=True)
    require(not actual.is_relative_to(TARGET), f"Move your files outside {TARGET} first.")
    return actual


def check_file(path):
    require(path.is_file() and path.stat().st_size, f"Missing or empty file {path}")


def check_arm64(path):
    with path.open("rb") as stream:
        header = stream.read(64)
    require(len(header) == 64 and header[:6] == b"\x7fELF\x02\x01" and
            header[18:20] == b"\xb7\0" and int.from_bytes(header[16:18], "little") in (2, 3),
            f"Expected a Linux ARM64 executable or library at {path}")


def collect(args, prior):
    inputs = {}
    for key, label in PORT["inputs"].items():
        value = getattr(args, key) or prior.get(key)
        if value:
            inputs[key] = external(value)
        else:
            require(PORT["id"] == "gta", f"Supply --{key} with {label}")
    require(inputs, "Supply --lcs or --vcs with your disc image.")
    for key, path in inputs.items():
        if key != "data":
            check_file(path)
            require(path.suffix.lower() in PORT["extensions"], f"Unsupported format for {path}")
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                require(any(i.file_size for i in archive.infolist()), f"Empty archive {path}")
    if "disc2" in inputs:
        require(not inputs["disc1"].samefile(inputs["disc2"]), "Choose two different discs.")
    if "data" in inputs:
        folder = inputs["data"]
        for item in PORT["required_files"]:
            check_file(folder / item)
        for item in PORT["required_dirs"]:
            require((folder / item).is_dir(), f"Missing folder {folder / item}")
        if PORT["id"] == "cnc":
            require(any(f.is_file() and f.stat().st_size for f in folder.glob("*.pack")),
                    "Can't find mission packs. Use the prepared game directory.")
        else:
            require(os.access(folder, os.W_OK), "The game needs write access to save profiles.")
    return inputs


def stage_install(stage, args, inputs):
    app = stage / "app"
    app.mkdir()
    kind = PORT["id"]
    entries = []
    runtime = ROOT / "program"
    if PORT["local_build"]:
        runtime = external(args.runtime or ROOT / "runtime")
    files = list(PORT["files"])
    if kind == "gta":
        files += list(inputs)
    if kind == "flat" and (runtime / "lib/libssl.so.3").is_file():
        files.append("lib/libssl.so.3")
    for name in files:
        src = (runtime / name).resolve(strict=True)
        require(src.is_relative_to(runtime), f"Runtime file points outside its folder: {name}")
        check_file(src)
        dest = app / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dest)
        if name in PORT["executables"] or ".so" in dest.name:
            check_arm64(dest)
        dest.chmod(0o755 if name in PORT["executables"] else 0o644)

    def link(path, source):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(source)

    def launcher(name, title):
        shutil.copyfile(ROOT / "launchers" / name, app / name)
        (app / name).chmod(0o755)
        entries.append((title, TARGET / "app" / name, PORT["tool"]))

    if kind == "gta":
        for game in inputs:
            link(stage / "discs" / (game + ".iso"), inputs[game])
            launcher("launch-" + game + ".sh", PORT["titles"][game])
        link(stage / "saves", STATE / "saves")
    elif kind == "ico":
        disc = "disc/disc" + inputs["disc"].suffix.lower()
        link(app / disc, inputs["disc"])
        (app / "ico-pc.ini").write_text(f"portable=1\niso={disc}\n")
        link(app / "userdata", STATE / "userdata")
        launcher("launch-vr.sh", PORT["title"])
    elif kind == "twin":
        for key, path in inputs.items():
            link(stage / "discs" / (key + path.suffix.lower()), path)
        launcher("launch-vr.sh", PORT["title"])
    elif kind == "out":
        link(stage / ("orunners.zip" if inputs["rom"].suffix.lower() == ".zip"
                      else "outrunners.assets"), inputs["rom"])
        launcher("launch-vr.sh", PORT["title"])
    else:
        link(stage / "game", inputs["data"])
        launcher("launch-vr.sh", PORT["title"])
        if kind == "cnc":
            ra = inputs["data"] / "ra3d"
            if ra.exists():
                check_file(ra / "missions/SCG01EA.INI")
                require((ra / "data").is_dir() and (ra / "audio").is_dir(),
                        "Incomplete Red Alert data. Check ra3d/data and ra3d/audio.")
                launcher("red-alert.sh", "Command & Conquer: Red Alert VR")
    record = {"port": PORT["id"], "inputs": {k: str(v) for k, v in inputs.items()},
              "entries": [title for title, _, _ in entries]}
    (stage / ".frame-install").write_text(json.dumps(record, indent=2) + "\n")
    return entries


@contextmanager
def exclusive():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with (TARGET.parent / ("." + TARGET.name + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def install(args):
    verify()
    if args.check:
        print("Verified installer files for", PORT["title"])
        return
    require(platform.system() == "Linux" and platform.machine() == "aarch64",
            "Run this installer on Steam Frame.")
    if not args.no_shortcut:
        stopped()
    require(subprocess.run(["pgrep", "-f", "[r]eaper SteamLaunch"],
                           stdout=subprocess.DEVNULL).returncode == 1, "Close running games first.")
    with exclusive(), tempfile.TemporaryDirectory(dir=TARGET.parent) as work:
        require(not TARGET.is_symlink(), f"Refusing a linked destination at {TARGET}")
        prior = {}
        if TARGET.exists():
            marker = TARGET / ".frame-install"
            require(marker.is_file() and not marker.is_symlink(), f"Unmanaged folder at {TARGET}")
            prior = json.loads(marker.read_text())
            require(prior.get("port") == PORT["id"], f"Wrong installer for {TARGET}")
        stage = Path(work) / "new"
        stage.mkdir()
        entries = stage_install(stage, args, collect(args, prior.get("inputs", {})))
        require(set(prior.get("entries", ())) <= {title for title, _, _ in entries},
                "The update is missing a previously installed game. Check your game files.")
        for location in PORT["state_dirs"]:
            (STATE / location).mkdir(exist_ok=True, parents=True)
        backup = TARGET.with_name(TARGET.name + ".previous-" + str(time.time_ns()))
        if prior:
            TARGET.rename(backup)
        try:
            stage.rename(TARGET)
            if not args.no_shortcut:
                register(entries, STEAM)
        except BaseException:
            if TARGET.exists():
                TARGET.rename(stage)
            if prior:
                backup.rename(TARGET)
            raise
        if prior:
            print("Previous version saved in", backup)
        for title, path, tool in entries:
            print(title, path, tool or "Native Linux", sep="  ")
        if args.no_shortcut:
            print("Add each script as a non-Steam VR game with the runtime shown above.")
        else:
            print("Restart Steam to see your games.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=PORT["title"] + " for Steam Frame")
    for key, label in PORT["inputs"].items():
        parser.add_argument("--" + key, help=label)
    if PORT["local_build"]:
        parser.add_argument("--runtime", help="your own ARM64 build (default: runtime beside install.sh)")
    parser.add_argument("--check", action="store_true", help="verify the included files only")
    parser.add_argument("--no-shortcut", action="store_true", help="leave Steam files alone")
    try:
        install(parser.parse_args())
    except (ValueError, OSError, IndexError, zipfile.BadZipFile) as error:
        raise SystemExit(f"Install failed: {error}") from None
