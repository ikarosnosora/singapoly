#!/bin/bash
# Keep the six-frame return to the original F plate local. The 1080 film
# source has four leading handles. F15 = source picture 19 (zero based).
set -eu
F=${1:?absolute path to take F}
cd "$(dirname "$0")"
mkdir -p final-1080
first=${2:-pictures-1080/joined}
plates=${3:-pictures-1080/joined}
for f in {176..188}; do cp "$first/$f.png" "final-1080/$f.png"; done
for f in {189..211}; do cp "$plates/$f.png" "final-1080/$f.png"; done
ffmpeg -v error -y -threads 1 -framerate 30 -start_number 212 -i "$plates/%03d.png" -threads 1 -i "$F" \
  -filter_complex_threads 1 -filter_complex "[0:v]format=gbrp[a];[1:v]trim=start_frame=20:end_frame=25,setpts=PTS-STARTPTS,format=gbrp[b];[a][b]blend=all_expr='A*(1-N/6)+B*N/6':shortest=1,format=rgb24" \
  -frames:v 5 -threads 1 -start_number 212 final-1080/%03d.png
python3 - <<'PY'
from pathlib import Path
from struct import unpack
files=sorted(Path('final-1080').glob('*.png'))
assert [int(f.stem) for f in files]==list(range(176,217))
for p in files:
    with p.open('rb') as f:
        assert unpack('>II',f.read(24)[16:])==(1080,1920)
        f.seek(-8,2)
        assert f.read(4)==b'IEND'
print(len(files),'verified PNGs')
PY
