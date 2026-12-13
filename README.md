# Metal Gear Solid: The Twin Snakes VR for Steam Frame

I added a stereoscopic cinema to The Twin Snakes. It keeps the original camera on a screen in the room. There’s also a full VR option if you want to look around inside the scene.

## What you’ll need

Use both US GameCube discs, GGSEA4 revision 0. ISO, GCM, RVZ, WIA and GCZ images are supported. Build with disc 1 and keep both discs on the Frame.

Download [`Twin-Snakes-VR-Steam-Frame-v0.1.0-installer.zip`](https://github.com/astromaddie/Twin-Snakes-VR-Steam-Frame/releases) and `SHA256SUMS`. I haven’t included any game data. In the download folder, run `sha256sum --ignore-missing -c SHA256SUMS` and check that the installer says `OK`. Extract the ZIP.

## Build your copy

I’ve included the build tools in the installer ZIP. The executable depends on code generated from your own game, so you’ll need to make it locally. Run the command from the extracted folder with Git and Python 3.11 or later installed.

Use x86-64 Linux with Docker. The script builds the recompiler on the PC, mounts disc 1 read-only and cross-compiles the game for ARM64.

```sh
bash build-runtime.sh "$HOME/Discs/Twin Snakes 1.iso"
```

Copy the extracted installer folder, including its new `runtime` directory, to the Frame. Keep the generated files private. You can also pass `--runtime "/path/to/runtime"` to the installer if you already have the matching ARM64 build. The build script prints the temporary PC workspace path so you can remove it after copying the output.

## Install on the Frame

Keep the game files outside `~/Games/FramePorts`. The installer links to them in place. In Desktop Mode, exit Steam completely. Open a terminal in the extracted folder, adjust the paths below and run

```sh
bash install.sh --check
bash install.sh --disc1 "$HOME/Games/Discs/Twin Snakes 1.iso" --disc2 "$HOME/Games/Discs/Twin Snakes 2.iso"
```

The first command checks the download. The second installs to `~/Games/FramePorts/TwinSnakesVR` and adds VR shortcuts to each signed-in Steam profile. Restart Steam and look in your library. To leave Steam’s files alone, add `--no-shortcut` and use the printed paths to add the scripts as non-Steam VR games. Leave compatibility overrides off.

## Playing

Hold View for a second to recentre. Press View and Menu together to open the port’s settings. Under **Display → VR Cinema → Screen Mode**, select Full VR and restart the game. The same setting takes you back to the cinema.

Your saves and settings live in `~/.local/share/Twin Snakes Recomp`.

## Updates and removal

Close the game and Steam. Rerun the installer from a new download, with the new runtime. It remembers your game paths. The previous program stays in a timestamped `.previous-*` folder. To roll back, move the new folder aside and rename that backup to `TwinSnakesVR`. The installer also backs up any Steam files it changes.

To uninstall, remove the non-Steam shortcuts and the `TwinSnakesVR` folder under `~/Games/FramePorts`. Keep your original game files and saves.

## Source

I based this on [gminustwo/mgs-snakes](https://github.com/gminustwo/mgs-snakes/tree/dd5f90fa7eb2737af48cdfa5a57bc6150304b9b6). See [the release source](https://github.com/astromaddie/Twin-Snakes-VR-Steam-Frame/tree/release) for the build notes, patch and licences. The game and its assets belong to their respective owners.
