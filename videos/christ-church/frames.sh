#!/bin/sh
# sh frames.sh clip.mp4 name in out outdir : one shot -> 60 fps, 1080x1920 frames
mkdir -p "$5/$2" && ffmpeg -y -loglevel error -threads 1 -ss "$3" -to "$4" -i "$1" -an -filter_threads 1 -vf "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,unsharp=5:5:${6:-0.45}" -q:v 3 -start_number 0 "$5/$2/%04d.jpg"
