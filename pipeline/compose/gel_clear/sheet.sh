#!/bin/bash
set -eu
cd "$(dirname "$0")"
ffmpeg -v error -y -threads 1 -framerate 30 -start_number 189 -i final-1080/%03d.png -filter_threads 1 -vf "select='eq(n,0)+eq(n,1)+eq(n,3)+eq(n,5)+eq(n,6)+eq(n,7)+eq(n,8)+eq(n,9)+eq(n,10)+eq(n,12)+eq(n,15)+eq(n,21)',scale=450:800:flags=lanczos,tile=4x3:padding=4:color=black" -frames:v 1 -q:v 1 crossing.jpg
