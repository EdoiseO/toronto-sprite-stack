# York Quay and the former terminal warehouse

From York Slip, look towards the pale clock tower at the north end of Queen’s Quay Terminal. The two visible dials use the same Toronto time as the Old City Hall clock. Rotate towards the lake and look down between the blue-grey residential wings to see the open roof garden. Farther west, the red brick chimney marks The Power Plant. The building with the dark roof panels is Harbourfront Centre at 235 Queens Quay West.

## Queen’s Quay Terminal

The earlier 3D model placed a 12 m base under most of the block and raised its centre to 46 m. The warehouse now has eight storeys, with four more residential levels set back from its edges. A 19.5 m opening between the two long wings shows the lower terrace, trees and walking bridges. The glass bays and balcony recesses can be seen from the water.

| Reference | Detail used |
| --- | --- |
| [Building history](https://queensquayterminal.ca/history/), [Toronto Society of Architects](https://torontosocietyofarchitects.ca/buildings/queen-quay-terminal/) and [Heritage Toronto](https://www.heritagetoronto.org/explore/toronto_harbour_waterfront_history/queens-quay-toronto-history/) | The 1920s terminal warehouse and Zeidler Roberts’ 1983 conversion at 207 Queens Quay West. |
| [City of Toronto cultural heritage report, entry 13](https://www.toronto.ca/ext/digital_comm/pdfs/engineering-construction-services/G1-Cultural-Heritage-Report.pdf#page=104) | Poured concrete grid, projecting central tower, eight north-facing ground-floor bays, rounded glass atria and green trim on the setback. |
| [Canada Mortgage and Housing Corporation building study](https://publications.gc.ca/collections/collection_2022/schl-cmhc/NH17-253-1997-eng.pdf#page=89) | Structural columns at approximately 6.1 m intervals, tall ground floor, two separate residential wings, roof terraces, pedestrian links and a central open space. |
| [Northam’s building photographs](https://static1.squarespace.com/static/5b69bfd7fcf7fd5e9ecc30c1/t/677da73f0659870c3353a196/1736288076861/Sustainability%2BReport%2B2023%2BFinal.pdf#page=14) and [Harbourfront Centre’s entrance photograph](https://harbourfrontcentre.com/wp-content/uploads/2024/04/Robot-Song-Relaxed-Guide-2024-compressed.pdf#page=8) | Clock tower flag, narrow central windows and the curved glass canopy above the southwest entrance. |

## Harbourfront Centre

| Building | Detail used |
| --- | --- |
| Main building and west pavilion | The [visitor guide](https://harbourfrontcentre.com/wp-content/uploads/2025/04/04142025_hc_accessibility_guide_2025-compressed.pdf#page=4) places the main doors near the northeast corner. The [2024 summer guide](https://harbourfrontcentre.com/wp-content/uploads/2024/08/06032024_hc_summer_brochure_digital_version-2.pdf#page=5) shows the dark photovoltaic panels on the roof at 235. |
| The Power Plant and Harbourfront Centre Theatre | The [gallery history](https://www.thepowerplant.org/about/our-history) and [east lobby photographs](https://harbourfrontcentre.com/wp-content/uploads/2025/04/04142025_hc_accessibility_guide_2025-compressed.pdf#page=27) show the former powerhouse at 231. The gallery and taller theatre flank the lower entrance. White lettering wraps onto the curved brick stack, following the [Waterfront Toronto photograph](https://www.waterfrontoronto.ca/sites/default/files/connect/waterfront/6bc15f75-a442-4326-bec3-d3e1fe196ade/chris-glaisek-waterfront-20for-20all-20presentation-nov212018-wtlogo-compressed.pdf#page=112). |
| Concert Stage | [Novita Theatre Consultants](https://novita.ca/documents/Novita%20Theatre%20Consultants%20-%20Amphitheatres3.pdf#page=4) and the [seating guide](https://harbourfrontcentre.com/wp-content/uploads/2025/04/04142025_hc_accessibility_guide_2025-compressed.pdf#page=23) show an open-air venue with raked seats and white steel trusses. The pale canopy uses solid coloured panels in the 3D renderer. |

## Model and checks

The [district survey](ORBIT-MAP.md) supplies the five sites. Contains information licensed under the Open Government Licence – Toronto. The outlines and relative positions also use © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Relevant ways are 34615193, 305653118–120 and 305653122 at the terminal, 146040703 and 35893777 at the arts buildings, and 146020220 and 340533307 at the stage.

The model uses a local grid rotated 16 degrees from east. The roof equipment, garden layout, bridge positions, lettering, occupancy, number of solar modules and balcony pattern are illustrative. The two live clock faces are a feature of this 3D view. They do not report the working condition of the building’s clocks. The Classic camera keeps the original survey.

The exporter calls `orbit_york_quay.reserve` before placing generic façades and `add(mesh, placement)` once for the detailed mesh. The terminal and arts buildings have separate window ranges. The two dials stay outside those ranges so they can share the existing clock shader. To check the encoded panels, run `python3 -m unittest test_orbit_york_quay` in this folder. The tests cover the roof garden opening, clock alignment, east sign, theatre and gallery heights, streets, both streetcar tracks, shoreline and atlas budget.
