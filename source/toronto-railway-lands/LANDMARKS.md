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
| **CIBC Square** | The offset crowns at 81 and 141 Bay sit on opposite sides of the railway. The stepped folds catch daylight. At night, one [cool blue-white stroke](../../clock/lights.md#downtown) follows each fold across the stepped glass. The offices dim separately. [WilkinsonEyre](https://wilkinsoneyre.com/projects/cibc-square-toronto-1) describes a ten-storey repetition and [GVA Lighting](https://gvalighting.com/portfolio-items/cibc-square-toronto-on-canada/) describes twelve-storey diamonds. The illustration keeps a consistent 48 m repeat on the two models. |
| **Concord Canada House** | Two perpendicular residential towers carry a shared leaf across alternating white and grey balcony panels. Compare the [motif during installation](https://urbantoronto.ca/news/2024/05/concord-canada-house-showcases-its-maple-leaf-motif.56134) with [later exterior photos](https://urbantoronto.ca/news/2025/06/final-exterior-touches-underway-concord-canada-house.58772). Orbit to see the design separate and come together. |
| **SkyTower** | A faceted, stepped volume with metal fins and a recessed mechanical roof follows [Hariri Pontarini’s twelve-sided design](https://www.hariripontarini.com/projects/skytower). Its 352 m peak shows the intended finished tower. The rendering does not track construction. |

## The six-tower review

Start at the [wide harbour view](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=100,53,161,13,33,1922). The four red marks in the review cover six towers. Coordinates below are the model origins in metres east and south of the CN Tower. Each link uses the same clear evening at 19:10 Toronto time on December 13, 2026. Hide event boards to compare the buildings.

| View | Origin (east, south) | Check during a slow turn |
| --- | --- | --- |
| [CN Tower](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=0,0,260,13,28,1022) | (0, 0) | The three arms taper around the [independently lit lift channels](../../clock/lights.md#cn-tower). Keep the warm windows, bright ring, SkyPod and spire distinct. |
| [Concord Canada House](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=-431,152,133,20,31,448) | West (−451, 171) and east (−409, 133) | The violet and blue caps stay separate above small groups of lit rooms. |
| [CIBC Square](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=747,-256,142,10,32,574) | 141 Bay (732, −331) and 81 Bay (762, −171) | Each tower has a split roof. The frame crosses the darker glass just once. |
| [SkyTower](http://127.0.0.1:8053/#harbour?at=2026-12-14T00:10Z&pose=982,-85,185,24,32,630) | (982, −85) | Four narrowing sections hold their shape. Rooms stay in small groups below a recessed crown. |

The [building art manifesto](../../AGENTS.md#building-art-manifesto) uses [Harbour Square](HARBOUR-SQUARE.md) as its reference. Use Waterclub, Rogers Centre and Scotiabank Arena as checks for accidental changes to nearby lighting. Keep the yellow observations at TD Terrace and the ÏCE towers for separate reviews.

## How the models work

[The exporter](orbit_landmarks.py) uses the [survey’s coordinate system and building reservations](ORBIT-MAP.md). City blocks 458176 and 461026 keep their original sites. Only the small 30 m wedge within the Gooderham block is replaced. The taller buildings retain their low podiums. Local window groupings, vent positions, setbacks and colours are artistic estimates. No photograph or map image is embedded in the geometry.

The extra faces share the regular colour atlases, shadows, weather and reflection passes. Four faces use mesh role 16 and a shared dial texture. The [renderer](../../clock/orbit.js) computes hour and minute directions from the selected civil hour, and the [fragment shader](../../clock/orbit.glsl) draws hands in each dial’s local coordinates. SkyTower’s roof and outer wall follow the same stepped outline. The two pairs and SkyTower use 2 m cells. The [tower stack](orbit_tower.py) preserves 320 layers over 553.33 m to retain the mast, pod and taper. Lift spacing, the entrance and local light spill are illustrations.

From the repository root, run the geometry and clock checks with the [renderer dependencies](../README.md) and Node installed.

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_landmarks.py
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_sprite_stack.py
node --test clock/landmarks.test.cjs
```
