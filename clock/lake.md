# Lake Ontario

Open **Water** in the 3D viewer and choose **View shoreline** for a close look at the quays. The camera, date and sky stay independent of the two lake controls. **Reset water** restores **Season & wind** and **Weather**.

[Compare twelve water studies](../preview/Toronto-water.jpg) · [All weather presets by day](../preview/Toronto-weather-day.jpg) · [All presets by night](../preview/Toronto-weather-night.jpg)

## What to try

| Scene | Look for |
| --- | --- |
| Clear skies at sunset | Try 20:35 on June 12 and turn west toward the setting sun. Amber glints follow the moving wave crests. Overcast skies bring back blue water. |
| A clear night | Lamps and windows cast broken paths across the water. Follow a moving ferry to see the reflection of its cabin lights below the hull. |
| Gusty wind or Thunderstorm | Whitecaps on open water and a strip of foam moving along the bank. The enclosed slips stay calmer. |
| Lake fog, then Low cloud | Fog hides the shoreline first. In low cloud, look for the observation deck disappearing above the city. |
| Rain, then Hail | Expanding rings in rain. Hail creates brighter impacts, a second ring and fewer, larger splashes. |
| Freezing rain | Droplets still fall as liquid. A blue glaze appears on roofs while water moves between small ice patches. |
| Low, then High water | Damp gravel appears at the lower edge. Higher water covers the strip and reaches further up the bank. The surveyed piers stay visible. |
| Drifting ice, then Frozen harbour | Wind moves the floes and smaller fragments past the fixed ice along the shore. A solid sheet shows fine cracks and windblown snow. Liquid ripples stop. |

## Explore the monthly record

Open **Water** and pick a bar to see the quays at noon on the 15th of that month. The selected year follows the Toronto date. **Low · Dec 2012** and **High · Jun 2019** show the same camera under clear skies over open water. Their lake-wide means are 74.28 m and 75.91 m. The local scene does not reconstruct historic weather or exact flood limits.

The [Great Lakes Coordinating Committee’s lake-wide monthly series, v2025](https://doi.org/10.5281/zenodo.21908489), is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The committee coordinates estimates from Environment and Climate Change Canada and the US Army Corps of Engineers across six gauges. The [snapshot](data/lake.json) uses metres relative to the International Great Lakes Datum of 1985. It retains the monthly record for the selectable years through 2025 and the previous year for interpolation. Later dates use the average for each calendar month from 1991 through 2020.

To reproduce this subset, obtain the Lake Ontario CSV from the linked dataset and run `python3 clock/levels.py /path/to/Monthly_mean_water_levels_Lake_Ontario_1918-2025.csv` before rebuilding the player. The importer validates complete years and rounds the seasonal averages to millimetres.

## Why lake level and ice have separate controls

Solar and lunar tides on the Great Lakes are small. Even spring tides measure less than five centimetres. Wind and changes in atmospheric pressure can produce much larger local changes. Lake Ontario often reaches its seasonal high in May or June. See [NOAA on Great Lakes tides](https://oceanservice.noaa.gov/facts/gltides.html) and [Environment and Climate Change Canada on seasonal peaks](https://www.canada.ca/en/environment-climate-change/services/water-overview/quantity/great-lakes-levels-related-data/levelnews-great-lakes-st-lawrence/july-2025.html).

**Season & wind** interpolates the published monthly values and adds a short-term rise for wind blowing toward Toronto's waterfront or a fall for wind blowing offshore. **Toronto now** uses the weather estimate's wind speed, gusts and bearing. A brief rain shower adds impact rings immediately. The slower seasonal cycle continues.

Lake Ontario's deep water usually stays open through much of winter. Ice tends to form first in sheltered waters. See the [Canadian Ice Service climate normals](https://www.canada.ca/en/environment-climate-change/services/ice-forecasts-observations/latest-conditions/climatology/ice-climate-normals/great-lakes.html) and the [Canadian Coast Guard description of Lake Ontario](https://www.canada.ca/en/canadian-coast-guard/corporate/publications/ice-navigation-in-canadian-waters/chapter-3-ice-climatology-environmental-conditions.html).

**Weather** uses winter presets, snow cover and a cold-weather cue from the live air temperature for patches of sheltered ice. Hail alone leaves the water open. **Frozen harbour** is a deliberate winter study. All lake levels, waves and ice are illustrative. The player has no live gauge, depth survey, lake temperature or ice observations.

Rain, snow and hail follow the same wind direction as the waves. Their sizes and speeds are exaggerated so each kind of precipitation stays legible in a citywide view. The visual differences draw on the National Weather Service descriptions of [precipitation types](https://www.weather.gov/jan/precipitation_types_and_details), [freezing rain](https://www.weather.gov/iwx/sleetvsfreezingrain) and [wind-driven fog](https://www.weather.gov/safety/fog-advection).

## Rendering notes

- [lake.js](lake.js) converts the existing weather profile to a downwind unit vector in east and south coordinates, roughness, a relative water level and an ice amount. The model's reference level is 74.84 m, the mean of the twelve seasonal values rounded to centimetres. Manual levels are −0.55, 0 and +0.65 metres relative to it. The renderer limits automatic changes to this range to keep the modelled quays usable. The chart keeps the original lake-wide values.
- [orbit_export.py](../source/toronto-railway-lands/orbit_export.py) bakes a signed distance field from the mapped coastline. The green byte of the shore texture minus 127.5 gives metres from the edge, positive in the water. Piers have their own mask so falling water exposes gravel along the banks without surrounding each dock with dry land. [orbit.glsl](orbit.glsl) exaggerates horizontal shoreline movement sixfold so the changing edge reads at city scale.
- [lake.glsl](lake.glsl) evaluates crossing waves in world coordinates. It uses their slopes to distort a mirrored view of the same geometry. A separate light pass projects paths from the original waterfront emitters into that mirror. Shore distance, wind, precipitation and ice determine how much of the reflection survives.
- Run `node --test clock/lake.test.cjs` from the repository root for the level, weather, wind and seasonal checks. The standard [clock build](README.md) includes the water renderer.
