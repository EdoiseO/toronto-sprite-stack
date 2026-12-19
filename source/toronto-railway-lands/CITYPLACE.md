# CityPlace, Front Street West and Queens Quay West

The survey sometimes gives a shared base the height of a neighbouring roof. At Harbourpoint this joined three narrow towers into an 82 m wall. At Waterclub it raised much of the podium to 122 m. The replacement models keep the occupied cells, lower the bases and draw each upper building separately. The view from the lake now passes between the towers to the rail corridor.

[orbit_cityplace.py](orbit_cityplace.py) uses the City’s [building outlines](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial3/MapServer/2) in [the district survey](survey/buildings.json). The table lists model heights in metres, including the mechanical floors. They are rounded interpretations of roof breaks. The first address in each row corresponds to the first height.

| Group | Addresses | Base | Tops | Details and references |
| --- | --- | ---: | --- | --- |
| Matrix | 361, 373 Front W | 14 | 98, 86 | Opposing oval plans based on [east](https://www.openstreetmap.org/way/106664835) and [west](https://www.openstreetmap.org/way/106664838) roof outlines. [ACO reference](https://acotoronto.ca/building.php?ID=706). |
| Apex | 381, 397 Front W | 14 | 86, 110 | Two curved elevations with recessed windows, a three-storey concrete and glass base and a black shop awning facing Front Street. [Concord site plan](https://www.concordpacific.com/wp-content/uploads/2019/01/CityPlace-Community-Map.pdf) and [street views](https://strata.ca/toronto/397-front-st-w-apex-at-cityplace). |
| Optima | 81 Navy Wharf | 12 | 110 | Three pieces of the survey form one glass tower. The narrow western bays face Navy Wharf. [ACO reference](https://www.acotoronto.ca/building.php?ID=1211). |
| Harbour View Estates | 10 Navy Wharf, 35 Mariner, 3 Navy Wharf, 5 Mariner | 14, 12, 14, 12 | 124, 154, 84, 112 | Bowed and clipped plates around a low block. Retain the 9 Spadina loft. The [Canadian Condominium Institute](https://cci.ca/resource-centre/view/1741) describes the outdoor tennis court. The model places it on the 34 × 15 m rectangular green beside the Mariner block. |
| Harbourpoint | 250, 260, 270 Queens Quay W | 12 | 62, 90, 92 | Narrow precast towers with projecting bays, a shared parking base and decks. [Architectural record](https://www.acotoronto.ca/building.php?ID=1341) and [three-tower comparison](https://torontoharbourfront.com/blog/harbourpoint-three-towers). |
| Riviera | 230, 228 Queens Quay W | 12 | 82, 82 | Two clipped plans above a three-storey white frame with deep planter terraces, small entrance lamps and a recessed link. [Building profile](https://strata.ca/toronto/228-queens-quay-w-230-queens-quay-w-the-riviera). |
| Waterclub | 218, 208 Queens Quay W, 8 York | 14 | 94, 120, 120 | The glass towers turn the corner at York. Blue vertical bays interrupt the white balcony fronts above a pale glazed retail base. [Building exterior](https://8yorkstreet.ca/) and [landscaped terrace and pool](https://www.dashpm.ca/tenant/waterclub-property-management-3/). |

## Front Street West and the blocks beyond

The westward orbit passes three existing buildings on Front. The survey’s largest polygon at 310–330 treated most of the site as a single office roof at 67 m. Its three smaller plant enclosures give the separate roof heights. A low plinth now keeps the gaps open. The residential redevelopment in the [City planning report](https://www.toronto.ca/legdocs/mmis/2023/te/bgrd/backgroundfile-237090.pdf) is excluded.

| Group | Addresses or wings | Base | Tops | Details and references |
| --- | --- | ---: | --- | --- |
| Front Street offices | 310, 320, 330 Front W | 2 | 39, 67, 53 | Three faceted stone and glass offices around a skylit corridor. Half-metre cells separate the stone piers from the mullions, transoms and small dark joints. The curved glass entrance has a silver visor with the number 320. See the [existing site and photograph](https://admin.310front.ca/wp-content/uploads/2021/04/Public-Consultation-Strategy-Report_310-330-Front-St-W.pdf#page=5). |
| Fly | 352 Front W, rear wing | 14 | 82, 70 | A stepped L with a lower landscaped terrace on the west. The [City report](https://www.toronto.ca/legdocs/mmis/2009/te/bgrd/backgroundfile-20905.pdf#page=4) describes 24 and 22 storeys. |
| Element | 20 Blue Jays Way, rear wing | 14 | 80, 70 | A curved street corner and lower north wing follow the two principal [Element](https://trevorfontaine.ca/building/element-condos/) survey polygons. |
| Montage and Neo | 25 Telegram Mews, 4K Spadina | 14 | 143, 58 | [KPMB’s three-part composition](https://www.kpmb.com/project/neo-montage/) separates the tall north-west tower, north–south loft and low glazed pavilion. The Spadina face has projecting brick-red bands above charcoal storefronts. |
| King Blue | North and south towers | 24 | 154, 141 | Separate blue glass towers over the retained Westinghouse brick corner. The [structural engineers](https://jablonsky.ca/projects/king-blue) give the heights and describe the inner courtyard. |
| Nobu | 15, 35 Mercer | 28 | 157, 157 | Paired bronze and glass towers on a warehouse frontage. See the [architects](https://www.turnerfleischer.com/project/nobu) and the [elevations](https://www.toronto.ca/legdocs/mmis/2026/sb/bgrd/backgroundfile-287884.pdf#page=36). |
| 55 Mercer | 55 Mercer | 22 | 156 | Brick street wall with glass set back above. The rust panels and contrasting white corners follow [the finished cladding](https://urbantoronto.ca/news/2023/11/55-mercer-tops-crane-and-hoist-come-down.54555). |

The two wings of each L meet intentionally. Other tower plates are separated even at their balcony edges. Exterior dimensions are in metres on a local grid, with the Front and Mercer sites turned 16° to follow the streets. The model simplifies small window divisions, glazing curvature and planting to keep the same scale as the waterfront.

## At street and roof level

- At the Rees and Simcoe slips, [Waterfront Toronto’s site plan](https://www.waterfrontoronto.ca/sites/default/files/documents/49d3a106cd4f3.pdf#page=3) locates the [gabled brick building at 245](https://urbanretailtoronto.com/code/wp-content/uploads/2021/12/245-Queens-Quay-Brochure.pdf), the [hotel pool deck at 249](https://www.choicehotels.com/ontario/toronto/radisson-blu-hotels/cnc41) and Admiralty Point at 251.
- The garage at 200 Queens Quay West was [under demolition in March 2025](https://urbantoronto.ca/news/2025/03/parking-garage-demolition-passes-halfway-mark-q-tower.58104). Toronto’s [construction staging report](https://www.toronto.ca/legdocs/mmis/2025/te/bgrd/backgroundfile-259906.pdf) identifies the site behind Waterclub. A low construction deck and a crane suggest work in progress. The construction stage, crane dimensions and position are illustrative.
- The Front and Spadina details draw on street views from April and August 2026. The models cut back a few coarse survey cells behind the rounded shopfronts and the Queens Quay West colonnades. This keeps the old podium walls from showing through the new glass.
- Glass tint, suite lighting, rooftop equipment, planting, balcony widths, podium heights and terrace layouts use artistic estimates. The occupied window pattern is deterministic, so it stays attached to each facade during an orbit. No photographs are embedded.

Run `python3 -m unittest test_orbit_cityplace` in this directory to check the reservations, tower separation, road, rail and water clearances, mesh size and paired materials. [Survey attribution and licences](ORBIT-MAP.md#data-and-licence) cover the existing City and OpenStreetMap data.
