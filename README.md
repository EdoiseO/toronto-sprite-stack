# Toronto Sprite Stack

Build a pixel-art model of downtown Toronto. The sun follows Toronto time, the stadium roof slides open, and trains pass beneath the skyline. This branch pairs a rotating WebGL 2 city with the original fixed-camera artwork.

**[Explore the coverage map](#claim-a-toronto-tile)** · [GitHub grid](coverage/tiles.geojson) · [Contribute a change](CONTRIBUTING.md) · [Coding assistants](AGENTS.md) · [3D renderer](clock/orbit.md) · [Data and artwork](CONTRIBUTING.md#data-and-artwork)

<a href="https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site"><img src="preview/Toronto-orbit.webp" width="100%" alt="Toronto Harbour, the CN Tower and Rogers Centre through rain, snow and sunset"></a>

**[Open the public 3D clock](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site)** · [Watch the 90-second cinematic](preview/Toronto-cinematic.mp4) · [Cycle all 18 weather presets](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#weather) · [Browse teams](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#teams)

The Railway Lands are a rotating 3D miniature. Watch the roof retract, [follow a train into Union Station](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#rail) or [look back at the city from Lake Ontario](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#water). The 16-second orbit above takes the city through rain, snow, a thaw and sunset.

The [tower-left view](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#portfolio) puts the CN Tower and Rogers Centre on the left using the same 3D model. **Classic** opens the original fixed camera.

The [cinematic](preview/README.md#cinematic) moves from the retracting roof to Union Station, along the lake and back through the illuminated city. The film is exclusive to this branch.

## Claim a Toronto tile

[Browse the grid on GitHub](coverage/tiles.geojson) for merged results. **The interactive map includes open claims.** It shows the same tiles over the roofs and streets of the 3D city. You can search, check a tile by day and night and copy its claim command.

### 1. Open the map

If you have access to a hosted map, open it on your phone or computer. It refreshes claims from GitHub and lets you explore the scene. Anyone can [browse the merged grid](coverage/tiles.geojson) or run the live map locally. A shared HTML snapshot only shows the moment it was saved.

For local viewing and for claims, use a computer with Git, Python 3.12+ and a browser. Already on this branch? Run just the last command from the repository root.

```sh
git clone --filter=blob:none --single-branch --branch feature/toronto-coverage-map https://github.com/EdoiseO/toronto-sprite-stack.git
cd toronto-sprite-stack
python3 coverage/map.py
```

The map opens in your browser. If it doesn’t, open the address printed in the terminal. Leave it running and use a second terminal in the same folder for commands. Press Ctrl+C in the first terminal to stop the map.

Choose an area, then one of its 16 tiles. Or search for `CN Tower`, `R16-C16` or `Front Street West 22`. A gold question mark means an earlier note needs another look. The map key lets you browse by status.

**Unreviewed** and **Needs work** are good places to start. **Claimed** and **In review** already have someone working on them. **OK** means the inspection found no change needed. **Approved** means a fix passed independent review.

### 2. Open one draft

Install the [GitHub CLI](https://cli.github.com/) and run `gh auth login`. Choose GitHub.com and HTTPS and let it authenticate Git. Set your Git author name and email before the first commit.

In a clean checkout, choose **Start a claim** on the tile. Tick a landmark if you plan to review it. Copy the command and run it in the second terminal. The example checks and claims the CN Tower tile only. Substitute your own ID.

```sh
python3 coverage/work.py status R16-C16 --live
python3 coverage/work.py claim R16-C16 --publish
```

This creates or reuses your fork, pushes a new topic branch and opens a **public draft pull request**. It fills in the IDs, uses your GitHub name and links the tile to the draft. Keep that same PR for your work. Click **Refresh** beside GitHub on the map to see your name and PR. If two people claim the same tile, the earliest valid open PR wins. Check the result before starting.

To review a landmark too, include it in that first command, for example `python3 coverage/work.py claim R16-C16 --landmark L-TOWER --publish`. Use the landmark’s **home tile**. You can list adjacent tile IDs together for a change that crosses a boundary.

### 3. Inspect and submit

From the tile, open **Day**, **Night** and **Phone**. The local map includes the 3D player. Use a WebGL 2 browser. Compare the roof and both sides by day and night. Inspect at desktop size and 346 × 208. Look for a readable silhouette, quiet glass, grouped lights and the same lit suites through rotation. Put the scene link from **Bookmarks** and your observations in the draft. Restart the map after rebuilding the player or scene.

With a clean checkout, choose **one** command and replace the sample note with your observation. The helper appends your note, pushes your committed work and marks the draft ready.

```sh
python3 coverage/work.py submit ok "The gap stays visible from both sides." --publish
python3 coverage/work.py submit needs-work "The roof disappears from the south at night." --publish
python3 coverage/work.py submit fix "Restored the roof edge in both views." --publish
```

For a fix, stage the intended scene files, run `python3 coverage/work.py hashes`, inspect the diff, then include `SHA256SUMS` in your commit **before** submitting. A scene change needs `fix`. Only Phillip can approve it, after checking the current revision against the building manifesto and running the phone test himself. He cannot approve his own work.

### 4. See the change

Click **Refresh** on the map or repeat `python3 coverage/work.py status R16-C16 --live`. The live status changes from **Claimed** to **In review**. A proposed result in the PR becomes final on the shared map after merge. A first contribution can show **Approval required** while Phillip allows GitHub Actions to run. Your draft still holds the tile. For fixes, a green **Toronto coverage** check verifies the rows. Wait for the separate **Phillip approval** check too.

Your draft holds the tile until it is merged or closed. Close it if you stop. If linking was interrupted after the draft opened, run `python3 coverage/work.py link 123 --publish` with its real number.

<details>
<summary>Another tile, an offline trial or a failed check</summary>

- To start again after a merge, switch to `feature/toronto-coverage-map` in a clean checkout and run `git pull --ff-only origin feature/toronto-coverage-map`.
- For private practice, use a disposable clean checkout and `python3 coverage/work.py claim R16-C16 --owner YOUR-LOGIN`. This only edits your local GeoJSON. Inspect `git diff`. Public commands require `--publish`.
- For a portable copy, run `python3 coverage/map.py --html ../Toronto-coverage.html` and open that file in a browser. The single file includes the map and search. It shows a snapshot. Day and night links open the public player, which can differ from your checkout.
- For a local preview without GitHub, run `python3 coverage/map.py --offline`. A saved or local copy may miss open claims. Retry the live check before reserving work.
- If the PR check fails, compare the IDs on the `Tiles:` and `Landmarks:` lines against the changed rows. Overlapping claims must be resolved before continuing. See [review rules](CONTRIBUTING.md#tile-review-and-approval).

</details>

## Run the city locally

The interactive clock lives on `feature/toronto-solar-clock`. Use Git, Python 3.12 or newer and a browser with WebGL 2. The repository includes the city models and schedules. You can explore them without an API key or an npm install.

To explore the city without a checkout, [open the public player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/). To help check a block, [claim a tile](#claim-a-toronto-tile) and [use the local street tools](CONTRIBUTING.md#review-a-street).

```sh
git clone --branch feature/toronto-solar-clock --single-branch --depth 1 https://github.com/EdoiseO/toronto-sprite-stack.git
cd toronto-sprite-stack
python3 clock/serve.py
```

Already on this branch? Run just the last command from the repository root. Open [the local player](http://127.0.0.1:8053/) and select **Harbour → Orbit**. Stop the server with Ctrl+C. Restart it after editing the player because it builds the page at startup.

### Make a standalone copy

```sh
python3 clock/build.py
```

Open `clock/Toronto.html` directly in your browser. This copy works offline. Add `--no-crests` to use original jersey sprites in place of the club marks. The [player guide](clock/README.md) also covers static web builds, weather, scores and rail estimates.

## Try a scene

| Select | What to watch |
| --- | --- |
| **Harbour → Orbit** | A one-minute turn. Drag to adjust the angle, Shift-drag to pan and scroll to zoom. |
| **Tours → Weather cycle** | All 18 conditions in 54 seconds, repeating from clear skies to snow and back. Pause on a frame or change the camera during playback. |
| **Events → June game preview** | Yankees at Blue Jays, animated pixel board and confetti in the open stadium. Choose **Tours → Roof replay** to inspect the three moving leaves. Search **Events** by team, league or artist. |
| [**Events → Scores**](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#scores) | Follow the latest Toronto home matchups. Choose a result to see its board at Scotiabank Arena or Rogers Centre. |
| **Events → Teams** | Browse 94 team marks. Choose a club to find its Toronto games and preview a matchup. |
| **Water → View shoreline** | Compare rain impacts, hail, drifting ice and a frozen harbour. Pick December 2012 and June 2019 in **Water** to see how the bank changes. |
| **Trains → Union Station → Sample day** | Choose the 11:15 arrival from Aldershot to ride along the rail corridor. |
| **Places** | Find 48 landmarks, artworks and viewpoints and 123 named streets and drives. Compare a pin with Google Maps or rotate to inspect the rooftops. |
| **Lights → Observation deck** | Switch between dated CN Tower colours. **Fireworks** takes you to midnight on New Year's Day 2027. |
| **Bookmarks → Scene link** | Reopen a camera, Toronto minute and weather combination in another tab. |

**Live** follows Toronto's clock. Choose **Toronto now** under weather for a current Open-Meteo estimate. Web players check the Maple Leafs, Raptors and Blue Jays at home and refresh active games about every 30 seconds. The standalone file starts with automatic scores off. The offline schedule supplies **Projected** previews. Train delay estimates require an explicit check. Train positions, roof decisions, lake levels and vessel movements are illustrated.

[Player guide](clock/README.md) · [Map audit](source/toronto-railway-lands/ORBIT-MAP.md) · [Landmarks](source/toronto-railway-lands/LANDMARKS.md) · [Union Station and public art](source/toronto-railway-lands/UNION.md) · [Water](clock/lake.md) · [Night lights](clock/lights.md) · [Events](clock/board.md) · [Trains](clock/rail.md) · [Previews](preview/README.md)

## Portfolio framing

Select **? → Skyline camera → Tower on the left** or [watch the weather change from the portfolio camera](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#portfolio?at=2026-06-13T00:15Z&tour=weather). The [portfolio branch](https://github.com/EdoiseO/toronto-sprite-stack/tree/feature/portfolio-tower-left) opens on that angle and contains the current desktop and phone artwork. The Student Market exports below preserve the original layout.

## Explore the skyline · Desktop and mobile

[![White corner icon and expanded Explore the skyline label](preview/Skyline-button.png)](skyline/README.md)

Tap the white corners to reveal **Explore the skyline**. Tap again to hide the marketplace and see the city. Desktop shows the full scene. On a phone the CN Tower and Rogers Centre stay in view when you rotate. The camera saves a clean PNG of the current view.

[Watch the transition](preview/Explore-the-skyline.mp4) · [Build both viewers](skyline/README.md) · [Mobile artwork](skyline/mobile) · [Rebuild the README loops](preview/tools/README.md)

## Student Market · v1.0.0

This scene uses stacked sprites to show Toronto’s Railway Lands from above in Phillip Onofua’s portfolio. The fixed camera keeps the CN Tower and Rogers Centre in frame as the tower changes colour, trains pass and traffic moves through the city.

![Toronto at midnight with the CN Tower, Rogers Centre and the financial district](assets/Toronto-midnight.png)

## Use the artwork

| File | Use |
| --- | --- |
| [Midnight PNG](assets/Toronto-midnight.png) | Night background and animation poster |
| [Daylight PNG](assets/Toronto-daylight.png) | Day background at the same camera position |
| [Animated GIF](assets/Toronto-lights.gif) | 16.5-second loop used in the Figma prototype |
| [City MP4](assets/Toronto-motion.mp4) | Clean 16.5-second animation at 16 fps |
| [Student Market preview](preview/Student-Market-shadows.mp4) | Animation with the marketplace window in place |

The four city assets are 2320 × 1316. All share the same framing. Keep the marketplace window on a separate layer so its link and size remain editable. The preview shows the desktop composition at 1160 × 658.

## Recreate the portfolio layout

[Open the Student Market design in Figma](https://www.figma.com/design/RYtaMatsm0ejS71YcamffN/Phillip-Onofua-Portfolio-Directions?node-id=498-11051)

| Placement in pixels | Desktop | Mobile |
| --- | --- | --- |
| Hero size | 1160 × 658 | 346 × 208 |
| City size | 1160 × 658 | 366.69 × 208 |
| City origin | (0, 0) | (−4.48, 0) |
| Browser width | 568 | 170 |
| Browser origin | (296, 119.56) | (88, 39.58) |

Use the same crop for all three states. The prototype starts at midnight, changes to the animated scene after four seconds and returns to the still after 15 seconds of animation. Tapping the city switches between day and night. The marketplace window opens the live project.

## Edit or render the scene

Open the [renderer instructions](source/README.md) for dependencies, camera settings and lighting controls. The two source directories share code. Keep them together. The saved artwork is ready for reuse without rendering. Within the source tree, older review images support the original scene tools.

To render just the stills from the repository root after installing the dependencies, run

```sh
cd source
python3 toronto-railway-lands/city_motion.py --daylight --stills-only --output wide
```

The `v1.0.0` tag preserves the approved night shadows, detailed skyline and matching day view. Verify the packaged files from the repository root on macOS with `shasum -a 256 -c SHA256SUMS`. The live coverage register is checked separately with `python3 coverage/grid.py --check`.

## Credits

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). Lake Ontario levels adapted from the [Great Lakes Coordinating Committee’s monthly means](https://doi.org/10.5281/zenodo.21908489) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. See [sources and credits](source/Sources%20and%20credits.md) for the full attribution.

Includes VIA Rail Canada schedule information. See [rail sources and service dates](clock/rail.md).

Data used in this product or service is provided with the permission of Metrolinx. Metrolinx makes no representations or warranties of any kind, express or implied, with respect to the Data and assumes no responsibility for the accuracy or currency of the data used in this product or service.
