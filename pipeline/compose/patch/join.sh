#!/bin/zsh
# join.sh <out.mp4>: the untouched parts of the finished film copied, the mended windows between them
set -eu
M=${FILM:?set FILM to the source movie}
T=${PATCH_DIR:-${0:A:h}/out}
O=${1:?output movie or parts}
mkdir -p "$T"
cut1() { ffmpeg -nostdin -v error -y -ss $(python3 -c "print($1/60+.001)") -i $M -map 0:v -c copy -frames:v $(($2-$1)) -bsf:v h264_mp4toannexb -f h264 $T/$3.h264 }
cut1 0 364 k1
cut1 614 3374 k2
cut1 3602 3960 k3
cut1 4234 7026 k4
cut1 7090 7218 k5
[ "$O" = parts ] || { cat $T/{k1,duck,k2,gel,k3,road,k4,water,k5,table}.h264 > $T/all.h264
ffmpeg -nostdin -v error -y -f h264 -framerate 60 -i $T/all.h264 -i $M -map 0:v -map 1:a -c copy -bsf:v 'setts=ts=N*20000:duration=20000' -video_track_timescale 15360 -movflags +faststart $T/out.mp4 && mv $T/out.mp4 "$O"; rm $T/all.h264
ffprobe -v error -count_packets -show_entries stream=codec_name,nb_read_packets,duration,time_base,start_time -of csv=p=0 "$O"; ls -la "$O" | awk '{print $5}' }
for f in k1 duck k2 gel k3 road k4 water k5 table; do [ -f $T/$f.h264 ] && echo $f $(ffprobe -v error -count_packets -show_entries stream=nb_read_packets -of csv=p=0 $T/$f.h264) $(python3 - $T/$f.h264 <<'P'
import sys,hashlib,re
d=open(sys.argv[1],'rb').read(4000); n=[x for x in re.split(b'\x00\x00\x00?\x01',d) if x]
print([(x[0]&31,hashlib.md5(x).hexdigest()[:6]) for x in n if x[0]&31 in (7,8)][:2])
P
); done
