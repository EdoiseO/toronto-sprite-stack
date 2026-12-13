#!/bin/sh
set -eu
root="$1"
screen="$2"
target="$root/$screen"
if test "$screen" = desktop; then
  width=2320
  height=1316
else
  width=1312
  height=744
fi
# Downsample the palette analysis and sample the full rainbow light cycle.
ffmpeg -nostdin -loglevel error -threads 1 -filter_threads 1 -i "$target/motion.mp4" -t 16 -vf 'trim=duration=16,fps=3,scale=1160:658,palettegen=stats_mode=full' -frames:v 1 -threads 1 -y "$target/palette.png"
# The video loop is one minute. Blend one second of the short GIF to its head.
ffmpeg -nostdin -loglevel error -threads 1 -i "$target/motion.mp4" -threads 1 -i "$target/palette.png" -filter_complex_threads 1 -filter_complex "[0:v]trim=duration=16,fps=10,scale=$width:$height:flags=lanczos,hqdn3d=0.15:0.15:7:7,format=rgb24,split[main][head];[main]trim=start=1,setpts=PTS-STARTPTS[long];[head]trim=duration=1,setpts=PTS-STARTPTS[short];[long][short]xfade=transition=fade:duration=1:offset=14[cycle];[cycle][1:v]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle[gif]" -map '[gif]' -an -threads 1 -loop 0 -y "$target/lights.gif"
ls -lh "$target/lights.gif"
