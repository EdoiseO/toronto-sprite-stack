#!/bin/sh
set -eu
# Pass the render folder and screen name, or a source film and destination GIF.
case "$2" in
  desktop|mobile) source="$1/$2/motion.mp4"; dest="$1/$2/lights.gif" ;;
  *.gif) source="$1"; dest="$2" ;;
  *) echo 'Expected desktop, mobile or an output GIF' >&2; exit 2 ;;
esac
tmp=$(mktemp -d)
trap 'rm -f "$tmp/palette.png" "$tmp/loop.gif"; rmdir "$tmp"' EXIT
ffmpeg -nostdin -v error -threads 1 -filter_threads 1 -i "$source" -t 16 \
  -vf 'trim=duration=16,fps=3,scale=1160:658,palettegen=stats_mode=full' \
  -frames:v 1 -threads 1 -y "$tmp/palette.png"

# Keep the 15-second dissolve and 10 fps cadence under Figma's upload limit.
# Start at the native desktop frame size. Only reduce it for high-entropy scenes.
for width in 1160 1080 1040 960 880; do
  ffmpeg -nostdin -v error -y -threads 2 -i "$source" -threads 1 -i "$tmp/palette.png" \
    -filter_complex_threads 2 -filter_complex "
      [0:v]trim=duration=16,fps=10,scale=$width:-1:flags=lanczos,hqdn3d=0.12:0.12:10:9,format=rgb24,split[main][head];
      [main]trim=start=1,setpts=PTS-STARTPTS[long];
      [head]trim=duration=1,setpts=PTS-STARTPTS[short];
      [long][short]xfade=transition=fade:duration=1:offset=14[cycle];
      [cycle][1:v]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle[gif]" \
    -map '[gif]' -an -threads 1 -loop 0 "$tmp/loop.gif"
  if [ "$(wc -c < "$tmp/loop.gif")" -lt 10000000 ]; then
    mv "$tmp/loop.gif" "$dest"
    ls -lh "$dest"
    exit 0
  fi
done
echo 'Could not fit the scene into 10 MB' >&2
exit 1
