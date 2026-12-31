#!/bin/bash
# FRAMES_DIR comes from retime.py (the rendered frames played 1.2 times faster)
# usage: bash assemble.sh FRAMES_DIR FONTS_DIR  ->  gurez-hindi-voice.mp4, gurez-effects-only.mp4
cd "$(dirname "$0")"
run() { # sound, captions?, out
  sub=""; [ "$2" = 1 ] && sub=",subtitles=sound/captions.ass:fontsdir=$FD"
  ffmpeg -y -hide_banner -loglevel error -framerate 30 -i "$FR/%06d.png" -loop 1 -framerate 30 -i ../prashar-lake/logo.png -i "$1" -filter_complex \
"[0]format=gbrp,split[a][b];[b]scale=270:-1,colorlevels=rimin=.72:gimin=.72:bimin=.72,gblur=9,scale=1080:1920[g];[a][g]blend=all_mode=screen:all_opacity=.22,eq=contrast=1.07:saturation=1.16:gamma=.96,unsharp=5:5:.35,noise=alls=2:allf=t,format=rgb24[v];[1]scale=140:-1:flags=lanczos[l];[v][l]overlay=W-w-36:36:shortest=1,subtitles=sound/label.ass:fontsdir=$FD$sub[o]" \
  -map "[o]" -map 2:a -c:v libx264 -preset veryfast -crf 22 -threads 2 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t 43.733 "$3"; }
FR=$1; FD=$2
run sound/mix.wav 1 gurez-hindi-voice.mp4 & run sound/effects.wav 0 gurez-effects-only.mp4 & wait
