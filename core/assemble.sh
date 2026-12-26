#!/usr/bin/env bash
# Join scene MP4s without re-encoding, duck music under the voice, set loudness to -14 LUFS.
# core/assemble.sh <list.txt> <narration.wav> <music.wav|-> <out.mp4> [music volume]
set -euo pipefail
list=$1 voice=$2 music=$3 out=$4 vol=${5:-0.18}
master="loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"
if [ "$music" = "-" ]; then
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$list" -i "$voice" -map 0:v -map 1:a -c:v copy -af "$master" -c:a aac -b:a 192k -shortest -movflags +faststart "$out"
else
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$list" -i "$voice" -i "$music" -filter_complex \
    "[1:a]aresample=48000,aformat=channel_layouts=stereo,asplit[v][key];[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=$vol[m];[m][key]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500[duck];[v][duck]amix=inputs=2:normalize=0,$master[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$out"
fi
