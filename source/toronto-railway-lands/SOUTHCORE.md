# Southcore from Lower Simcoe to York

In the 3D view, follow Bremner Boulevard east from the railway museum. The first group has a hotel above a dark stone base and two offices facing different directions. Look across Bremner for a second group connected by an elevated garden. Switch to night to see the contrast between individual hotel rooms, banks of office windows and the lit edge of Ten York.

## Building references

| Site | Features in the model | References |
| --- | --- | --- |
| Delta Toronto | A recessed blue strip divides the two halves. The north wall has white bands. The south wall folds at its centre and extends past the roof, with scattered white panels below. | [UrbanToronto’s exterior and rooftop study](https://urbantoronto.ca/news/2016/08/delta-toronto-hotel-revisiting-landmark-south-core.22319) |
| Bremner Tower and PwC Tower | Separate 30- and 26-storey office towers, with their longer sides at right angles. The common three-storey base connects to Delta and carries a planted terrace. | [KPMB’s Southcore Financial Centre](https://www.kpmb.com/project/southcore-financial-centre/) and [architectural heights](https://www.skyscrapercenter.com/complex/304) |
| TELUS Harbour | The office at 25 York has a tall entrance, pale edge fins, a stepped roof and planting on the terraces. | [Sweeny&Co](https://www.sweenyandco.com/projects/telus-house-toronto) and [the building photographs](https://images.unoapp.com/boxdata/asset47491/images/25York_2022MAY30.pdf#page=2) |
| 16 York | The upper eleven floors shift north and east. A curved glazed canopy turns the corner above the entrance, with a planted deck approximately 12 m above the street. | [B+H](https://bharchitects.com/en/project/16-york/), [PCL](https://www.pcl.com/us/en/our-work/16-york), [the cantilever under construction](https://urbantoronto.ca/news/2019/01/cantilevered-floors-emerge-16-york-rises-south-core.35520) and [height](https://www.skyscrapercenter.com/building/16-york/3555) |
| ÏCE | Each tower has its own curved outline, projecting balconies and a perforated white screen above the rooftop plant. At street level, the garden and walkway surround an open courtyard. | [architects—Alliance](https://www.architectsalliance.com/projects/ice), [City of Toronto site plan](https://www.toronto.ca/legdocs/mmis/2017/te/bgrd/backgroundfile-108213.pdf#page=5) and [202 m and 234 m architectural tops](https://www.skyscrapercenter.com/complex/172) |
| Infinity | Two pairs of buildings on either side of Grand Trunk Crescent. The Lower Simcoe wings are shorter. The taller pair follows the curved edges of the surveyed footprints. | [Architectural Conservancy Ontario](https://www.acotoronto.ca/building.php?ID=287), [Waterfront Toronto’s development map](https://www.waterfrontoronto.ca/sites/default/files/documents/jan-27-2021-wdrp-1-200-queens-quay-w---issues-identification.pdf#page=61) and [four addresses](https://yaelandco.com/discover-infinity-condos-19-30-grand-trunk-crt-25-51-lower-simcoe-st/) |
| Ten York | A tapered podium between the Gardiner and Harbour Street, west-end balconies, an entrance facing York and an angled crown with a separate illuminated edge. | [Wallman Architects](https://rudywallmanarchitectlimited.com/project/ten-york/) |

## Geometry and checks

The blue glass, warmer stone and window patterns are drawn in code. The building shapes use the [existing survey](ORBIT-MAP.md). Contains information licensed under the Open Government Licence – Toronto. Building outlines and parts are © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The smaller roof fixtures, balcony groups, planting, opening shapes, room occupancy and colours are illustrative. Nearby towers can partially hide the podiums from low camera angles.

`orbit_southcore.reserve` removes the old height cells before the generic wall pass. The southern pair of Infinity buildings shares a survey record with ÏCE. The TELUS record includes parts of Scotiabank Arena, so only the stepped office and its service strip are replaced. The 3D exporter uses `add(mesh, placement)` to emit the new geometry. The scene keeps the original two-metre survey for the Classic camera.

For sign placement, use the same 16-degree street frame as `clock/marquees.js`. The PwC glass is 18.63 m south of the frame centred at (394, −65). The TELUS glass is 21.63 m south of (500, −98). Both sign boxes stand roughly 0.57 m in front of their supporting glass.

Run `python3 -m unittest test_orbit_southcore test_orbit_map` here after [rebuilding the 3D assets](../../clock/orbit.md). The tests measure the encoded panels, façade offsets, crown openings, street clearances and atlas budget.
