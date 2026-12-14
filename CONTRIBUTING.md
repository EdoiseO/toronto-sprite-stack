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

## Tile review and approval

[Start in the README](README.md#claim-a-toronto-tile). The coverage pilot targets `feature/toronto-coverage-map`. Use one draft for the reservation, any scene work and the proposed result. The [GeoJSON](coverage/tiles.geojson) holds the rows. The live view reads pending edits to those same rows from open PRs. It never posts to the old street thread.

### How to read the grid

The full 4,096 m playable square has 32 rows from north to south and 32 columns from west to east. Each tile is 128 scene metres wide. The CN Tower is in `R16-C16`. X grows east, Y grows south. At a seam use the tile east or south of the line. The ground includes −1,984 m and ends just before +2,112 m on both axes. Use a building’s model centre even if an edge overhangs the ground.

A landmark has its own result and one `home_tile`. The home tile’s PR may also name that landmark. Its `other_tiles` are approximate location hints. Claiming a tile does not automatically mark every nearby landmark inspected. Water tiles stay available for harbour work.

### Claim → PR → review → approved

1. **Claim** with the README helper. The first valid open PR wins, with the lower PR number breaking a tie. Use GitHub’s author, creation time in UTC and PR number. A reservation without a PR expires exactly 14 days after `claimed_at`. The next view treats that unlinked tile as unreviewed and preserves its notes. A linked draft or review stays active until the PR closes.
2. **Open the draft** using the helper or copy the [template](.github/pull_request_template.md) by hand. The helper supplies it explicitly because [automatic templates depend on the default branch](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository). Put `Tiles: R16-C16` and `Landmarks: L-TOWER` on separate lines, substituting your IDs. Space or comma separators work. Use `none` for an empty list. Unrelated changes use `Tiles: none`.
3. **Submit** a survey as `ok` or `needs-work` with a specific finding. A scene fix proposes `approved` as the result **after merge**. The live view shows the PR author and `in-review` until merge, even if the proposed row says `approved`. The read-only check compares the actual merge diff with its base, checks each named row and rejects a scene edit without coverage. It checks both paths of a rename.
4. **Review** the latest revision. Only Phillip ([@EdoiseO](https://github.com/EdoiseO)) may approve. The author and tile owner are excluded. This leaves Phillip’s own fixes pending unless the approval policy changes. Open the same player pose on both builds. Compare the [manifesto](AGENTS.md#building-art-manifesto), then inspect the 346 × 208 view by day and night. Orbit slowly to check the silhouette, room groupings and stability of the lit suites. Include the following three lines in the **Approve** review, substituting the actual scene fragment. Add observations or screenshots from the player as appropriate.

```text
Manifesto: checked
Phone: 346x208 day and night
Scene: #harbour?at=2026-12-13T18:00Z&pose=100,53,161,13,33,1922
```

When copying a link from the player, use the part starting at `#`. Commas in the pose may appear as `%2C`. Both forms work.

5. **Merge** a fix only after both **Toronto coverage** and **Phillip approval** pass on the latest revision. The first check can pass while the second is still pending. For a survey, only the coverage check is needed. Review submissions, edits and dismissals trigger a check. A new commit requires a new approval. A failed check is visible on GitHub. Making it a required merge condition needs a repository rule. Closing without merging frees the tile. To revise a submitted fix, commit and push the corrections to the same topic branch and request a new review.

### Earlier street reports

The [old street thread](https://github.com/EdoiseO/toronto-sprite-stack/issues/1) had two completed findings and no active reservations on December 14, 2026. The TD Terrace and RBC Centre reports describe a different scene build. Both notes keep the source model, stop key and direct comment link. They are useful places to start. Check the current artwork before deciding whether either building needs work. An unreviewed tile with notes is a recheck. Closing a draft restores the merged row.

### Coverage map exports

Run `python3 coverage/map.py` from the root to open the live map. It uses a loopback-only server with a temporary copy of the local player. No publishing action runs in the browser. Search by tile, landmark, street or stop. The key lists all six statuses. The initial 8 × 8 groups only control zoom. A question mark flags a recheck and a number groups nearby findings. Arrow keys move through the map. Escape goes back.

**Refresh** re-reads the register and reservations on GitHub. A failed request leaves the last view visible with a warning. The local player and the north-up image reflect your checkout. Restart the server after a scene rebuild. The phone view gives the same player canvas 346 × 208 CSS pixels, with controls and scoreboards hidden. Compare both builds yourself.

```sh
python3 coverage/map.py --check
python3 coverage/map.py --html ../Toronto-coverage.html --png ../Toronto-coverage.png
```

Both exports use the same snapshot. Add `--offline` for local rows only. The portable HTML needs no other files or packages. Links from it open the public player. The PNG requires Pillow 10.1+ with WebP support. Save exports outside the checkout to keep the claim command ready.

To build a hosted copy, run `python3 coverage/build_site.py ../toronto-map` with an empty output directory. Serve its contents at the web root. The export contains the player and phone view. Rebuild it after scene or map code changes. The browser reads the public register and open pull requests directly from GitHub on opening, on **Refresh** and about every five minutes while visible. Newly merged rows and open claims appear without a rebuild. If a request fails or GitHub limits traffic, a warning identifies the saved view. Check live status before claiming a tile. No GitHub token or account is needed to browse. The claim command runs in a contributor's checkout.

The hosted map pauses for [GitHub’s rate limit](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api#exceeding-the-rate-limit) when it receives a 403 or 429. It waits for the reported reset or retry time, falling back to five minutes if neither is available. The page shows the next check time. To guard against incorrect device clocks and reset dates, the map checks again after at most one hour plus a one-second margin.

The map image and search index contain no claim data. The renderer reads upward-facing roof and ground surfaces from the packed mesh and daytime textures. It samples each metre, keeps the highest surface, shades the original roof colours and uses the shoreline mask for water. The roof is closed and moving actors are omitted. Place names and camera poses come from the scene and street tools.

When the scene inputs change, `--check` fails and the local map warns about the image and search index. Refresh these two generated files with the [renderer dependencies](#changing-the-physical-city) and Node. To preview outside the checkout, add `--output ../map-preview`.

```sh
python3 coverage/render.py
python3 coverage/map.py --check
python3 coverage/grid.py --drift
```

Review `coverage/toronto.webp` and `coverage/places.json` alongside the affected scene changes. Include them in the staged checksum update. The renderer never rewrites the GeoJSON or the player. [Source credits](source/Sources%20and%20credits.md) apply to the map and all exports.

### Maintenance

The live GeoJSON is outside the packaged checksum manifest to avoid unrelated conflicts between concurrent claims. The standard check requires Python alone. Scene comparisons use the renderer’s NumPy and Pillow environment and read the existing [credited survey](source/Sources%20and%20credits.md).

```sh
python3 coverage/grid.py --check
python3 -m unittest discover -s coverage -p 'test_work*.py'
python3 coverage/grid.py --drift
python3 -m unittest discover -s coverage
```

Use `--drift` to compare the saved surfaces, landmark points and nearby tiles with the scene. A difference returns exit code 1. Inspect it before using `--refresh` in a separate maintenance change. Refresh preserves review fields and refuses to change a home tile with active work. For a metadata refresh, Phillip opens a register-only PR, includes `Coverage refresh: yes` on its own line and names the affected tiles, landmarks and both home tiles if a home changed. The creation command `--init` refuses an existing file. Keep one blank line between features.

## Review a street

Reserve the tile using the [coverage instructions](README.md#claim-a-toronto-tile). Use the [street guide](preview/tools/STREET-REVIEW.md) locally without `--share` for five views. The [original thread](https://github.com/EdoiseO/toronto-sprite-stack/issues/1) remains available as evidence.

The [street review tool](preview/tools/street-review.cjs) reads the same [street lines](clock/data/streets.json) as Places. It builds a standalone HTML file with a local street diagram. Google Maps and the player open only when you follow their links. The tool needs Node.js and the checkout. It uses [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) without a Maps API key.

```sh
node preview/tools/street-review.cjs --html ../Toronto-street-review.html
```

Open the new file in your browser. Pick **Local build** if you are testing changes with `clock/serve.py` on port 8053. The public preview can be behind your checkout. Use a new output filename each time you regenerate the guide.

1. Choose a street and stop. Try **Front Street West, stop 15, side B** for the block behind Rogers Centre. The dots are review positions along surveyed roads. Nearby street names help orient you.
2. Compare **Satellite** and **Model roof** for setbacks, roof colour and rooftop structures. Check each side in Street View, then use **Day** and **Night** to compare the same model camera. Look along the street for a corner angle.
3. Verify the panorama location, level and image date. If a link opens an empty view, use **Open the map pin** and [drag Pegman to a nearby blue line](https://support.google.com/maps/answer/3093484?co=GENIE.Platform%3DDesktop&hl=en) on desktop. Use **Check imagery** or **No panorama** if the view is inconclusive. Cross-check geometry with the City survey and current owner or architect references.
4. Record the side, address, image date, discrepancy and confidence. **Copy this review** includes the links. **Export notes** saves the annotated stops as Markdown. Export before closing or reloading the tab.

Choose **Refresh reports** to read the shared issue and **Jump to an update** to move to a location. Refreshing leaves your notes in this tab. Record the finding in the tile PR. Include coordinates in reports because stop numbers can change after a map update. Keep the survey attribution with shared guides. Link to map references and use your own artwork for the model.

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

## Open a pull request

For the coverage pilot, use the [tile workflow](#tile-review-and-approval) and target `feature/toronto-coverage-map`. For the original player branch, push your topic branch to a remote where you have access. For the branch in the example, run `git push -u origin feature/roundhouse-view`. On GitHub choose **base → feature/toronto-solar-clock** and your topic branch as the comparison. Check the file list for unrelated exports before submitting.

- Describe the location or behaviour and why you changed it.
- Include a scene fragment and comparison images for visual work. Link the source for a real-world detail and label estimates.
- List the checks you ran, relevant results and anything you could not verify.
- Keep unrelated recordings, local builds, credentials and raw downloaded feeds outside the change.

## Data and artwork

[Map and architectural credits](source/Sources%20and%20credits.md), [water data](clock/lake.md), [rail terms and attribution](clock/rail.md) and [team artwork](clock/board.md#team-artwork-and-portfolio-exports) have separate sources. Keep their notices with the corresponding material. Add provenance and reuse terms for new assets. Link reference photos when you do not have permission to redistribute them.

The player works with bundled schedules. Optional delay estimates read `METROLINX_API_KEY` from the local server environment. Never paste a key into a scene link, screenshot, client script or commit. Use `python3 clock/build.py --no-crests` for an offline copy with jerseys. That option only affects the exported player. The repository still contains the original team sheets.
