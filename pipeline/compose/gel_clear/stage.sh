#!/bin/bash
# Stage the changed files into an existing pipeline tree on a mounted volume.
set -eu
src=$(cd "$(dirname "$0")" && pwd)
dst=${1:?destination pipeline directory}
test -f "$dst/blender/film.py"
mkdir -p "$dst/compose/gel_clear"
cp "$src"/../../blender/fx/clear_gel.py "$dst/blender/fx/"
cp "$src"/../../blender/shots/{take_gel,take_race}.py "$dst/blender/shots/"
cp -R "$src"/{draw.py,optics.py,clearplate.py,surface_field.py,pictures.sh,cache} "$dst/compose/gel_clear/"
