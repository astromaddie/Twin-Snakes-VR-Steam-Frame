#!/bin/bash
# Starts Twin Snakes as the VR cinema (Steam Frame). No arguments needed: the discs are found in
# ../discs or discs, settings and saves are in ~/.local/share/Twin Snakes Recomp. Arguments are passed on.
here=$(dirname "$(readlink -f "$0")")

# Not on the little cores: a frame that ran on one took 25 to 40 ms (3 to 17 in ten seconds at the Cargo
# Dock; none without them). Of the cores this process may use, the ones above the lowest capacity.
allowed=$(awk '/^Cpus_allowed_list/ {print $2}' /proc/self/status)
low=$(cat /sys/devices/system/cpu/cpu[0-9]*/cpu_capacity 2>/dev/null | sort -n | head -1)
cores=
for part in ${allowed//,/ }; do
    for ((c = ${part%-*}; c <= ${part#*-}; c++)); do
        cap=$(cat "/sys/devices/system/cpu/cpu$c/cpu_capacity" 2>/dev/null || echo 0)
        [ -n "$low" ] && [ "$cap" -gt "$low" ] && cores=$cores${cores:+,}$c
    done
done
run=()
[ -n "$cores" ] && command -v taskset >/dev/null && run=(taskset -c "$cores")

export LD_LIBRARY_PATH="$here/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
one=("$here"/../discs/disc1.*)
two=("$here"/../discs/disc2.*)
[[ -s $one && -s $two ]] || { echo "Check both disc images" >&2; exit 2; }
exec "${run[@]}" "$here/usr/bin/mgs_snakes" --vr --play --disc1="$one" --disc2="$two" "$@"
