#!/bin/bash
# usage: bash assemble.sh FRAMES_DIR FONTS_DIR  ->  bir-billing-v2-voice.mp4, bir-billing-v2-effects-only.mp4
cd "$(dirname "$0")"; FR=$1; FD=$2; D=$(python3 -c "import json;print(json.load(open('cues.json'))['duration'])")
run() { sub=""; [ "$2" = 1 ] && sub=",subtitles=sound/captions.ass:fontsdir=$FD"
  ffmpeg -y -hide_banner -loglevel error -framerate 30 -i "$FR/%06d.png" -loop 1 -framerate 30 -i ../prashar-lake/logo.png -i "$1" -filter_complex \
"[0]format=gbrp,scale=1080:1920:flags=lanczos,eq=contrast=1.04:saturation=1.10,unsharp=5:5:.45,format=rgb24[v];[1]scale=140:-1:flags=lanczos[l];[v][l]overlay=W-w-36:36:shortest=1,subtitles=sound/label.ass:fontsdir=$FD$sub[o]" \
  -map "[o]" -map 2:a -c:v libx264 -preset faster -crf 20 -threads 2 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t $D "$3"; }
run sound/mix.wav 1 bir-billing-v2-voice.mp4 & run sound/effects.wav 0 bir-billing-v2-effects-only.mp4 & wait
