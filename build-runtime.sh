#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
out="$root/runtime"
if [[ -e "$out" || -L "$out" ]]; then
    echo "Move the previous runtime directory aside first." >&2
    exit 2
fi
need_file() { [[ -s "$1" && -f "$1" ]] || { echo "Missing file $1" >&2; exit 2; }; }
start_build() {
    command -v git >/dev/null
    docker info >/dev/null
    work=$(mktemp -d /tmp/frame-build.XXXXXXXX)
    echo "Working in $work. You can remove this directory after the build."
    python3 "$root/prepare-source.py" "$work/source"
    cd "$work/source"
    export JOBS="${JOBS:-2}"
}
need_file "${1:?Pass your first disc image as the argument}"
disc=$(realpath "$1")
start_build
docker build -t twin-snakes-frame tools/frame
docker run --rm -v "$PWD:/src" -v "$disc:/disc/game.${disc##*.}:ro" \
    -e DISC="/disc/game.${disc##*.}" -e VR=ON -e OWNER="$(id -u):$(id -g)" -e JOBS="$JOBS" \
    -e CMAKE_BUILD_PARALLEL_LEVEL="$JOBS" twin-snakes-frame bash -euc '
        bash /src/tools/frame/build_arm64.sh
        cd /src
        dest=build/arm64/output/usr
        share=$dest/share/mgs-snakes
        mkdir -p "$dest/bin" "$share"
        cp -r build/arm64/pkg/lib "$dest/"
        cp build/arm64/pkg/mgs_snakes "$dest/bin/"
        cp /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf "$share/font.ttf"
        cp /usr/share/doc/fonts-dejavu-core/copyright "$share/font-LICENSE"
        cp LICENSE "$share/"
        python3 tools/third_party_notices.py build/arm64 "$share/THIRD_PARTY_NOTICES.txt"
        chown -R "$OWNER" build/arm64/output'
mv build/arm64/output "$work/output"
cp -R "$work/output" "$out"
echo "Copy $out and the installer to the headset. Keep the runtime private."
