# Toronto solar clock

[Open the owner-only browser player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site). It runs directly in the browser after ChatGPT sign-in. Drag the timeline and open **Clear skies** to set the weather. The animation in the experimental branch README links to this private preview.

## Offline player

Run `python3 clock/build.py` from the repository root. Open `clock/Toronto.html` in a browser with WebGL 2 and gzip DecompressionStream support. It runs from disk without a server, account or location permission. The clock and all 18 presets work offline. Only **Toronto now** requests weather data. The standalone file is about 77 MiB because it contains the full minute of motion. The build uses only the Python standard library.

[Watch the 40-second game-day preview](../preview/Toronto-game-day.mp4). It compresses June 12, 2026 and slows down for the moving roof, dawn and dusk. The player uses the same timeline. Both show the artwork alone. Keep the Student Market window and its link on a separate layer.

## Explore the scene

- **Live** follows the current instant in Toronto, even on a computer set to another time zone. Lighting updates every ten seconds. Returning to the tab rechecks the clock and skips missed time. The sprite clock pauses while hidden.
- Pick a date, drag the time slider, or jump to sunrise or sunset. A manual selection stays put until you choose another mode or reload. The slider spans the actual 23, 24 or 25 hours of that Toronto day. Changing dates selects the first occurrence of a repeated time and advances a missing time to 03:00.
- Open **Bookmarks** and choose **Save this scene** to keep the Toronto date, minute and weather preset in this browser. Choose a saved entry to return to it or **Remove** to delete it. Live conditions save as the nearest preset. Reopening a scene stops any tour and leaves the weather feed off. Bookmarks are local to the browser and player address.
- **Play 24 hours** speeds through the selected day in 96 seconds. **Watch dusk** takes 26 seconds to cover the 110 minutes around sunset. **Game day** goes to the June preview. Each stops at its final time.
- **Roof replay** cycles the roof in 15 seconds and restores the previous time selection or live clock. Choose **Clear skies** to enable replay when the weather has closed the dome.
- Reduced motion starts with parked sprites and still weather. Time and light still update. Tours and replays require an explicit action. The motion button controls the trains, road traffic, tower and weather animation. A browser without WebGL 2 gets a simple still blend. If motion decoding fails, the lit city remains visible.

## Toronto weather

[Watch all 18 presets in 54 seconds](../preview/Toronto-weather.mp4). Open the **Clear skies** menu to try any of them at the selected time. The clock and moving sprites keep their place when you change the weather.

- Passing clouds shade the streets. Lake fog settles between the towers, while low cloud hides their upper floors. Summer haze warms the distance. Gusts sweep leaves along the ground.
- Drizzle, rain and downpours change the length and density of the streaks. Wet streets pick up the moving headlights. Thunderstorms add a slow glow in the clouds. Hail mixes bright pellets with rain.
- Freezing rain catches the edges of roofs and tracks. Mixed precipitation leaves slush. Light snow, steady snow and snowstorms build from drifting flakes to windblown sheets. **Snow study** shows settled snow with no falling flakes.

Snow, rain and hail pass in front of or behind each visible surface, with a depth check at each pixel. The antenna uses a two-byte height so the full 553 m fits in the surface map. Snow collects on the observation deck ledges while moving cloud and storm haze pass across the tower and nearby buildings.

Choose **Toronto now** to return to the current clock and load a timestamped [Open-Meteo weather model estimate](https://open-meteo.com/en/docs) for 43.6426° N, 79.3871° W. The player uses weather codes, precipitation rates, cloud cover, visibility, wind and snow depth. These are visual interpretations. Low cloud and Snow study are manual presets. Moving the time slider, changing the date or starting a tour disconnects the feed and keeps the nearest preset. **Game day** starts with clear skies.

The player checks every 15 minutes while visible and retries after three minutes on failure. It labels the last good reading and discards it after 45 minutes. With no usable reading it shows a labelled clear preview. Selecting another weather preset cancels any pending request.

## Light and activity

The sun calculation uses the original survey origin at 43.64256515° N, 79.38712005° W. It evaluates solar declination and the equation of time in UTC, following the [NOAA solar calculator method](https://gml.noaa.gov/grad/solcalc/calcdetails.html). Sunrise and sunset use a geometric altitude of −0.833°. Buildings, clouds and local refraction can change when a visitor actually sees the sun.

The renderer removes the old fixed daytime ground shadow and keeps contact shading. It projects visible surface heights into the two-metre survey and samples toward the sun. Distant shadows fade between 265 and 410 metres. The original nighttime light and the fixed camera stay in place. Warm light concentrates on high surfaces in the evening. At dawn, haze lifts over the tracks and parks. The tower and its moving lights follow the city’s twilight curve. Street lamps and groups of office floors switch at different solar elevations. Tree colour and winter light vary smoothly by season.

Traffic follows Toronto civil time. Weekday rushes peak around 08:00 and 17:00. Weekends have a later, broader peak. The original one-minute signal, train, elevator and colour sequences stay synchronized. Stable queue slots fade in with traffic demand. Home games add an arrival wave and an exit wave near the stadium. Traffic and venue activity follow these patterns without live traffic or venue data.

## Rogers Centre

The [roof geometry reference](https://iibec.org/publication-post/reroofing-an-icon-is-a-moving-target-a-case-study-of-the-reroofing-of-the-rogers-centre/) describes a stationary north panel, a rotating southern section and two translating barrel vaults. The sprite model uses 96 poses with nested arches, individual rails, ribs, lamps and trusses. Each has a matching shadow footprint. The normal travel time in this illustration is 20 minutes. The [Blue Jays venue guide](https://www.mlb.com/bluejays/ballpark/information/guide) describes how actual decisions depend on conditions.

The **illustrative roof schedule** opens from 10:40 to 11:00 Toronto time in May through September, earlier if necessary to start at least 100 minutes before a home game. Closing begins 35 minutes after sunset or 195 minutes after the final scheduled start, whichever comes later, capped at 23:35. Doubleheaders share one opening. October through April stay closed, with event lighting and arrivals still active. The scene cannot confirm a real roof position or infer delays, concerts or postseason events.

Rain, hail, snow and Snow study close the dome. **Toronto now** also closes it below 4°C or with more than 5 mm of snow on the ground. Reopening requires two suitable readings 15 to 30 minutes apart, at least an hour before sunset, within the usual schedule. A lost connection keeps a weather closure in place. Manual presets let you rehearse the change immediately. Weather-triggered travel is compressed to 2.8 seconds for presets and eight seconds for the feed.

The snapshot taken December 12, 2026 uses MLB regular-season [2026](https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&season=2026&gameTypes=R&hydrate=venue) and [2027](https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&season=2027&gameTypes=R&hydrate=venue) starts, filtered to Blue Jays home games at Rogers Centre. There are 81 and 80 starts respectively. The August 19, 2027 home game is at another venue. Other years use seasonal hours alone. Run `python3 clock/schedule.py 2026 2027` to replace the snapshot with currently published times, then rebuild the player. The refresh requires internet access and the Toronto time zone database.

## Rebuild and check

- `python3 clock/build.py --web PATH` creates a static player in a dedicated output directory. Serve the directory over HTTP with access restricted to the owner. The browser loads the city first, then requests five-second motion packets as needed and retains the compressed bytes in memory for repeat playback. The browser preview is a snapshot. Rebuild and republish it after changing the renderer or data.
- `node --test clock/*.cjs` checks solar timing, DST, traffic, the stadium schedule, weather handling and all 960 motion frames.
- `python3 source/toronto-railway-lands/solar_bake.py` rebuilds the plates, surface and height maps, roof atlases and motion packets from the voxel source. Use the [renderer dependencies](../source/README.md). Allow several minutes and a few GB of scratch space. Pass `--output PATH` to compare a new render separately. Refresh the schedule independently.
- The hero runs at 2320 × 1316 and 16 fps. Each of twelve five-second gzip packets holds 80 frames. Each frame starts with a little-endian uint32 pixel count, followed by ten equal byte planes. The planes store a 24-bit index gap, a traffic threshold and two RGB differences from the clean plates. Red and blue are stored relative to green, modulo 256. The player decodes the current and next packets and draws only changed pixels over the cached light field.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). See [source credits](../source/Sources%20and%20credits.md).
