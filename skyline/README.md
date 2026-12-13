# Explore the skyline

The two portfolio studies use the same white corner icon. The first press reveals the label and a brief blue glow. The second opens the skyline in the same light. Use Back or Escape to return. The marketplace link and the day/night toggle work independently.

[Watch the transition](../preview/Explore-the-skyline.mp4) · [Desktop source](desktop.html) · [Mobile source](mobile.html) · [Phone art](mobile)

## Run locally

From the repository root, use Python 3 to create both standalone files.

```sh
python3 skyline/build.py
```

Open `skyline/dist/Explore-the-skyline.html` or `skyline/dist/Explore-the-skyline-mobile.html` in a browser. Each file embeds its images and animation. Use **Rotate** in the desktop simulation of the phone. The generated files stay out of Git. The [Toronto clock](../clock/README.md) is a separate experiment with live time, weather and bookmarks.

## Camera and framing

| View | Origin in the 2320 × 1316 scene | PNG size |
| --- | --- | --- |
| Desktop | 0, 0 | 2320 × 1316 |
| Portrait | 34, 0 | 740 × 1316 |
| Landscape | 16, 126 | 1760 × 990 |

The camera composites the current city layers with their visible opacity. The saved image leaves out the marketplace, controls and margins. The phone offers the PNG to the native share sheet when file sharing is available. Otherwise it shows the image for a long press or download. Cancelling the share sheet returns to the scene.

The 3D camera matches the original CN Tower placement and squash. Both viewers use 60-second loops at 24 fps. Switching lights seeks to the same point in the other film. Reduced motion starts at a still. The desktop includes an illustrative rail loop while the phone keeps the same roadway and tower animation without trains. The GIFs show a 15-second lighting cycle.

## Rebuild and verify

The [desktop art](../assets) and [phone art](mobile) are already included. To render them again, use Node.js with Playwright, Chromium and FFmpeg with libx264. Set `CHROMIUM_PATH` if necessary. Start from the repository root with a new output directory.

```sh
python3 clock/build.py --web ../player
node skyline/render.cjs ../player ../art
sh skyline/loops.sh ../art desktop
sh skyline/loops.sh ../art mobile
```

Copy the five files in `../art/mobile` to `skyline/mobile`. For desktop, put the corresponding files in `assets` using the names in the table. Rebuild both HTML files after updating artwork.

| Generated desktop file | Destination |
| --- | --- |
| day.png | Toronto-daylight.png |
| night.png | Toronto-midnight.png |
| day-motion.mp4 | Toronto-day-motion.mp4 |
| motion.mp4 | Toronto-motion.mp4 |
| lights.gif | Toronto-lights.gif |

The [3D renderer](render.cjs) requests full 2320 × 1316 frames for the artwork. The interactive renderer keeps the ordinary web resolution limit. The legacy `render_mobile.py` renders the old fixed-camera version only.

After building the HTML files, run `node skyline/check.cjs` with Playwright and Chromium available. The offline check covers the two-step reveal, day and night playback, the loop boundary, reduced motion, both phone crops, a simulated share cancellation and the return path. A real phone is needed to verify its native share sheet. To record the desktop walkthrough, run `node skyline/film.cjs` with FFmpeg installed. Both Node scripts accept an existing browser executable through `CHROMIUM_PATH`.

[Source credits and licences](../source/Sources%20and%20credits.md)
