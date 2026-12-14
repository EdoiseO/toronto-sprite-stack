# Toronto solar clock

This branch opens **Skyline** with the 34° Harbour Lights camera from the [Student Market portfolio](../skyline/README.md). The live clock follows Toronto time and its lighting calendar. The portfolio uses a fixed red tower and violet dome at night. Use `#portfolio` to open that view directly. The alternate downtown angle remains available at `#city`. [Public Panorama](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site) opens on the harbour.

The clock has two renderers. **Harbour**, **Skyline**, **Rooftops**, **Stadium** and **Trains** start at different angles on the same [3D city](orbit.md). **Classic** uses the fixed tower-left portfolio composition. Both share Toronto time, the solar model, weather, the illustrated roof sequence, event boards and the [CN Tower lighting calendar](lights.md).

## Start here

[Open Panorama in the public player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site). Pick a camera across the top, use the compass for Places, and open **Tours** beside the clock for **24 hours**, **Weather cycle**, **Watch dusk**, **Game day** and **Roof replay**. On a phone the camera row sits just above the clock. **Full screen** and **Orbit** hide the floating camera controls when idle.

From the repository root run `python3 clock/build.py`. Open the resulting `clock/Toronto.html` in a browser with WebGL 2 and gzip DecompressionStream support. The standalone build embeds the complete scene, Classic motion and schedules. It works from disk without a server, sign-in or device location. The build uses the Python standard library.

Alternatively, run `python3 clock/serve.py` and open [localhost](http://127.0.0.1:8053/). This version loads the 3D scene first and requests Classic artwork only when selected. Use `python3 clock/build.py --web /path/to/empty/directory` to create the same site for a static server. Add `--no-crests` to either build command to replace league artwork with original jersey sprites.

The web build uses relative, content-hashed files. The standalone file embeds them. Both start offline with respect to external services. The only external reads triggered by the player are optional weather, MLB and server-side train checks. Source and location links open separately on request.

## Cameras and places

Use **? → Skyline camera** to choose **Downtown** or **Harbour Lights · Tower on the left**. The Skyline button returns to that angle. Both cameras can orbit. **Classic** keeps the original fixed view.

Drag to turn and tilt. Hold Shift while dragging to pan. Use two fingers to pan or pinch, or use the scroll wheel to zoom. A focused scene also accepts arrow keys, Shift + arrows, +, − and Home. **Orbit** takes a minute to go around the chosen point. The controls fade after a few seconds during orbit and full screen. Tap, move the pointer or focus a button to reveal them again.

On landscape phones the time, weather and replay controls sit beside the city so camera gestures leave them in reach. On a browser without native full screen, the corner button fills the browser window. Tap it again or press Escape to return.

The default **Smooth** setting reduces shimmer on moving signs and narrow windows. On a slower device, open **? → 3D rendering** and select **Standard** to reduce GPU load. Both settings keep the same scene and camera. See [how the renderer samples each pixel](orbit.md#smoothing-the-orbit).

Use **Places** to search 48 landmarks and viewpoints and 123 named streets and drives. Try **Old City Hall** for a working clock, **CIBC Square** for the two glass towers, or **Union Station · Front Street** for the [station and five nearby sculptures](../source/toronto-railway-lands/UNION.md). The marker and street overlay reproject as the camera moves. Select the label to compare the coordinates on Google Maps. See [the survey audit](../source/toronto-railway-lands/ORBIT-MAP.md) for known simplifications. Add a fragment such as `#stadium`, `#water`, `#rail`, `#deck` or `#classic` to open a specific camera.

**Trains** exposes the Union Station timetable and a selectable station cutaway. Follow a scheduled arrival or departure, or choose a continuous illustrative loop. The player uses [three published timetables](rail.md). The 3D routes, rolling stock and station dwell are a reconstruction. The optional local delay adapter needs a Metrolinx key in the server environment. The key is never part of a build.

**Events → Schedule** pairs the visiting and home marks for each game. The Teams view lists 94 clubs across MLB, NBA, NHL and the two AHL teams in the snapshot. Choose a club to find its games in Toronto. Use the sliders button to change board size or toggle boards and stadium confetti.

The snapshot includes 161 regular-season home games at Rogers Centre in 2026–27, 42 Maple Leafs and 41 Raptors home games for 2026–27, one Marlies game at the arena and 18 selected concerts across both venues. MLB starts and opponents come from the same schedule import. [nearby.py](nearby.py) reads the [NHL season](https://api-web.nhle.com/v1/club-schedule-season/TOR/20262027) and [Raptors schedule](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/tor/schedule?season=2027&seasontype=2). Concerts are a dated selection from [Scotiabank Arena](https://www.scotiabankarena.com/events/category/concerts), [Rogers Centre](https://www.mlb.com/bluejays/tickets/concerts) and [Ticketmaster](https://www.ticketmaster.ca/artist/781254?venueId=131114). Update `extra_dates` with verified listings before running `python3 clock/nearby.py`. The arena's [Marlies game](https://www.scotiabankarena.com/events/detail/toronto-marlies-vs-belleville-senators-7) uses Marlies and Belleville Senators marks.

A **Projected** board assumes 150 minutes for basketball or three hours for the other events. A fresh, user-initiated MLB status check can replace that estimate for two minutes in Live mode. Only a fresh in-progress reply can show a live score. See [board sizes, crest sources and export options](board.md).

## Explore the scene

- **Live** follows the current instant in Toronto, even on a computer set to another time zone. Lighting updates every ten seconds. During the scheduled opening and closing windows the roof position follows the clock on every animation frame. Returning to the tab rechecks the clock and skips missed time. The sprite clock pauses while hidden.
- Pick a date, drag the time slider, or jump to sunrise or sunset. A manual selection stays put until you choose another mode or reload. The slider spans the actual 23, 24 or 25 hours of that Toronto day. Changing dates selects the first occurrence of a repeated time and advances a missing time to 03:00.
- Open **Bookmarks** and choose **Save this scene** to keep the Toronto date, minute, camera pose, marked place, lake settings and weather preset in this browser. Choose a saved entry to return to it or **Remove** to delete it. Live conditions save as the nearest preset. Reopening a scene stops any tour and leaves the weather feed off. Bookmarks are local to the browser and player address.
- **Scene link ↗** opens the current scene in another tab. Copy that link to share a view, or use [an example in the standalone player](#scene-links) below.
- **24 hours** speeds through the selected day in 96 seconds. **Watch dusk** takes 26 seconds to cover the 110 minutes around sunset. **Game day** goes to the June preview. Each stops at its final time.
- **Weather cycle** runs all 18 presets in a 54-second loop. Open **Tours → Weather cycle** or choose **Cycle all 18** in the weather menu. The time stays fixed while the conditions change. You can pause, change the camera or orbit. Select a weather preset or choose **Stop weather cycle** to end the loop. The tour works offline and stops any weather feed.
- **Roof replay** cycles the roof in 15 seconds and restores the previous time selection or live clock. Choose **Clear skies** to enable replay when the weather has closed the dome.
- Reduced motion starts with parked sprites and still weather. Time and light still update. Tours and replays require an explicit action. The motion button controls the trains, road traffic, tower and weather animation. A browser without WebGL 2 gets a simple still blend. If motion decoding fails, the lit city remains visible.

## Scene links

Open the local build with `#portfolio` for Harbour Lights. Use `#weather` for the weather cycle from the starting camera. For a specific time and angle, append `&tour=weather` to a dated scene such as [the tower-left view at 20:15](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#portfolio?at=2026-06-13T00:15Z&tour=weather). Open [the schedule](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#events) with `#events` or [all 94 team marks](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#teams) with `#teams`.

Append a scene fragment to the player address. For example, `Toronto.html#stadium?at=2026-06-12T23:47Z` goes to Yankees at Blue Jays at 19:47 in Toronto. Try `#water?at=2026-06-12T18:00Z&sky=downpour&level=high` for the shoreline. The UTC minute keeps the two occurrences of 01:30 distinct when the clocks go back.

Links created by the bookmark panel also include your camera position and any pinned place. Only the part after `#` is needed to reproduce the scene with another copy of the player. The fragment stays in the browser and contains no feed credentials. A full `file:` link includes your local path and only works where that file is available.

## Toronto weather

Compare the 18 presets [by day](../preview/Toronto-weather-day.jpg) and [by night](../preview/Toronto-weather-night.jpg), or [watch the earlier Classic study](../preview/Toronto-weather.mp4). Open the **Clear skies** menu to try any of them at the selected time. The clock and moving sprites keep their place when you change the weather.

- Passing clouds shade the streets. Lake fog settles between the towers, while low cloud hides their upper floors. Summer haze warms the distance. Gusts sweep leaves along the ground.
- Drizzle, rain and downpours change the length and density of the streaks. Wet streets pick up the moving headlights. Thunderstorms add a slow glow in the clouds. Hail mixes bright pellets with rain.
- Freezing rain catches the edges of roofs and tracks. Mixed precipitation leaves slush. Light snow, steady snow and snowstorms build from drifting flakes to windblown sheets. **Snow study** shows settled snow with no falling flakes.

In 3D, choose **Water → View shoreline**. Try a low or high lake, open water, drift ice or continuous ice. Boat routes, reflected lights, rain rings, hail impacts and the whitecaps on open water respond to weather. Select a bar on the water chart to compare months. Lake-wide means through 2025 and a seasonal average for later dates set the starting level. Wind can raise or lower the water independently of rain. See [Lake Ontario](lake.md) for the physics and limits.

Snow, rain and hail pass in front of or behind each visible surface, with a depth check at each pixel. The antenna uses a two-byte height so the full 553 m fits in the surface map. Snow collects on the observation deck ledges while moving cloud and storm haze pass across the tower and nearby buildings.

Choose **Toronto now** to return to the current clock and load a timestamped [Open-Meteo weather model estimate](https://open-meteo.com/en/docs) for 43.6426° N, 79.3871° W. The player uses weather codes, precipitation rates, cloud cover, visibility, wind and snow depth. These are visual interpretations. Low cloud and Snow study are manual presets. Moving the time slider, changing the date or starting a tour disconnects the feed and keeps the nearest preset. **Game day** starts with clear skies.

The player checks every 15 minutes while visible and retries after three minutes on failure. It labels the last good reading and discards it after 45 minutes. With no usable reading it shows a labelled clear preview. Selecting another weather preset cancels any pending request.

## Light and activity

The sun calculation uses the original survey origin at 43.64256515° N, 79.38712005° W. It evaluates solar declination and the equation of time in UTC, following the [NOAA solar calculator method](https://gml.noaa.gov/grad/solcalc/calcdetails.html). Sunrise and sunset use a geometric altitude of −0.833°. Buildings, clouds and local refraction can change when a visitor actually sees the sun.

The renderer removes the old fixed daytime ground shadow and keeps contact shading. It projects visible surface heights into the two-metre survey and samples toward the sun. Distant shadows fade between 265 and 410 metres. Classic retains the fixed camera. The 3D renderer uses a solar shadow map and mirrors the visible buildings, lights, roof and boats in the lake. Warm light concentrates on high surfaces in the evening. At dawn, haze lifts over the tracks and parks. The tower and its moving lights follow the city’s twilight curve. Street lamps and groups of office floors switch at different solar elevations. Tree colour and winter light vary smoothly by season.

Traffic follows Toronto civil time. Weekday rushes peak around 08:00 and 17:00. Weekends have a later, broader peak. Classic uses a rebaked one-minute transport and elevator reel. In 3D, rain, ice, snow and poor visibility slow cars. Changing weather leaves their current positions intact. The 3D view schedules train calls independently of road traffic. Stable queue slots fade in with traffic demand. Home games add an arrival wave and an exit wave near the stadium. Traffic and venue activity follow these patterns without live traffic or venue data.

## Rogers Centre

Watch the [opening from the hotel](https://www.youtube.com/watch?v=VLhTFZRvctg&t=10s) and [closing at night](https://www.youtube.com/watch?v=xwnRCPGTvoI&t=21s), or see the [panels close from inside](https://www.youtube.com/watch?v=LyJMwOjqwnk). The upper barrel vault slides north first. The second vault follows beneath it, and the south panel swings through the west side to nest over the fixed north cap. The movements overlap briefly. See [IIBEC’s roof study](https://iibec.org/publication-post/reroofing-an-icon-is-a-moving-target-a-case-study-of-the-reroofing-of-the-rogers-centre/) and [ASM’s panel diagram, figure 26](https://asremavad.com/wp-content/uploads/2020/01/29-High-Strength-Structural-and-High-Strength-Low-Alloy-Steels.pdf#page=53).

Both views use `roofPose` in `render.js` to move three rigid panels continuously. The fixed camera draws them over a roofless stadium plate, computing visibility and shadows for each position. Closing retraces the same path, even after a change of direction mid-cycle. Panel dimensions, relative timing and the 20-minute travel time are illustrative. The [Blue Jays venue guide](https://www.mlb.com/bluejays/ballpark/information/guide) describes how actual decisions depend on conditions.

The [side-by-side replay](../preview/Rogers-Centre.mp4) shows the daytime 3D park and Classic after dark. The earlier Classic sheet held 96 poses. Sampling it across 360 equal opening steps gave 265 unchanged transitions. The new [browser check](../preview/tools/roof-check.cjs) produced 361 distinct images in each view at both 13:00 and 23:00. Each closing image matched its opening counterpart. The check holds the sun and other motion still. Device performance still determines playback speed.

The **illustrative roof schedule** opens from 10:40 to 11:00 Toronto time in May through September, earlier if necessary to start at least 100 minutes before a home game. Closing begins 35 minutes after sunset or 195 minutes after the final scheduled start, whichever comes later, capped at 23:35. Doubleheaders share one opening. October through April stay closed, with event lighting and arrivals still active. The scene cannot confirm a real roof position or infer delays, concerts or postseason events.

Rain, hail, snow and Snow study close the dome. **Toronto now** also closes it below 4°C or with more than 5 mm of snow on the ground. Reopening requires two suitable readings 15 to 30 minutes apart, at least an hour before sunset, within the usual schedule. A lost connection keeps a weather closure in place. Manual presets let you rehearse the change immediately. Weather-triggered travel is compressed to 2.8 seconds for presets and eight seconds for the feed.

The snapshot taken December 13, 2026 uses MLB regular-season [2026](https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&season=2026&gameTypes=R&hydrate=venue) and [2027](https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&season=2027&gameTypes=R&hydrate=venue) starts, filtered to Blue Jays home games at Rogers Centre. There are 81 and 80 starts respectively. The August 19, 2027 home game is at another venue. Other years use seasonal hours alone. Run `python3 clock/schedule.py 2026 2027` to replace the snapshot with currently published times, then rebuild the player. The refresh requires internet access and the Toronto time zone database.

## Rebuild and check

- `python3 clock/build.py --web PATH` creates a static player in a dedicated output directory. Serve the directory over HTTP with access restricted to the owner. The browser loads the city first, then requests five-second motion packets as needed and retains the compressed bytes in memory for repeat playback. The browser preview is a snapshot. Rebuild and republish it after changing the renderer or data.
- `node --test --test-concurrency=1 clock/*.cjs` checks solar timing, daylight saving, traffic, geometry, game states, graphics, train playback, water, lights and all 960 Classic frames. `python3 -m unittest discover -s clock` checks the GTFS importer, delay parser and build.
- `python3 source/toronto-railway-lands/orbit_export.py` rebuilds the new mesh and street index. Read the [packing notes](orbit.md) before changing materials. `python3 -m unittest discover -s source/toronto-railway-lands -p 'test_orbit*.py'` checks the 3D survey, landmarks, station, and the full traffic loop at 32 Hz. The exporter and survey tests require NumPy and Pillow.
- `python3 source/toronto-railway-lands/solar_bake.py` rebuilds the plates, surface and height maps, roofless stadium plates and motion packets from the voxel source. Use the [renderer dependencies](../source/README.md). Allow several minutes and a few GB of scratch space. Pass `--output PATH` to compare a new render separately. Refresh the schedule independently.
- Classic runs at 2320 × 1316 and 16 fps. Each of twelve five-second gzip packets holds 80 frames. Each frame starts with a little-endian uint32 pixel count, followed by ten equal byte planes. The planes store a 24-bit index gap, a traffic threshold and two RGB differences from the clean plates. Red and blue are stored relative to green, modulo 256. The player decodes the current and next packets and draws only changed pixels over the cached light field.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). See [source credits](../source/Sources%20and%20credits.md).
