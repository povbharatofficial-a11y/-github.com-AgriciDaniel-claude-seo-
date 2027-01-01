#!/bin/bash
# usage: bash assemble.sh FRAMES_DIR FONTS_DIR  ->  manali-reel.mp4, manali-reel-place-names.mp4, manali-reel-effects-only.mp4
cd "$(dirname "$0")"; FR=$1; FD=$2
run() { ffmpeg -y -hide_banner -loglevel error -framerate 30 -i "$FR/%06d.png" -loop 1 -framerate 30 -i ../prashar-lake/logo.png -i "$1" -filter_complex \
"[0]format=gbrp,scale=1080:1920:flags=lanczos,eq=contrast=1.03:saturation=1.06,unsharp=5:5:.40,format=rgb24[v];[1]scale=140:-1:flags=lanczos[l];[v][l]overlay=W-w-36:36:shortest=1,subtitles=$2:fontsdir=$FD[o]" \
  -map "[o]" -map 2:a -c:v libx264 -preset medium -crf 19 -threads 2 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t 65 "$3"; }
run sound/mix.wav sound/label.ass manali-reel.mp4 & run sound/mix.wav sound/names.ass manali-reel-place-names.mp4 & wait
ffmpeg -y -hide_banner -loglevel error -i manali-reel.mp4 -i sound/effects.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart -t 65 manali-reel-effects-only.mp4
