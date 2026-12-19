# Toronto in orbit

The rotating view and the original portfolio camera share the Toronto Railway Lands scene. The orbit exporter reads the day and night voxel volumes, merges adjacent faces into rectangles, and keeps a texel from each exposed voxel for each lighting condition. Tall structures occlude one another as the camera turns. See [survey sources and credits](../source/Sources%20and%20credits.md) and [map corrections](../source/toronto-railway-lands/ORBIT-MAP.md) for the City of Toronto and OpenStreetMap data.

Survey coordinates are metres east, south and up from the CN Tower. The player uses a 4,096 m square crop of the ground survey. Its one-metre textures contain the surveyed roads, parks, shoreline and static illumination. The water map stores land (0), piers (64) and water (255) in red, distance from the shore in green and planting in blue. Subtracting 127.5 from the green byte gives metres, positive on the water side. Pier pixels stay dry across the full illustrated lake-level range. See [water and weather](lake.md).

## Streets and architecture

The [landmark models](../source/toronto-railway-lands/LANDMARKS.md) add a working four-sided clock, the City Hall crescents, the Gooderham building and glass buildings on both sides of the railway. The [station and artwork guide](../source/toronto-railway-lands/UNION.md) includes source photographs and coordinates. The train view can hide the shed to expose the platforms.

Curve length, corner speed and release timing at signals control gaps between cars. Event traffic gets a fixed weight for each trip. A car approaching the ballpark stays visible when it crosses a city block. Through traffic on the Gardiner gets 42% of the local boost. In 3D, the road timer integrates a weather multiplier, while trains, boats and the tower use separate clocks. This is a visual model of traffic. There is no live road feed.

Find **Harbour Square · Towers** in Places to see the [four stepped waterfront towers](../source/toronto-railway-lands/HARBOUR-SQUARE.md). Their terraces, walls and grouped room lights share the same two-metre grid.

The [skyline guide](../source/toronto-railway-lands/LANDMARKS.md#the-six-tower-review) locates the six towers that use the same building art direction. Check them in the clear evening light before trying storms or snow.

## Night landmarks

[See the Bay Street crossings](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=747,-256,142,10,32,574&boards=off) on the local player. Add `&boards=off` to a dated scene link to keep the floating scoreboard clear of the model. Choosing an event or enabling **Show scoreboards** brings it back. This option does not change the saved preferences.

In **Places**, search for **TD**, **BMO**, **Gardiner**, **Toronto sign** or **Canada Life**. Each result has its own close view. Turn the camera to see the sign from the street or above the roof. To keep the camera while changing the illumination, choose **Current view** in **Lights**.

The [TD shield and spire](https://stories.td.com/ca/en/article/new-td-sign-161-bay) at 161 Bay and the [BMO signs](https://newsroom.bmo.com/2005-09-08-Photos-and-Video-B-Roll-Available-to-Media-for-File-Update-as-BMO-Completes-Re-branding-Atop-First-Canadian-Place) on First Canadian Place have four faces each. The two long faces of the [Gardiner pylon](https://snadisplays.com/projects/rogers-centre-gardiner-pylon/) carry a pixel illustration of the Blue Jays name. At Nathan Phillips Square the [TORONTO sign](https://www.toronto.ca/city-government/awards-tributes/tributes/toronto-sign/) casts seven coloured trails on the water. The pool takes on the appearance of a rink from November to March. The date range, pixels, colours and angles are illustrative.

The [Canada Life weather beacon](https://www.canadalife.com/content/dam/canadalife/documents/corporate/news-and-higlights/news/2019/en/iconic-canada-life-weather-beacon-gets-major-upgrade.pdf#page=1) uses a forecast in Toronto. The illustrated beacon follows the weather selected in the player. Clear skies give steady green, cloud gives steady red, rain gives flashing red and snow gives flashing white. The vertical lights show a temperature trend only after two recent readings differ by at least 0.5 °C. Pausing leaves a steady light.

[landmarks.js](landmarks.js) adds the signs to the 3D scene. During decoding it makes room for the two spires in the existing extrusions and moves the trees and lamp off the pool. The original mesh on disk stays intact. The signs share the city's depth, shadow and reflection passes. The diffuse halos do not write depth.

## Smoothing the orbit

Under **? → 3D rendering**, **Smooth** renders a two-by-two grid of samples for each output pixel. Resolving the colours after the palette lookup reduces shimmer on narrow windows, signs and rooftop edges. The renderer targets up to 60 frames per second during an orbit or camera flight. It caps the output at 1,920 pixels per side and 2,073,600 pixels total. **Standard** draws one sample per pixel at the original cadence, which lowers GPU use. The Classic camera keeps its own renderer.

## The stadium roof

The stadium's four pieces use the same opening sequence as the portfolio view. Two barrel vaults slide north along parallel tracks. The south cap turns 180° via the west side and parks above the fixed north cap. Closing reverses the sequence. A retracting apron along the arch seals the front edge when closed. The model uses rigid geometry for the leaves, and the vertices along each edge share the same rounded coordinates to avoid slivers of daylight as the camera turns.

The orbit centres the bowl and roof together at `anchors.stadium`, shifted 13 m along the stadium's local axis from the centre of the survey bounding box. This keeps the north wall clear of trains approaching Union Station. The portfolio camera retains its original registration.

## Boats and services

The [City's route guide](https://www.toronto.ca/explore-enjoy/toronto-island-ferries/ferry-routes-schedules/) describes three services from Jack Layton Ferry Terminal. The animation approximates mid-April to mid-October as April 15 through October 15. Centre Island and Hanlan's Point run during this period. Ward's Island runs all year. The Centre and Ward's landings fall just outside the player crop. Their full courses fit inside the original survey, so boats can leave the frame naturally.

The airport shuttle crosses the Western Gap in about 90 seconds. The model places its boarding ramps [121 m apart](https://www.billybishopairport.com/to-from/ferry/). The hull lengths are based on the [Sam McBride](https://www.tsb.gc.ca/eng/rapports-reports/marine/2022/m22c0231/m22c0231.html) and the [Marilyn Bell I](https://canalmarine.com/vessels/marilyn-bell-i/). The miniature boats, landings and courses are simplified. The twelve-minute loop compresses island travel and wait times. It shows illustrative traffic independent of live vessel positions and scheduled departures.

Every ferry decelerates at both landings. The hull holds its heading as the propeller wake switches ends. Three sailboats follow separate circuits in the warmer months. Wind tilts their hulls and severe weather hides them. Moving craft and their wakes disappear under drifting or continuous ice. The boats moored beside surveyed piers remain visible. The exporter checks the swept hulls against the full water and pier masks and tests for conflicts between moving vessels.

## Rebuild the scene

The packaged player already includes the geometry. Regenerating the scene uses Python with NumPy and Pillow, plus a C++17 compiler available as `c++`. Run these commands from the repository root.

```sh
python3 source/toronto-railway-lands/orbit_export.py --night-palette clock/data/orbit-night.png
node --test clock/harbour.test.cjs
python3 clock/build.py
```

The first command uses temporary day and night bakes and writes the `orbit*` assets and `streets.json` in `clock/data`. Use `--output DIRECTORY` for a comparison build. A directory with the matching `day/` and `night/` bakes created by `orbit_export.prepare` can be reused with `--ready DIRECTORY`.

The exporter reuses the packaged night palette by default to keep nearby windows stable. Use `--night-palette PATH` to match a different indexed image. Use `--fresh-night-palette` for a deliberate city-wide change. A checkout without a packaged palette automatically builds one. The optional `--district-study` export uses the separate, more detailed districts in place of the Harbour Square pass. Give it its own `--output` directory. Only a study export includes the extra facade data and enables the accompanying sign collection.

## Asset layout

`orbit.json` describes one gzip stream, `orbit.gz`. The first `quads × 28` bytes contain little-endian records. The vertex shader expands each record into four corners.

| Offset | Type | Contents |
| --- | --- | --- |
| 0 | 3 signed 16-bit integers | Origin in eighths of a metre |
| 6 | 3 signed 16-bit integers | U edge in the same units |
| 12 | 3 signed 16-bit integers | V edge in the same units |
| 18 | 2 unsigned 16-bit integers | Patch width and height in texels |
| 22 | 1 unsigned 16-bit integer | Model role or actor column plus 32 |
| 24 | 1 unsigned 32-bit integer | First texel in the day and night atlases |

The two face atlases are 4,096 texels wide. A patch may cross a row boundary. Static buildings and the roof occupy the first `shadowCount` records. The mirror pass extends to `reflectionCount` so boats reflect without leaving stale shadows on the lake.

[build.py](build.py) keeps the palette indices of the ground, unlit ground and night faces as single-channel images. The GPU loads each into an R8 texture and resolves RGB through the matching row of a shared 256-column palette. This preserves the exported colours and saves about 117 MiB of texture storage at the current atlas sizes.

Role 8 separates Union Station's train shed from the main building so the train view can reveal the platforms. Role 9 selects the [arena LED signs](lights.md). Starting at `railLightStart`, one light patch per carriage shares the same pose as the train. The red channel encodes the pattern of carriage windows, green the cab beam and blue the reverse beam. After sunset the renderer adds these patches over the ballast. Bridges, structures and vehicles in front of the tracks occlude their light.

Role 3 is the [CN Tower](lights.md#cn-tower). Its 320 layers keep the original artwork’s finer pitch. The shaft glass selects the lift channels. Roles 25 and 26 carry grouped residential and office windows. Their light follows occupancy for the selected hour. The facade already contains the bays and trim, so the shader skips the generic window grid and crown effects for these roles.

The remaining bytes hold `samples × actors` poses in row-major order. Each pose has four signed 16-bit integers covering east, south, heading and flags. Position is in eighths of a metre. Heading maps ±32767 to ±π radians. Roads use a one-minute motion loop, [trains](rail.md) follow distance along the track, and boats use `marinePeriod` seconds beginning at column `marineFirst`. For boats the low eight flag bits control wake length. Bits 8, 10 and 11 indicate reverse, seasonal service and sailboat. Each wake shares its hull's column with the high bit of the quad role set.

For roads, the low eight bits of a pose's flags hold its traffic threshold. Bit 8 lights the brakes, bit 9 hides a track between trips, bit 10 identifies local game routes and bit 11 identifies Gardiner through traffic. [Traffic tests](../source/toronto-railway-lands/test_orbit_traffic.py) compare the first and last poses and interpolate the same heading vectors as the vertex shader. They check all route grades, even those hidden by the usual time-of-day settings.
