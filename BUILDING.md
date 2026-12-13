# Building Metal Gear Solid: The Twin Snakes VR

The release is based on [gminustwo/mgs-snakes at `dd5f90fa7eb2`](https://github.com/gminustwo/mgs-snakes/tree/dd5f90fa7eb2737af48cdfa5a57bc6150304b9b6). The exact base and patch digest are in [source.json](source.json).

For a source review, open a terminal here and run

```sh
python3 prepare-source.py source
git -C source diff --cached --stat
```

This creates a new directory, checks out the pinned revision and stages the Frame patch. It also fetches the required submodules. Use `--skip-submodules` for a shorter review. The runtime builder below prepares its own fresh source directory. Run it alongside this file.

Use x86-64 Linux with Docker. The script builds the recompiler on the PC, mounts disc 1 read-only and cross-compiles the game for ARM64.

```sh
bash build-runtime.sh "$HOME/Discs/Twin Snakes 1.iso"
```

## Credits

The view button and haptics are from sfvr 0.1.0, steam-frame-vr-playbook revision eb1286f. The local build collects third-party notices and the licence for DejaVu Sans.

Keep the game files outside the checkout. The installer needs Python 3.11 or newer and Bash on SteamOS.
