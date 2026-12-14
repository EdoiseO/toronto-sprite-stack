# Toronto Sprite Stack · Harbour Lights

<a href="preview/Student-Market-shadows.mp4"><img src="preview/Harbour-Lights.gif" width="100%" alt="Student Market centred over Toronto at night, with a red CN Tower, a violet Rogers Centre and their lights on the harbour."></a>

**[Watch the one-minute preview](preview/Student-Market-shadows.mp4)** · [Desktop in Figma](https://www.figma.com/design/RYtaMatsm0ejS71YcamffN/Phillip-Onofua-Portfolio-Directions?node-id=498-11051) · [Mobile in Figma](https://www.figma.com/design/RYtaMatsm0ejS71YcamffN/Phillip-Onofua-Portfolio-Directions?node-id=498-11073) · [Explore the skyline](skyline/README.md)

The **Harbour Lights** view looks down at Toronto from 34° above the lake. Student Market stays in the middle while elevators move, cars follow the waterfront and the tower’s red reflection ripples across the water. Tap the skyline to switch between day and night. Select the browser window to visit Student Market.

## Run this branch

```sh
python3 clock/build.py
python3 skyline/build.py
```

For the portfolio, open `skyline/dist/Explore-the-skyline.html` or `skyline/dist/Explore-the-skyline-mobile.html`. Both files work offline and honour reduced motion.

For the interactive 3D clock, open `clock/Toronto.html` in a WebGL 2 browser. It runs offline. For a smaller first load, run `python3 clock/serve.py` and open [the local player](http://127.0.0.1:8053/). There is no package install for either build. Use `--no-crests` with the builder to substitute original jersey sprites for the club marks.

## Weather and game day

<a href="preview/Toronto-weather.mp4"><img src="preview/Toronto-cycle.webp" width="100%" alt="The stadium roof closes after the game, rain turns to snow and the sun rises over Toronto."></a>

The clock on this branch opens on **Skyline → Harbour Lights**. Choose **Classic** for the original fixed camera. Use **Clear skies → Cycle all 18** for a weather tour from the same angle. Select a condition to stay there.

[Watch the 54-second film](preview/Toronto-weather.mp4) · [View the weather loop](preview/Toronto-weather.webp) · [Open the separate public Panorama player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site) · [Browse teams](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#teams)

## Try a scene

| Select | What to watch |
| --- | --- |
| **Harbour → Orbit** | A one-minute turn. Drag to adjust the angle, Shift-drag to pan and scroll to zoom. |
| **Tours → Weather cycle** | All 18 conditions in 54 seconds, repeating from clear skies to snow and back. Pause on a frame or change the camera during playback. |
| **Events → June game preview** | Yankees at Blue Jays, animated pixel board and confetti in the open stadium. Choose **Tours → Roof replay** to inspect the three moving leaves. Search **Events** by team, league or artist. |
| **Events → Teams** | Choose any of 94 team marks and open a Toronto game. |
| **Water → View shoreline** | Compare rain impacts, hail, drifting ice and a frozen harbour. Pick December 2012 and June 2019 in **Water** to see how the bank changes. |
| **Trains → Union Station → Sample day** | Choose the 11:15 arrival from Aldershot to ride along the rail corridor. |
| **Places** | Find 48 landmarks, artworks and viewpoints and 123 named streets and drives. Compare a pin with Google Maps or rotate to inspect the rooftops. |
| **Lights → Observation deck** | Switch between dated CN Tower colours. **Fireworks** takes you to midnight on New Year's Day 2027. |
| **Bookmarks → Scene link** | Reopen a camera, Toronto minute and weather combination in another tab. |

**Live** follows Toronto's clock. Choose **Toronto now** under weather for a current Open-Meteo estimate. Game windows and train schedules run from snapshots. Current MLB status and operator delay estimates require explicit checks. Train positions, roof decisions, lake levels and vessel movements are illustrated.

[Player guide](clock/README.md) · [Map audit](source/toronto-railway-lands/ORBIT-MAP.md) · [Landmarks](source/toronto-railway-lands/LANDMARKS.md) · [Union Station and public art](source/toronto-railway-lands/UNION.md) · [Water](clock/lake.md) · [Night lights](clock/lights.md) · [Events](clock/board.md) · [Trains](clock/rail.md) · [Previews](preview/README.md)

## Portfolio framing

On the 2320 × 1316 plate the tower base sits near (436, 711), or (402, 711) in the portrait crop. Student Market has its own centred layer. Day and night share the same camera and traffic timing. Desktop includes rail traffic. The phone keeps roads, light and water in motion without trains.

## Explore the skyline · Desktop and mobile

[![White corner icon and expanded Explore the skyline label](preview/Skyline-button.png)](skyline/README.md)

Tap the white corners to reveal **Explore the skyline**. Tap again to hide the marketplace and see the city. Desktop shows the full scene. On a phone the CN Tower and Rogers Centre stay in view when you rotate. The camera saves a clean PNG of the current view.

[Watch the transition](preview/Explore-the-skyline.mp4) · [Build both viewers](skyline/README.md) · [Mobile artwork](skyline/mobile) · [Rebuild the README loops](preview/tools/README.md)

## Harbour Lights · Background

The tower, animated vehicles and stadium in the following artwork come from the [3D clock](clock/README.md). The [render guide](skyline/README.md) explains how to rebuild it.

![Toronto at midnight with the CN Tower, Rogers Centre and the financial district](assets/Toronto-midnight.png)

## Use the artwork

| File | Use |
| --- | --- |
| [Midnight PNG](assets/Toronto-midnight.png) | Night background and animation poster |
| [Daylight PNG](assets/Toronto-daylight.png) | Day background at the same camera position |
| [Animated GIF](assets/Toronto-lights.gif) | 15-second light study for Figma |
| [Night MP4](assets/Toronto-motion.mp4) | Red tower, rippling reflections and traffic at 24 fps for one minute |
| [Day MP4](assets/Toronto-day-motion.mp4) | Daylight motion with matching vehicle positions |
| [Student Market preview](preview/Student-Market-shadows.mp4) | Animation with the marketplace window in place |

The PNG and MP4 plates are 2320 × 1316. The Figma GIF and animated README preview are 1160 × 658. Keep the marketplace window on a separate layer so its link and size remain editable. The preview shows the desktop composition at 1160 × 658.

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

Follow the [portfolio render guide](skyline/README.md) to create the tower-left day and night artwork from a 3D web build. The [voxel renderer](source/README.md) and [mesh exporter](clock/orbit.md) are available for architectural edits.

The `v1.0.0` tag preserves the approved night shadows, detailed skyline and matching day view. Verify the packaged files from the repository root on macOS with `shasum -a 256 -c SHA256SUMS`.

## Credits

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). Lake Ontario levels adapted from the [Great Lakes Coordinating Committee’s monthly means](https://doi.org/10.5281/zenodo.21908489) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. See [sources and credits](source/Sources%20and%20credits.md) for the full attribution.

Includes VIA Rail Canada schedule information. See [rail sources and service dates](clock/rail.md).

Data used in this product or service is provided with the permission of Metrolinx. Metrolinx makes no representations or warranties of any kind, express or implied, with respect to the Data and assumes no responsibility for the accuracy or currency of the data used in this product or service.
