# East Bayfront

[The east bay models](orbit_east_bay.py) fill three gaps in the City survey along Queens Quay East. No occupied column beneath the three outlines had a roof in the wider City bake or the supplementary map. The rest of the east waterfront stays unchanged.

The orbit ground reaches 2,112 m east of the CN Tower. The roof lookup used by the supplementary map stops at 2,000 m. Both T3 and Aquabella cross that boundary. The module places their complete outlines directly in the scene with room-level day and night colours, leaving the shared lookup intact.

| Building | Local centre (east, south) | Size along the street axes | Roof heights | Mapped outline |
| --- | --- | --- | --- | --- |
| Quay House | 1,569, −249 | 48 × 58 m | 67 m plus mechanical to 73 m | [1562664901](https://www.openstreetmap.org/way/1562664901) |
| T3 Bayside I | 1,974, −354 | 70 × 38 m | 42 m plus mechanical to 46 m | [1098900364](https://www.openstreetmap.org/way/1098900364) |
| Aquabella | 2,038, −310 | 72 × 68 m | 21 m garden deck, 45 m upper wing and mechanical to 51 m | [813718174](https://www.openstreetmap.org/way/813718174) |

All three use −25° local axes. Sizes are approximate enclosing dimensions. The outlines determine the occupied cells within those rectangles. Heights are rounded to whole metres. Bay spacing, glazed colours, tenant lighting, service equipment, setbacks and planting are miniature interpretations.

- At 162 Queens Quay East, the street frontage steps down toward the lake. A lower C-shaped section wraps an inner terrace. [Architectural floor plates](https://www.waterfrontoronto.ca/sites/default/files/documents/162-queens-quay---september-25-2019-drp-watermarked.pdf#page=67) and [construction photographs](https://urbantoronto.ca/news/2025/05/quay-house-nearing-occupancy-queens-quay-east.58603) show the transition to the upper L-shaped tower, the two-tone metal cladding and the angled balcony edges.
- At 251 Queens Quay East, only the built eastern office occupies the lot. [Hines](https://www.hines.com/properties/t3-bayside-toronto) describes Phase I and the planned twin. The [interim landscape plan](https://www.waterfrontoronto.ca/sites/default/files/documents/1-march-2019-drp-ebf-bayside-t3.pdf#page=84) locates the unbuilt C1 site to its west. The [architects’ diagrams](https://www.waterfrontoronto.ca/sites/default/files/documents/1-march-2019-drp-ebf-bayside-t3.pdf#page=41) locate both the office and mechanical roof.
- At 118 Merchants’ Wharf, [Aquabella’s staggered gardens](https://forrec.com/projects/aquabella-bayside/) descend from the northwest corner to the shared [pool terrace](https://assets.tridel.com/media-download/aquabella/pdf/aquabella-look-book.pdf#page=15) and rise toward the eastern wing. The [T3 context elevation](https://www.waterfrontoronto.ca/sites/default/files/documents/1-march-2019-drp-ebf-bayside-t3.pdf#page=45) gives the high roof profile.

Run `python3 -m unittest test_orbit_east_bay` in this directory to check clearance against roads, tracks, the shoreline, existing City roofs and supplementary buildings. The test also checks the map boundary, stepped roof profiles and paired materials.

Footprints © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0, converted to local metres using the district survey origin. See [map data and licences](ORBIT-MAP.md#data-and-licence) for the City of Toronto sources.
