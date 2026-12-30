#!/bin/sh
# sh hdframes.sh hd_dir frames_dir : sharpened 24 fps stills -> one 60 fps folder per shot
one() { mkdir -p "$2/$4"; a=$(awk "BEGIN{print int($5*24+.5)}"); n=$(awk "BEGIN{print int(($6-$5)*24+.5)}")
  ffmpeg -y -loglevel error -threads 1 -framerate 24 -start_number "$a" -i "$1/$3/%04d.jpg" -frames:v 9999 -filter_threads 1 -vf "trim=end_frame=$n,minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,unsharp=5:5:0.25" -q:v 2 -start_number 0 "$2/$4/%04d.jpg"; }
if [ -n "$3" ]; then one "$@"; exit; fi
xargs -P 4 -L 1 sh "$0" "$1" "$2" <<L
F flight 0 6.583
E fly1 0 2.25
E fly2 2.25 4.44
B vicar 0 3.0
B ladies 3.083 6.333
B squeeze 6.417 9.5
B habits 9.583 12.5
B stunned 12.583 15.08
A day 0 3.04
A clock 3.125 7.04
A evening 7.125 11.04
A snow 11.125 15.08
C chapel 0 4.0
C stone 4.083 6.5
C bishop 6.583 9.5
C study 9.583 11.875
C taj 11.958 15.08
D prayer 0 2.5
D building 2.583 4.833
D consecrate 4.917 7.75
D book 7.833 10.958
D coins 11.042 12.958
D cannon 13.042 15.08
L
mkdir -p "$2/flyin"; i=0; for f in "$2"/fly1/*.jpg "$2"/fly2/*.jpg; do mv "$f" "$2/flyin/$(printf %04d $i).jpg"; i=$((i+1)); done; rmdir "$2/fly1" "$2/fly2"
