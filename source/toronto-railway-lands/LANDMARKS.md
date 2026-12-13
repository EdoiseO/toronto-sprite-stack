# Landmark architecture

Open **Places** in the 3D player and search for a building below. Drag the time slider to compare the morning and night faces. **Lights → Current view** keeps the camera in place during a lighting change.

## From Nathan Phillips Square to Front Street

| Search | What to look for |
| --- | --- |
| **Toronto City Hall** | The west and east crescents face inward toward the council chamber. A ribbed concrete exterior gives way to glass on the inside. The stepped saucer sits above a planted public podium. The [City’s tour](https://www.toronto.ca/services-payments/venues-facilities-bookings/booking-city-facilities/city-hall/tours-points-of-interest/), [heritage study](https://www.toronto.ca/wp-content/uploads/2025/12/8bde-planning-study-university-avenue-cultural-heritage-landscape-study-volume-a.pdf#page=56) and [green roof guide](https://www.toronto.ca/services-payments/venues-facilities-bookings/booking-city-facilities/city-hall/podium-green-roof/) informed the model. Follow the plaza south to the [Toronto sign and reflecting pool](../../clock/orbit.md#night-landmarks). |
| **Old City Hall** | Look for the clock tower slightly west of the entry. It rises from a sandstone courtyard block with arched windows, steep roofs and corner turrets. The [City’s audio tour](https://www.toronto.ca/explore-enjoy/festivals-events/old-city-hall-events/audio-tour/) gives a dial diameter of 20 feet and a tower height of 285 feet including the spire. The model uses a 6.1 m dial and an 88 m peak on the City grid. The illuminated hands on all four sides follow Toronto civil time, including daylight saving changes and saved scenes. |
| **Gooderham** or **Flatiron** | The [Canadian Register of Historic Places](https://www.historicplaces.ca/en/rep-reg/place-lieu.aspx?id=8311) identifies the wedge-shaped parcel, red brick, side dormers and conical east tower. The half-metre model also has an exterior stair and small finial. The west wall is plain. |

## Along the tracks and waterfront

| Search | What to look for |
| --- | --- |
| **CIBC Square** | The offset crowns at 81 and 141 Bay sit on opposite sides of the railway. Diamond folds catch light by day, then the existing [grazing lights](../../clock/lights.md#downtown) follow the seams. [WilkinsonEyre](https://wilkinsoneyre.com/projects/cibc-square-toronto-1) describes a ten-storey repetition and [GVA Lighting](https://gvalighting.com/portfolio-items/cibc-square-toronto-on-canada/) describes twelve-storey diamonds. The illustration keeps a consistent 48 m repeat on the two models. |
| **Concord Canada House** | Two perpendicular residential towers carry a shared leaf across alternating white and grey balcony panels. Compare the [motif during installation](https://urbantoronto.ca/news/2024/05/concord-canada-house-showcases-its-maple-leaf-motif.56134) with [later exterior photos](https://urbantoronto.ca/news/2025/06/final-exterior-touches-underway-concord-canada-house.58772). Orbit to see the design separate and come together. |
| **SkyTower** | A faceted, stepped volume with metal fins and a recessed mechanical roof follows [Hariri Pontarini’s twelve-sided design](https://www.hariripontarini.com/projects/skytower). Its 352 m peak shows the intended finished tower. The rendering does not track construction. |

## How the models work

[The exporter](orbit_landmarks.py) uses the [survey’s coordinate system and building reservations](ORBIT-MAP.md). City blocks 458176 and 461026 keep their original sites. Only the small 30 m wedge within the Gooderham block is replaced. The taller buildings retain their low podiums. Local window groupings, vent positions, setbacks and colours are artistic estimates. No photograph or map image is embedded in the geometry.

The extra faces share the regular colour atlases, shadows, weather and reflection passes. Four faces use mesh role 16 and a shared dial texture. The [renderer](../../clock/orbit.js) computes hour and minute directions from the selected civil hour, and the [fragment shader](../../clock/orbit.glsl) draws hands in each dial’s local coordinates. The twelve-sided SkyTower roof uses 15 parallelograms with shared edges to fit the packed quad format.

From the repository root, run the geometry and clock checks with the [renderer dependencies](../README.md) and Node installed.

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_landmarks.py
node --test clock/landmarks.test.cjs
```
