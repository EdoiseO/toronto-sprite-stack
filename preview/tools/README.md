# Render and test the Toronto player

Run from the repository root. Use Python 3, Node.js, Playwright with a WebGL 2 Chromium browser, FFmpeg with libx264 for video and `webpmux` for animated WebP. An existing Chromium executable can be selected with `CHROMIUM_PATH`. Use new output directories and filenames.

```sh
npm install --no-save --no-package-lock playwright
npx playwright install chromium
python3 clock/build.py --web ../toronto-player
```

## Check the player

```sh
node preview/tools/player-check.cjs ../toronto-player ../web-check
python3 clock/build.py
node preview/tools/player-check.cjs clock/Toronto.html ../file-check
node preview/tools/roof-check.cjs ../toronto-player 360
node preview/tools/proof-crests.cjs ../Toronto-scoreboard.html
```

- The player check drives the actual controls at fourteen viewport sizes. It checks scheduled roof travel in subsecond steps, opening a saved scene from a fresh page, landscape controls and a full-window fallback. The optional last argument saves screenshots. The web check simulates a connection reset and fresh, delayed and expired Union feed data. It never needs a Metrolinx key.
- The roof check holds all other movement still at 13:00 and 23:00. It compares the stadium pixels on the way out and back and counts repeated steps for each renderer.
- The [club sheet inspector](../../clock/board.md) runs in a local HTML file. Its generator needs only Node.js and the checked-in artwork. It makes no requests to the leagues.

## Render one building

Follow the [per-building checklist](../../AGENTS.md#render-every-building-you-change). Build the player before editing and again after exporting the revised city. Use separate folders and your own local builds. Copy the six numbers after `pose=` in the building’s scene link. The first camera should show the whole building. The example uses RBC Centre.

```sh
node preview/tools/render-building.cjs ../before ../after ../wellington-check \
  "155 Wellington Street West" 102,-335,105,159,29,296 \
  roof=90,-333,148,20,75,171 entrance=101,-367,7,192,30,76 \
  opposite=102,-335,155,324,30,206
```

Open `../wellington-check/index.html` locally. Each address needs a fresh output folder. The tool saves pairs for the close camera and the wide harbour at desktop and simulated phone sizes. It also saves desktop pairs for each optional camera. Use the roof and entrance cameras when those features change. Every pair uses clear skies, Smooth quality, hidden boards and the same animation time. The times are 13:00, 16:46 and 19:10 in Toronto on 13 December 2026.

The offline capture saves settings, scene fragments and the SHA-256 of each web build’s index in `renders.json`. The index includes the hashed asset names. Keep the images local. Record independent real-world day and night references, watch both full orbits, check the dusk transition and measure frame timing in the running player. Still images cannot verify motion or performance.

## Render films and stills

```sh
node preview/tools/tour.cjs ../toronto-player cinematic ../Toronto-cinematic.mp4
node preview/tools/tour.cjs ../toronto-player story ../Toronto-tour.mp4
node preview/tools/tour.cjs ../toronto-player orbit ../Toronto-orbit.webp
node preview/tools/tour.cjs ../toronto-player roof ../Rogers-Centre.mp4
node preview/tools/tour.cjs ../toronto-player story ../frames 1 10 16 30 40 58 66 73
node preview/tools/atlas.cjs ../toronto-player ../atlas
```

The 90-second cinematic renders the 3D scene at 1920 × 1080 and 30 fps. It skips the title cards, event boards and outro text and includes dedicated shots of the station entrance, Old City Hall and CIBC Square. Its H.264 encoder caps the bit rate to keep the file under 100 MiB.

The annotated camera tour runs for 81 seconds at 30 fps. The roof comparison runs for 15 seconds at 60 fps. Both films are 1600 × 900. The supersampled 960 × 540 orbit runs for 16 seconds at 10 fps. Rain, snow and a thaw follow the camera around the harbour, with roof travel timed to the weather. Supply an output directory followed by sample times in seconds to render individual PNGs. The atlas command produces three JPEG studies covering the lake, daylight weather and night weather.

[scene.cjs](scene.cjs) reads the same embedded shaders, survey mesh, textures and fixture tables that the player uses. The capture tools run with networking disabled. Browser versions and system fonts can affect individual pixels.

## Rebuild the 3D portfolio loops

Use a Python virtual environment with NumPy and Pillow, plus Playwright, Chromium and `webpmux`.

```sh
python3 -m pip install numpy pillow
python3 preview/tools/build.py --film ../toronto-loops
```

The script builds the web player in a temporary directory, then renders the same 3D survey and tower-left camera offline. It checks the dimensions, frames, timing and infinite repeat of both 896 × 508 WebPs. The 20-second cycle follows the original game day timing at 12 fps. The 36-second gallery shows all 18 weather presets at 8 fps. The optional `--film` flag adds the 54-second weather film at 1920 × 1088 and 24 fps. Review the results before replacing the files in `preview/`.
