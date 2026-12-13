# Trains at Union Station

Choose **Trains → Union Station**. Select an arrival or departure to follow a single train. **Watch** on the map chooses a nearby call. **Stop**, a drag or another camera ends the ride. Turn off **Show station cutaway** to watch the cars disappear beneath the train shed. Press **Train loop** for continuous traffic independent of the timetable.

Try **Sample day → Regional → Arrivals → 11:15 From Aldershot**. The 21-second ride approaches Union from the west under the bridges behind Rogers Centre. The clock shows the time being replayed. Return to **Live** to follow the current Toronto clock. Scrubbing to a particular minute holds the scheduled train there until you play a tour, follow another trip or return to Live.

## Bundled schedules

The snapshot was built December 13, 2026. An arrival and a departure count as two calls. The date picker spans the combined coverage. The panel lists any service missing on the selected day. Outside all three schedules a clearly marked illustrative loop takes over.

| Service | First day | Last day | Calls |
| --- | --- | --- | ---: |
| Regional | 2026-12-03 | 2027-01-01 | 7,472 |
| Airport | 2026-12-09 | 2027-06-07 | 28,498 |
| VIA Rail | 2026-11-02 | 2027-03-03 | 4,990 |

[Metrolinx's developer page](https://www.gotransit.com/en/partner-with-us/software-developers) provides the regional and airport schedules and their Access and Use Agreement. The import preserves the required legend in [union.json](data/union.json). The app displays it in the Union Station panel. [VIA Rail Canada's developer resources](https://www.viarail.ca/en/developer-resources) supply intercity schedules under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).

### Refresh the snapshot

Read the publisher terms on each developer page before fetching new copies. Save the three archives together as `GO-GTFS.zip`, `UP-GTFS.zip` and `viarail.zip`. From the repository root with Python 3.9 or later and a Toronto time zone database, run

```sh
python3 clock/trains.py /path/to/archives
python3 -m unittest discover -s clock
node --test clock/rail.test.cjs
python3 clock/build.py
```

The importer reads the current notice from the publisher, filters rail services and resolves service calendars, holiday exceptions and stop order. GTFS times can exceed 24 hours. Converting the service date to Toronto civil time before grouping calls preserves overnight journeys, daylight saving changes and multi-day VIA trips. The compressed output deduplicates matching daily timetables. The application does not need the raw archives.

When refreshing to a new service period, update the dated sample and its tests if the Aldershot arrival is no longer covered. The player otherwise falls back to the start of the regional timetable. Use `--output /path/to/check.json` to compare a new snapshot first.

### What moves

The cutaway exposes ten [platform centrelines](../source/toronto-railway-lands/ORBIT-MAP.md) with stair openings, edge strips and lamps. The 3D map tests check the swept paths of all 23 cars against the surrounding structures. Platform numbering and assignments can change during [Union Station construction](https://www.gotransit.com/en/the-future-and-go/union-station/construction-updates).

Four model tracks represent the west and east regional approaches, the airport connection and intercity trains. There are 23 coupled cars with cab lights and window reflections. Each car follows its own position and heading along the curve. Stop times drive an illustrated approach, dwell and departure. The model chooses one train per track, favouring the selected trip during a replay. Track assignments, speed, direction changes and platform occupancy are approximations. This is not a train-location service. Classic retains its original traffic reel.

## Optional delay estimates

The standalone HTML works without a key. To enable current regional and airport estimates, obtain a key through [Metrolinx Open Data](https://www.metrolinx.com/en/about-us/open-data). Set `METROLINX_API_KEY` in the local server environment and start `python3 clock/serve.py`. Open [the local player](http://127.0.0.1:8053/) and choose **Trains → Union Station → Check delays**. Never place the key in HTML, a client-side script, a committed file or a shared link.

The [Metrolinx API directory](https://api.openmetrolinx.com/OpenDataAPI/Help) lists the regional and airport GTFS TripUpdates endpoints. The local server contacts both only after a click, caches the result for 30 seconds and sends just Union stop events or cancellations to the player. A match requires a fresh feed, a matching trip ID and the correct arrival or departure. Cancelled and skipped Union calls are excluded from motion. Estimated calls retain their original scheduled times in the list. The display expires estimates after two minutes and keeps scheduled service if one feed fails. VIA stays on the published timetable. This integration has fixture coverage and requires a valid operator key for an end-to-end upstream check.
