# Contributing to Toronto Sprite Stack

Pick a place you know. A screenshot of the wrong roofline, a corrected train stop or a better view of a landmark can all make a useful first contribution.

[Run the city](README.md#run-the-city-locally) · [Choose a file](#where-to-make-a-change) · [Check a change](#check-a-change) · [Open a pull request](#open-a-pull-request) · [Coding assistants](AGENTS.md)

## Get oriented

The 3D clock lives on [`feature/toronto-solar-clock`](https://github.com/EdoiseO/toronto-sprite-stack/tree/feature/toronto-solar-clock). If your checkout has no `clock/` folder, check your branch. You can [review a stop](preview/tools/STREET-REVIEW.md) without write access. For code changes, fork the repository if you cannot push a topic branch.

Use the [README setup](README.md#run-the-city-locally) for a new checkout. For an existing checkout, start at the repository root. Check for your own pending work before switching branches.

```sh
git status --short --branch
git fetch origin feature/toronto-solar-clock
git switch -c feature/roundhouse-view FETCH_HEAD
python3 clock/serve.py
```

Choose a branch name that describes your change. If you cloned a fork, fetch the project remote in the second command. Open [the local city](http://127.0.0.1:8053/). If port 8053 is busy, use `python3 clock/serve.py --port 8054` and open [port 8054](http://127.0.0.1:8054/). Restart the server and refresh the page after each edit.

### Report something without writing code

Open **Places**, find a landmark and turn the city until the issue is visible. Choose **Bookmarks → Scene link** and copy just the part starting with `#`. Share it with what you saw, what you expected and a screenshot. A local file path only works on your machine.

Try these views after starting the server. They use fixed UTC minutes so two people can compare the same light.

| View | What to check |
| --- | --- |
| [Behind Rogers Centre by day](http://127.0.0.1:8053/#city?at=2026-12-13T18:00Z&pose=-384,-59,66,-12,41,831) | Look for merged roofs, floating equipment and buildings covering tracks. |
| [Southcore by day](http://127.0.0.1:8053/#city?at=2026-12-13T18:00Z&pose=344,112,123,6,30,811) · [Same camera at night](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=344,112,123,6,30,811) | Compare building outlines, glass, room lights and signs. |
| [Harbour in heavy rain](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&sky=downpour) | Turn on Orbit and watch the water, windows and nearby roofs for flicker. |

## Review a street

**[Give your agent one stop](preview/tools/STREET-REVIEW.md#copy-this-prompt)** to pick an available location, render five model views and share observations in [issue #1](https://github.com/EdoiseO/toronto-sprite-stack/issues/1). The same tool works in private practice mode. The map below is for browsing the results and inspecting the city yourself.

The [street review tool](preview/tools/street-review.cjs) reads the same [street lines](clock/data/streets.json) as Places. The standalone page includes a street diagram and a north-up **Sky view** of the model. Google Maps and the player open only when you follow their links. The tool needs Node.js and the checkout. It uses [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) without a Maps API key.

```sh
node preview/tools/street-review.cjs --html ../Toronto-street-review.html
```

Open the new file in your browser. Pick **Local build** if you are testing changes with `clock/serve.py` on port 8053. The public preview can be behind your checkout. Use a new output filename each time you regenerate the guide.

1. Choose a street and stop. Try **Front Street West, stop 15, side B** for the block behind Rogers Centre. The dots are review positions along surveyed roads. Nearby street names help orient you.
2. Compare **Satellite** and **Model roof** for setbacks, roof colour and rooftop structures. Check each side in Street View, then use **Day** and **Night** to compare the same model camera. Look along the street for a corner angle.
3. Verify the panorama location, level and image date. If a link opens an empty view, use **Open the map pin** and [drag Pegman to a nearby blue line](https://support.google.com/maps/answer/3093484?co=GENIE.Platform%3DDesktop&hl=en) on desktop. Use **Check imagery** or **No panorama** if the view is inconclusive. Cross-check geometry with the City survey and current owner or architect references.
4. [Study every building twice](AGENTS.md#study-every-building-twice). Find an independent **after-dark** view of each building on both sides. Look for signatures such as the thin green bands high on TD Terrace. Check what stays dark, including gaps between suites and unlit roof areas. Record the source, date, angle and any uncertain details under **Real night evidence by building**. Label events and test colours separately. Switch on **Upper floors** to inspect the signs, then return to street level.
5. Record the side, address, image date, discrepancy and confidence. **Copy this review** includes the links. **Export notes** saves the annotated stops as Markdown. Export before closing or reloading the tab.

For a [sky map of reviewed stops and suggested landmarks](preview/tools/STREET-REVIEW.md#follow-progress), run the following command and choose **Sky view**. Omit `--reports` to build offline. **Night check open** highlights existing reports that still need real lighting evidence.

```sh
node preview/tools/street-review.cjs --html ../Toronto-sky.html --reports --followups preview/tools/landmark-followups.json
```

Choose **Refresh reports** to read the shared issue and **Jump to an update** to move to a location. Refreshing leaves your notes in this tab. Only the agent tool with `--share` can publish a review. Include coordinates in reports because stop numbers can change after a map update. Keep the survey attribution with shared guides. Link to map references and use your own artwork for the model.

For a text-only review, use `--list` for exact names and stop counts. Omit the final number from `--json` to see every stop on that street. The check validates positions, headings, URLs and model poses. Panorama coverage depends on the provider.

```sh
node preview/tools/street-review.cjs --list
node preview/tools/street-review.cjs --json "Front Street West" 15
node preview/tools/street-review.cjs --check
```

## Where to make a change

The city starts as a grid of coloured blocks called voxels. The [3D exporter](source/toronto-railway-lands/orbit_export.py) combines neighbouring exposed faces into rectangles. It gives each surface matching daytime and nighttime artwork. The [browser renderer](clock/orbit.js) draws the rectangles with WebGL 2 as the camera moves.

**Tower on the left** is a camera in this 3D scene. **Classic** uses fixed images, maps and a precomputed movement loop. A new 3D building can appear in the first view while Classic stays unchanged.

| Goal | Start here | Check |
| --- | --- | --- |
| Change a view or place marker | [Places](clock/places.js), [camera](clock/camera.js), [bookmarks](clock/bookmarks.js) | `clock/scene.test.cjs`, `clock/bookmarks.test.cjs` |
| Adjust controls or mobile layout | [Page](clock/player.html), [styles](clock/style.css), [app](clock/app.js) | [Browser checks](preview/tools/README.md#check-the-player) |
| Fix a building or roof | [Survey](source/toronto-railway-lands/ORBIT-MAP.md), [landmark models](source/toronto-railway-lands/LANDMARKS.md), [roof placement](source/toronto-railway-lands/orbit_roofs.py) | Python `test_orbit*.py` cases and matched views |
| Change signs, materials or lighting | [Landmarks](clock/landmarks.js), [3D shaders](clock/orbit.glsl), [shared lighting](clock/render.js) | `clock/landmarks.test.cjs`, day and night |
| Tune weather, waves or ice | [Weather](clock/weather.js), [lake](clock/lake.js), [water shader](clock/lake.glsl) | `clock/lake.test.cjs`, `clock/harbour.test.cjs` |
| Work on trains or the stadium | [Rail guide](clock/rail.md), [roof motion](clock/orbit.md#the-stadium-roof) | `clock/rail.test.cjs`, `clock/roof.test.cjs` |
| Improve the game boards | [Board guide](clock/board.md), [events](clock/events.js), [scores](clock/scores.js) | `clock/scene.test.cjs`, `clock/scores.test.cjs` |

### First code change — frame a landmark

1. Pick **Roundhouse Park** in Places. Save the current view with a scene link.
2. Find its row in [`clock/places.js`](clock/places.js). The values after the location are marker height, view width, yaw and pitch. Try reducing the width from `580` to `520` to zoom in. This is a framing experiment.
3. Restart the server and select the place again. An old scene link can restore its saved camera instead of your updated preset.
4. Compare the turntable, roof edge and tower on a phone-sized window and desktop. Keep the change only if the framing improves. Run the scene and bookmark tests below.

### Changing the physical city

Start with a footprint and an architectural reference. Coordinates are metres from the CN Tower. Positive X points east, positive Y south and positive Z up. A single survey outline can contain several towers over a shared base. Check the shape from the opposite side before adding windows. Use geometry for a stepped roof or projecting balcony and texture for flat window grids.

The regular player build uses the models already in [`clock/data/`](clock/data/). It does not run the geometry exporter. For geometry work use Python 3.12, NumPy, Pillow and a C++17 compiler available as `c++`. Keep both [source directories](source/README.md) together. On macOS or Linux, a separate environment and output directory keep a trial export out of tracked assets.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy pillow
.venv/bin/python source/toronto-railway-lands/orbit_export.py --output ../toronto-orbit-check
```

A trial export needs temporary disk space and can take several minutes. It leaves the local player on its existing city. When you intend to update the bundled 3D assets, check `git status --short clock/data` for other work first. Running the exporter without `--output` writes to `clock/data/`. Rebuild the player, review the changed files and test the exact assets you plan to submit. See [asset layout](clock/orbit.md#asset-layout) for the mesh and textures.

## Check a change

Use Node.js 22 or newer for the built-in test runner. The player checks below need no npm install. Pick the tests for your change first. These examples use a POSIX shell.

```sh
node --test clock/scene.test.cjs clock/bookmarks.test.cjs
```

For wider player changes run the full Node and Python checks from the repository root.

```sh
node --test --test-concurrency=1 clock/*.cjs
python3 -m unittest discover -s clock
git diff --check
```

For geometry changes use the environment above.

```sh
.venv/bin/python -m unittest discover -s source/toronto-railway-lands -p 'test_orbit*.py'
```

For a visual change, hold the scene link, window size and rendering mode constant. Capture before and after. Check a full turn in clear weather and a downpour, then inspect a close view. If you measure motion, include the browser, hardware, output resolution, Smooth or Standard setting and any missed frames. A rendered movie has its own playback rate. Measure the running player to check interactive speed.

### Render a building

Start with the [illustrated examples of window groups, glass and trim](preview/building-art/README.md). Everyone who changes a building should [render that building](AGENTS.md#render-every-building-you-change) and save the comparisons with their review. Keep a separate entry for each address even when several buildings share one survey block.

1. Before editing, build the current player with `python3 clock/build.py --web ../before`. After exporting the revised city, run `python3 clock/build.py --web ../after`. Serve the two folders on different local ports or use the [render tools](preview/tools/README.md). Existing servers keep the build they started with.
2. Save a close scene link. Use the [building capture command](preview/tools/README.md#render-one-building) for matched day, dusk and night views. For manual checks, use the same link in both players and repeat with the [manifesto’s harbour views](AGENTS.md#limit-the-work). Keep the weather and quality fixed and hide the boards. Check the roof, entrance and opposite side wherever the first angle hides a change.
3. Inspect the captures at desktop and phone size. Turn a full circle in clear weather and heavy rain. Check that signs stay attached, room lights stay in place and reflections follow the building through dusk. Watch the running player for stutters as well.
4. Record the address, the two builds, camera links, matching images, viewport, pixel ratio, quality, browser, hardware, frame times and any visible or untested problem. State whether the phone was simulated. Keep local captures outside Git and link the real day and night references separately.

## Open a pull request

Push your topic branch to a remote where you have access. For the branch in the example, run `git push -u origin feature/roundhouse-view`. On GitHub choose **base → feature/toronto-solar-clock** and your topic branch as the comparison. Check the file list for unrelated exports before submitting.

- Describe the location or behaviour and why you changed it.
- Include a scene fragment and comparison images for visual work. Link the source for a real-world detail and label estimates.
- List the checks you ran, relevant results and anything you could not verify.
- Keep unrelated recordings, local builds, credentials and raw downloaded feeds outside the change.

## Data and artwork

[Map and architectural credits](source/Sources%20and%20credits.md), [water data](clock/lake.md), [rail terms and attribution](clock/rail.md) and [team artwork](clock/board.md#team-artwork-and-portfolio-exports) have separate sources. Keep their notices with the corresponding material. Add provenance and reuse terms for new assets. Link reference photos when you do not have permission to redistribute them.

The player works with bundled schedules. Optional delay estimates read `METROLINX_API_KEY` from the local server environment. Never paste a key into a scene link, screenshot, client script or commit. Use `python3 clock/build.py --no-crests` for an offline copy with jerseys. That option only affects the exported player. The repository still contains the original team sheets.
