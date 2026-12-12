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

The desktop artwork comes from [the original assets](../assets). The mobile render keeps the tower lights and road traffic and omits trains. The phone uses a 16.5-second MP4 at 16 fps. The Figma preview uses a smaller [12-second GIF](mobile/lights.gif) and simulates camera feedback. Reduced motion starts on a still.

## Rebuild and verify

The four phone assets are included. To render them again, install the [renderer dependencies](../source/README.md) and FFmpeg with libx264 and libx264rgb. Run `python3 skyline/render_mobile.py --output path/to/new-render` for a separate copy. Omitting the output option replaces the four files in `skyline/mobile/` after validation.

After building the HTML files, run `node skyline/check.cjs` with Playwright and Chromium available. The offline check covers the two-step reveal, reduced motion, both phone crops, a simulated share cancellation and the return path. A real phone is needed to verify its native share sheet. To record the desktop walkthrough, run `node skyline/film.cjs` with FFmpeg installed. Both Node scripts accept an existing browser executable through `CHROMIUM_PATH`.

[Source credits and licences](../source/Sources%20and%20credits.md)
