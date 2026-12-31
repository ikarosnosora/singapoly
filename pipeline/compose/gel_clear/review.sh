#!/bin/bash
set -eu
cd "$(dirname "$0")"
ffmpeg -v error -y -threads 1 -i gel-480p.mp4 -filter_threads 1 -vf "select='between(n,98,187)*not(mod(n,2))',scale=120:-2,tile=9x5" -frames:v 1 strip.jpg
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration,r_frame_rate gel-480p.mp4
