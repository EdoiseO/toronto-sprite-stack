# Survey corrections for the 3D view

The orbit uses the CN Tower footprint midpoint as its origin. Positive x points east and positive y points south. The original portfolio plates keep their previous registration. Run the map checks from the repository root with `python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_map.py`.

![Selected downtown blocks before and after the survey pass](../../preview/Toronto-map-audit.png)

## Buildings

The review compared mapped roofs with the height grid from the City bake. Three problems stood out. Some recently developed lots were empty. Other towers shared an implausibly tall podium. On The Well site, the lower roof of one block could hide a taller plate assigned to its neighbour.

[orbit_map.py](orbit_map.py) supplies 17 groups of additional building outlines and individual roof heights for 22 existing render blocks. Some complexes span several blocks. The code resolves overlapping new roofs from tallest to lowest, keeps the existing survey at occupied cells and reserves space for streets, railways and water.

| Area | Checks and references |
| --- | --- |
| CityPlace and Front Street West | The two [Concord Canada House](https://concordcanadahouse.ca/floorplans) towers stand east of Spadina. [The Well](https://thewelltoronto.com/work/building-features/) combines the stepped office tower with [three taller residential buildings along Front and lower ones along Wellington](https://urbantoronto.ca/news/2022/11/checking-progress-wells-residential-buildings.50394). |
| Union and South Core | The [two CIBC Square towers](https://wilkinsoneyre.com/projects/cibc-square-toronto-1) flank a garden over the corridor. The model approximates the [141 Bay](https://cibcsquare.com/work/141-bay-street/) upper plates within its mapped base. Separate roof polygons restore Simcoe Place, RBC Centre, the [Southcore Financial Centre](https://www.kpmb.com/project/southcore-financial-centre/), Ten York and the ICE towers. |
| East waterfront | The [Sugar Wharf pair](https://www.menkes.com/condominium-living/projects/sugar-wharf), [100 Queens Quay East](https://www.menkes.com/commercial/projects/100-queens-quay-east/resources) and The Prestige fill gaps east of Yonge. OSM shows a construction lot at SkyTower. Its faceted, stepped 352 m model depicts [the architect’s design](https://www.hariripontarini.com/projects/skytower), including the planned crown. |

This is a two-metre art model. Heights use mapped roof parts where available, rounded to the nearest pair of metres. Storey counts, podiums, tower setbacks, rooftop equipment, street widths, light placement and architectural colours include estimates. Construction progress may differ. Google Maps satellite views of [CityPlace](https://www.google.com/maps/@43.64262,-79.39459,622m/data=!3m1!1e3), [the railway lands](https://www.google.com/maps/@43.64332,-79.38615,622m/data=!3m1!1e3) and [East Bayfront](https://www.google.com/maps/@43.64442,-79.37465,1243m/data=!3m1!1e3) served as visual checks only. All distributed geometry comes from open data or original procedural models.

## Signature buildings

[Eight landmark models](LANDMARKS.md) give the two city halls, the Gooderham Building, both Concord Canada House and both CIBC Square towers, and SkyTower their own exterior details. Old City Hall has four working clock faces. The scene uses the original survey sites and reserves the new crowns before placing equipment on other roofs.

## Rooftops

[orbit_roofs.py](orbit_roofs.py) separates the podiums and towers at First Canadian Place, Scotia Plaza, Royal Bank Plaza, Maple Leaf Square and the Sun Life and Harbour Plaza complex. Commerce Court West ends below the tip of its aerial. The two ICE crowns have perforated white plates. Three masts stand on First Canadian Place and a fourth is on Commerce Court. Their red tips and the CN Tower beacon are separate from the window lighting.

The central district has 800 small roof models, including paired fans, vents and lit utility rooms. Each placement needs a flat supporting area across the entire footprint. The distribution is procedural. A fan's position does not identify real equipment.

Scotiabank Arena uses a stepped roof clipped to the surveyed 48 m surface. It carries two rows of vents, a central catwalk and two pixel motifs based on [aerial views](https://boards.sportslogos.net/topic/119621-new-scotiabank-logo/). A screen faces Maple Leaf Square on the west, inspired by the [arena's renovation announcement](https://www.scotiabankarena.com/assets/doc/RELEASE-SCOTIABANK-ARENA-UNVEILS-PLANS-FOR-MULTI-MILLION-DOLLAR-REIMAGINATION-AHEAD-OF-VENUES-25TH-ANNIVERSARY-3b30bdcabd.pdf#page=2). See [night lights](../../clock/lights.md) for the team colours.

## Streets and railway

The extra surface pass connects missed portions of 16 named streets and drives, including Iceboat Terrace, Navy Wharf Court, Van de Water Crescent, Harbour Square and Garrison Road. It follows the two one-way carriageways of Bremner Boulevard at Navy Wharf and keeps westbound traffic on Queens Quay West clear of the north kerb. Surveyed tram tracks and 95 rail ways continue across the edge of the detailed downtown texture. Elevated decks restore Spadina Avenue, Blue Jays Way, Bathurst Street, Puente de Luz and one Garrison Crossing span. Smaller structures include the Parade skybridge, SkyWalk gallery, [UP Express platform 1A](https://www.openstreetmap.org/way/333175197) and [CIBC Square garden](https://www.openstreetmap.org/way/1134936800). The model simplifies approaches and below-grade streets. It does not represent turn restrictions, accessible pathways or a routing network.

The world-axis midpoint of the [Rogers Centre footprint](https://www.openstreetmap.org/way/7969701) placed the circular drum across the GO and VIA tracks. Projecting the outline onto the stadium’s 16° axis puts the two opposite limits at about −98 m and +124 m. The orbit moves the complete park 13 m along that axis, with the moving roof and game effects attached. The UP Express approach also crossed the convention centre loading edge. The exporter cuts that edge back to clear the passing cars, leaving the railway alignment intact.

The original ground renderer ignored open platform lines because it expected closed polygons. The 3D exporter uses ten island centrelines from [the ground survey](survey/ground_detail.json), shortens them before the tracks merge and adds tactile edges, lights and stair openings. It leaves the southern works clear. [GO Transit describes the demolition of platforms 24 through 27](https://www.gotransit.com/en/the-future-and-go/union-station/construction-updates). Platform lengths, widths and [train assignments](../../clock/rail.md) are illustrative.

## Data and licence

[survey/orbit_detail.json](survey/orbit_detail.json) is a compact extract dated 13 December 2026. The keys in `ways` and `railways` are OpenStreetMap way IDs. Each value is an ordered list of points in whole metres from the same WGS84 origin as [district_ground.py](district_ground.py). The source was the [OpenStreetMap API](https://wiki.openstreetmap.org/wiki/API_v0.6#Retrieving_map_data_by_bounding_box:_GET_/api/0.6/map) and [Overpass](https://overpass-api.de/). OpenStreetMap data © OpenStreetMap contributors, available under the [Open Database License](https://www.openstreetmap.org/copyright). The derived extract is distributed under the same licence.

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). The existing survey includes [building outlines](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial3/MapServer/2), [centrelines](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial/FeatureServer/2) and [railways](https://gis.toronto.ca/arcgis/rest/services/cot_geospatial/FeatureServer/13). See also [the original survey credits](../Sources%20and%20credits.md).
