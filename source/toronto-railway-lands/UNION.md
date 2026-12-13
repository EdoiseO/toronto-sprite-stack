# Union Station and the Bay Street art walk

Use **Places** in the 3D player to jump to **Union Station · Front Street**. From there, look down at the globe on the steps, rotate towards the station roof or switch to **Trains** to lift the shed. Each sculpture below also has a close view in **Places**.

## The station

[The City’s station history](https://www.toronto.ca/services-payments/venues-facilities-bookings/booking-city-facilities/union-station/history-of-union-station/) records 22 limestone columns. The [heritage assessment, plates 26–29](https://www.toronto.ca/wp-content/uploads/2024/03/953c-G.2-Heritage-Impact-Assessment-Union-Stationreduced.pdf#page=41) shows the portico and the three inscriptions. The [2025 Urban Design Awards photographs](https://www.toronto.ca/wp-content/uploads/2025/07/8eec-city-planning-tuda-2025-all-submission-part-2.pdf#page=11) show the contrast between the illuminated stone, the dark roof and the glazed entrances.

The model keeps the existing station registration and the Great Hall silhouette. Ten faces around each shaft give it a changing highlight when the camera turns. The entrance has recessed door pairs, arched windows, projecting capitals, a carved lettering texture, stepped paving and handrails. Separate daylight and night colours bring up the column edges after sunset. The four steel-framed covers on Front, Bay and York follow the [City’s moat drawings](https://www.toronto.ca/wp-content/uploads/2017/11/98f6-fact-sheet-union-station-moat-covers.pdf).

[Zeidler’s train-shed photographs](https://zeidler.com/projects/union-station-train-shed-revitalization/) show the new glazed atrium between the two surviving Bush roof sections. In the 3D view, you can see between the roof panels. The structural grid, louvres, trusses and lights disappear with the roof in the cutaway view. The platforms and station building stay in place.

## Five nearby works

The positions below use the local metre grid anchored at the CN Tower. Map references are © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The small sculptures use original voxel silhouettes. The artists’ names identify the installations represented in the scene.

| Find in Places | What to look for | Position source |
| --- | --- | --- |
| Monument to Multiculturalism | Francesco Perilli’s [bronze globe](https://sculpture.dittwald.com/sculptures/monument-to-multiculturalism) on the station plaza. [Heritage Toronto](https://www.heritagetoronto.org/explore/toronto-rail-lands-history-tour/union-station-immigration-railway/) explains the connection to the station’s immigration history. | [Front Street](https://www.openstreetmap.org/node/1815416166) |
| Legends Row | Fourteen small seated and standing figures and a granite bench outside [Scotiabank Arena](https://www.scotiabankarena.com/about/). The [Maple Leafs media guide](https://media.d3.nhle.com/image/private/t_document/prd/ynjeflv6eumjnjf8h6ug.pdf#page=195) credits Erik Blome and documents the four unveilings. | [Maple Leaf Square](https://www.openstreetmap.org/node/5825896404) |
| Search Light, Star Light, Spot Light | John McEwen’s three flared steel forms near the arena. Look for the warm pinpoints after dark. See the [City’s photograph](https://www.toronto.ca/wp-content/uploads/2017/11/9090-aoda-public-art-guidelines.pdf#page=20) and [art walk](https://www.toronto.ca/wp-content/uploads/2018/06/9854-city-planning-percent-for-public-art-walking-tour-brochure-2018.pdf#page=1). | [West plaza](https://www.openstreetmap.org/node/655336906) |
| Tembo, Mother of Elephants | A mother and two calves in [Commerce Court](https://www.tclf.org/landscapes/commerce-court), based on the installation by Derrick Stephan Hudson. | [Sculpture](https://www.openstreetmap.org/node/1834225003) and [fountain](https://www.openstreetmap.org/way/177602020) |
| The Pasture | Seven resting cattle on the [Toronto-Dominion Centre lawn](https://www.tclf.org/landscapes/toronto-dominion-centre), after Joe Fafard’s bronze group. | [Sculpture](https://www.openstreetmap.org/node/1880276841), [west lawn](https://www.openstreetmap.org/way/177602018) and [east lawn](https://www.openstreetmap.org/way/177602017) |

The original station study enlarged its columns and stairs for the skyline camera. This version preserves that scale. The sculpture poses, plinths, fine lettering, evening lights and roof equipment are illustrative. The camera markers float above the sculptures to keep small details visible. This pass changes the 3D model and leaves the pre-rendered Classic camera intact.

## Rebuild and check

Follow [the 3D exporter instructions](../../clock/orbit.md). Run the checks from this directory.

```sh
python3 -m unittest test_orbit_union test_orbit_map
```

The station checks cover the registered headhouse, the 22 shafts and frieze, the five public-art locations, face normals, materials and the removable roof. The map checks sweep the rendered carriages through the exported station.
