# Toronto Railway Lands · Student Market

The [3D clock](../clock/README.md) builds a separate mesh from the day and night volumes. See the [export and asset layout](../clock/orbit.md) for rebuild instructions and the [survey audit](toronto-railway-lands/ORBIT-MAP.md) for roof, building, street and railway changes. The instructions below cover the original fixed-camera assets.

The portfolio edition renders the city's central and outer buildings on the same two-metre grid. Every roof is sampled from the included building survey. All high-rises share the same floor spacing, including Scotia Plaza and the two Bay Adelaide towers. The detailed CN Tower, stadium, trains and vehicles retain their own sprite scales.

## Midnight shadows

Roofs and walls use the same moon direction. The model looks toward the moon from the height of each surface to find taller obstructions. Short terraces and roof edges cast shadows onto neighbouring buildings. The façades also darken where other buildings block their view of the sky.

The renderer applies these shadows after placing the windows and rooftop materials. Lit windows, signal lamps and the CN Tower and stadium lighting retain their own colours. The daylight assets are unchanged.

## Render the city

Keep both source folders together. Use Python 3.12 with NumPy and Pillow, a C++17 compiler and FFmpeg with libx264 and libx264rgb. Start in the folder containing this README.

```sh
python3 toronto-railway-lands/city_motion.py --daylight --output wide
```

Use a new output directory for each pass. The command makes daylight and midnight PNGs, a motion preview and a GIF for the prototype. Use `--stills-only` for a quick check. Add `--full` for the complete 60-second, 24 fps camera clock. Add `--keep-master` for a lossless RGB Matroska master. Rebuild the scene from scratch on the first run. Older bakes still contain the four-metre outer blocks.

## Portfolio settings

The 3480 × 1974 camera is sampled down to 2320 × 1316. The stills, animation and poster share the same pose. The camera holds its original position from the 47-second mark. The prototype uses a 16.5-second loop at 16 fps with a short dissolve at its end. The train, street signals and elevators use the original clock. Signal timing and tree infill are illustrative.

Keep the marketplace browser separate from the city. On desktop the background fills 1160 × 658 and the 568 px browser starts at (296, 119.56). On mobile the background is cropped to 346 × 208 with transform `[[0.94358422,0,0.01221817],[0,1,0]]` and the 170 px browser starts at (88, 39.58).

## Edit the artwork

- `district_blocks.py` builds both survey regions with matching rooflines and alternating glass and wall bands.
- `fourth_night.py` and `midnight_lighting.py` control the occupied floors and tints in the office towers.
- `city_shadows.py` controls the moon direction, cast shadows and skylight. The `KEY` vector is measured in world coordinates.
- `city_windows.py` adds window bays and mechanical details to the northern streets.
- `city_parks.py` shares tree placements between the two lighting states. The night version includes light from the park paths.
- `city_motion.py` controls sampling and export. The fixed camera reuses the depth and lighting of static buildings to keep the animation render smaller.

Map attribution and credits are included in Sources and credits.md.

## CN Tower and earlier motion studies

This editable copy includes the observation deck, moving elevators, stadium roof, moonlit buildings, trains and stop-and-go traffic. The tower changes apply to the fourth midnight edition. Daylight retains the original model.

## Render the tower comparison

Extract the archive and keep both scene folders together. With Python 3.12, NumPy, Pillow, a C++17 compiler and FFmpeg with libx264 on your path, run the following inside the extracted folder.

```sh
python3 toronto-railway-lands/tower_proof.py --workers 4
```

The two stills and 20-second comparison appear in `toronto-railway-lands/tower-proof`. Use `--stills-only` for the close-up and the full scene, or `--output` to choose a folder. The camera and clock match on both sides. The right side uses the updated model. Watch the amber and blue cabins pass at 10 seconds.

### Change the tower

- In `tower_detail.py`, `_pod` draws the curved panel work, two floors of glass, roof rail and lights. The original light show in `tower_lighting.py` drives the rim, shaft and antenna.
- In the same file, `_shaft` builds three pairs of tracks. `at` places the cabins at a given time in the scene. Each pair travels in opposite directions. The pairs start at different times.
- The illustrative one-minute loop uses a 26-second trip and a four-second stop at each end. `TRAVEL` sets the trip length in seconds, `RAMP` controls acceleration and braking, and `LOW` and `HIGH` set the landings. Keep the trip shorter than half the loop and the ramp shorter than half the trip.
- `district_scene.Scene` automatically uses the detailed tower when loading the fourth midnight edition. Set `scene.tower_detail = None` to use the earlier tower on that instance. The original daylight and base models remain in `tower.py`.

## Render the district film

```sh
python3 toronto-railway-lands/midnight_motion.py --workers 4
```

The renderer creates a new scene bake in a temporary directory and writes the skyline still and 18-second film to `toronto-railway-lands/motion-proof`. Use `--output` to choose a different folder. The film has three fixed camera views at 30 fps. It opens on the skyline, cuts to GO and VIA trains passing at 5 seconds, and cuts to the Gardiner queue at 12 seconds. The edit samples different moments from the scene's repeating minute.

## Edit the scene

- In `fourth_night.py`, `_moonlight` controls roof light, face shading and warm windows. The stadium and CN Tower keep their own lighting.
- In `night_traffic.py`, `FOLLOWERS` controls surface traffic. The lane settings in `_eastbound` set how far each queue moves before it pauses. The busier traffic also appears in other full-district renders that use this copy.
- In `district_scene.py` and `night_lighting.py`, cars pass their brake state to the lamps and the light reflected on the elevated road.
- In `rail_lighting.py`, headlight beams catch the rails and carriage windows cast moving pools of warm light. The original train paths and timetable in `district_trains.py` are unchanged.
- In `midnight_motion.py`, `SHOTS` holds the camera positions and scene times. The street layouts and rail services are illustrative.

The original source notes and credits accompany this project. Contains information licensed under the Open Government Licence – Toronto. Additional geometry © OpenStreetMap contributors, ODbL. [Toronto licence](https://open.toronto.ca/open-data-licence/) · [OpenStreetMap licence](https://www.openstreetmap.org/copyright)
