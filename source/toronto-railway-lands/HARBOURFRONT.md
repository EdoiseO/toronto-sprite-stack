# York Slip to Yonge Street Slip

From the lake, the two towers at 77 and 99 Harbour Square stand just east of York Slip. The next two residential buildings fold towards each other around a raised garden. A glass walkway crosses the Bay Street drive to the Westin, where a round dining room marks the south tower. Look down from Queens Quay for the outdoor tennis court behind the hotel and the second walkway over the street to 11 Bay.

## Buildings and references

| Site | Features in the 3D view | References |
| --- | --- | --- |
| Pier 6 at York Slip | The 1907 waiting room has a red exterior, shingled gable, extended eaves, three west doors with transoms, a glazed south gable and a timber deck. | [City of Toronto designation](https://www.toronto.ca/legdocs/mmis/2007/te/bgrd/backgroundfile-4906.pdf#page=2) and [heritage photographs](https://www.toronto.ca/ext/digital_comm/pdfs/transportation-services/g1_cultural_heritage_report_reduced.pdf#page=93) |
| Number One York Quay | The north and south towers rise 39 and 40 storeys. Blue and green trim follows the angled faces. The north tower has a low storefront on Queens Quay. | [Residents’ guide](https://www.dashpm.ca/wp-content/uploads/2019/10/welcome-package-updated-may-2015_001.pdf#page=3), [local building profile](https://harboursquarecondo.com/77-99harboursquare.php) |
| Harbourside and 33 Harbour Square | The long building serving 55 and 65 and the separate building at 33 have angled wings, warm precast panels, narrow rails and planted decks. The garden at 33 rises to the seventh floor. | [Waterfront Toronto site plan](https://www.waterfrontoronto.ca/sites/default/files/documents/jlft-handouts-1-27-2016-final-1.pdf#page=3), [City photographs from the garden](https://www.toronto.ca/wp-content/uploads/2018/01/8dfc-CityPlanning_Union-Station-HCD.pdf#page=47) and [Harbourside](https://harboursquarecondo.com/55-65harboursquare.php) |
| Westin Harbour Castle | Two hotel towers flank a lower diagonal bank of rooms. The projecting round restaurant, outdoor court, planted terrace, glazed roof and portico are visible from different camera angles. | [City heritage report](https://www.toronto.ca/ext/digital_comm/pdfs/engineering-construction-services/G1-Cultural-Heritage-Report.pdf#page=92), [hotel photographs](https://www.marriott.com/en-us/hotels/yyzwi-the-westin-harbour-castle-toronto/photos/) and [Marriott’s outdoor court](https://www.marriott.com/hotels/hotel-information/fitness-center/yyzwi-the-westin-harbour-castle-toronto/) |
| 11 Bay Street | A chamfered upper floor steps back from a lower glazed base. Enclosed walkways connect the hotel to the conference centre and to the residences. | [Conference centre roof plan](https://www.toronto.ca/legdocs/mmis/2025/sb/bgrd/backgroundfile-255778.pdf#page=34) and [City study of the crossing](https://www.toronto.ca/ext/digital_comm/pdfs/engineering-construction-services/2024-06-07-WELRT-EPR.pdf#page=74) |
| Jack Layton Ferry Terminal | The blue numbered ticket booths face the queue under a diagonal canopy. Low service buildings leave the three ferry landings open. Two single-storey buildings flank Yonge Street Slip. | [City photo of the ticket booths](https://www.toronto.ca/legdocs/mmis/2025/di/bgrd/backgroundfile-254999.pdf#page=10) and [Waterfront Toronto’s facility map](https://www.waterfrontoronto.ca/sites/default/files/documents/201430-jlft-pq-map-1.pdf#page=1) |

## Geometry

The original survey raised most of block 461291 to 114 m and much of the hotel block to 120 m. The 3D model separates the low buildings, terraces, hotel wings and towers. The space between the towers at 77 and 99 now falls to a 10.5 m deck. The roof of the parking structure at 33 sits at 21 m. The upper storeys project over recessed lobbies where the Harbour Square drives turn past the towers. Small details such as equipment, colours, windows, lighting, terrace layout, ticket numbers and the exact walkway clearances are illustrative.

The model uses the [City survey](ORBIT-MAP.md) and contains information licensed under the Open Government Licence – Toronto. Simplified plans follow © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The principal way IDs are listed below.

| Group | OpenStreetMap ways |
| --- | --- |
| York Slip and Number One York Quay | 35980717, 35980718, 35980719, 62202468, 196677634 |
| Harbourside, 33 and the shared garden | 34769937, 34769938, 179148771 |
| Hotel, restaurant and court | 168876332, 43809886, 196677635, 150212767, 894035549, 302298888 |
| 11 Bay and the two walkways | 150212768, 944284843, 944284844 |
| Ferry and Yonge Street Slip buildings | 894051291, 894051292, 894051293, 327351197, 504767829 |

Local coordinates run 26 degrees counterclockwise from east in the east/south world grid. The local origin matches the district origin. `orbit_harbourfront.reserve` clears the old height cells in the survey and infill passes. `add(mesh, placement)` emits the detailed panels once, with paired day and night materials. The original Classic view retains the survey buildings.

Run `python3 -m unittest test_orbit_harbourfront` here. The tests check the encoded faces, separation of the towers, garden levels, walkways, access drives, numbered counters, land-water boundary, ferry gangways and texture size. No downloaded geometry or images are required to build or test this module.
