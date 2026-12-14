# Harbour Square

The reference is **04 Sprite stack** with **Group the windows** on. In the wide harbour view, find the two angled wings in the foreground to the right of the red CN Tower, beside York Slip. Search Places for **Harbour Square · Towers**. The street has its own entry, **Harbour Square**.

## What gives this block its scale

The rooflines and gaps between the four towers do most of the work. The 2 m steps continue through the lobby recesses, planted terraces and roof equipment. The taller buildings rise to 56 and 57 layers including their mechanical housings. At night the long wings stay dark between small groups of warm and cool rooms. The light locations come from the floor and position of each room, so the same rooms stay lit during rotation.

[The generator](orbit_harbour_square.py) replaces only the 3D volumes for survey parcels 461290 and 461291. The original roof grid still participates in the equipment placement sequence to preserve neighbouring rooftops. The two parcels reserve their own surfaces so the old housings cannot float above the new gardens. The garden at the lower level sits at 10 m and the terrace between the long wings at 22 m. Tower folds, lobby setbacks, planting and equipment positions are approximations on the grid.

The comparison uses the existing city palette and lighting. The street lamps, vehicle paths, waterfront, other buildings and fixed Classic artwork keep their earlier appearance. The prototype intentionally leaves other districts for separate reviews.

## Reference views

Open the player and append one of these fragments. For a clear view, turn off **Show scoreboards** under Events and enter full screen.

| View | Scene |
| --- | --- |
| Wide harbour at 19:10 EST | `#harbour?at=2026-12-14T00:10Z&pose=100,53,161,13,33,1922` |
| Grouped windows | `#harbour?at=2026-12-14T00:10Z&pose=712,291,61,23,42,436` |
| Gardens at 13:00 EST | `#harbour?at=2026-12-13T18:00Z&pose=712,291,61,23,42,436` |
| West face | `#harbour?at=2026-12-14T00:10Z&pose=719,286,56,117,37,428` |
| Reverse angle | `#harbour?at=2026-12-13T18:00Z&pose=714,286,53,199,50,442` |
| Portrait coast | `#harbour?at=2026-12-14T00:10Z&pose=683,270,109,13,33,1946` |
| Portrait detail | `#harbour?at=2026-12-14T00:10Z&pose=715,288,60,23,42,941` |

## Rebuild

From the repository root, use the [orbit build environment](../../clock/orbit.md). The supplied atlas includes the block. For a fresh city export, use the existing indexed night image as the palette reference. Recomputing the palette from scratch can shift the colours of unrelated buildings.

```sh
python3 source/toronto-railway-lands/orbit_export.py --night-palette clock/data/orbit-night.png --output ../harbour-check
python3 -m unittest discover -s source/toronto-railway-lands -p 'test_orbit*.py'
node --test --test-concurrency=1 clock/*.cjs
python3 clock/build.py
```

The export command writes a separate comparison folder. The build command reads the packaged inputs in `clock/data`. A matching pair of day and night district bakes can be supplied via `--ready` to skip the first stage of export.

## Model references

The footprint starts from the [project survey](ORBIT-MAP.md). Additional visual references for the stepped model were the [Waterfront Toronto site plan](https://www.waterfrontoronto.ca/sites/default/files/documents/jlft-handouts-1-27-2016-final-1.pdf#page=3), the [City's garden photographs](https://www.toronto.ca/wp-content/uploads/2018/01/8dfc-CityPlanning_Union-Station-HCD.pdf#page=47), [Number One York Quay](https://harboursquarecondo.com/77-99harboursquare.php) and [Harbourside](https://harboursquarecondo.com/55-65harboursquare.php). The simplified materials and occupancy patterns are original artwork.
