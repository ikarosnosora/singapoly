#!/bin/bash
set -eu
G=$(cd "$(dirname "$0")" && pwd)
cd "$G/../../blender"
w=${1:?supply width}
case "$w" in 1080) ;; *) exit 2;; esac
D=$G/pictures-$w
mkdir -p "$D"
export GEL=clear DRESS=1 GEL_CACHE=$G/cache
python "$G/draw.py" E "$D/E" "$w" 64 $(seq 176 195)
# Narrow the camera bake to the opening of F. Render whole 30 Hz frames only.
FPS60=1 SPAN=-1:22 TAG=-gel python "$G/draw.py" F "$D/F" "$w" 40 $(seq 0 21)
SUN_OUT="$D/sun" python "$G/clearplate.py"
python "$G/optics.py" "$D/E" "$D/F" "$D/joined" "$D/sun" "$G/cache"
