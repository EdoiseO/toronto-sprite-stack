# Front Street to Wellington

From the CN Tower, look north across the railway. The two towers flanking the long exhibition roof belong to the same survey object. The hotel east of the hall is the InterContinental. The separate `hotel` object farther east is the Fairmont Royal York.

## What to look for

| Site | Geometry and visual references |
| --- | --- |
| **Canadian Broadcasting Centre** | A silver rotunda meets the red and pale structural grid on Front. Three separate studio volumes rise above the offices alongside an atrium skylight, rooftop symbol and bank of tilted dishes. See [Stimpson Architects](https://www.stimpsonarchitects.com/projects/canadian-broadcasting-corporation), [ACO Toronto’s photographs](https://www.acotoronto.ca/building.php?ID=711) and the [view from the CN Tower](https://www.juergen-reichmann.de/nordamerika/cdn/toronto/35390/). |
| **Simcoe Place** | Four nested [building parts](https://www.openstreetmap.org/way/302835932) resolve the stepped corners and roof terraces. Blue glass and pale returns follow [Cadillac Fairview’s exterior view](https://assets.cadillacfairview.com/m/15d18a5f0951261a/original/Simcoe-Place-Tenant-Manual-October-2025.pdf#page=1). |
| **RBC Centre** | The ten-storey west wing, inset entrance and glass shield facing Simcoe Street follow [KPF’s project description](https://www.kpf.com/project/rbc-centre). Look for the vertical silver fins at the east edge. |
| **The Ritz-Carlton** | Four slanted supports under the Wellington overhang, a tower widening towards the lake and the slant of the upper roof follow [KPF](https://www.kpf.com/project/the-ritz-carlton-toronto), [the residences](https://www.theresidencestoronto.com/residences) and [construction photographs](https://urbantoronto.ca/news/2010/01/residences-ritz-carlton-toronto-starts-get-its-signature-slanted-roof.1642). |
| **TD Terrace** | The bowed tower rises over a green roof and the retained Front Street brick elevation. Two recessed east terraces cut through the sawtooth glass near levels 21–22 and 43–44. The open steelwork reveals equipment under the crown. See [Adrian Smith + Gordon Gill](https://www.smithgill.com/work/160_front_street/), [UrbanToronto’s floor sequence](https://urbantoronto.ca/news/2021/08/construction-progress-being-made-160-front-street-west.46032), [Cast Connex](https://www.castconnex.com/projects/td-terrace) and [Smith + Andersen](https://smithandandersen.com/work/td-terrace-160-front-street). |
| **300 Front** | White piers divide the charcoal grid from the bright east balconies. An L-shaped aqua pool sits on the lower John Street wing. The [City’s planning elevations](https://www.toronto.ca/legdocs/mmis/2007/te/bgrd/backgroundfile-5951.pdf#page=10) and [pool deck description](https://strata.ca/toronto/300-front-st-w-300-front-street-west) inform the details. |
| **277 Front** | Warm tan concrete and narrow glass bands wrap a serrated corner. The [street-level greenhouse](https://www.torontooffice.space/building-info/277-front-street-west) turns past a pair of leaning concrete supports over The Pint. [Oxford Properties’ exterior and building description](https://resource.oxfordproperties.com/LoImages/fly/49630_FLY.pdf#page=1) show the entrance and fifteen-storey mass. |
| **InterContinental** | Diagonal wings step down towards the railway and the main entrance. Beige piers frame room windows, with small lettering towards Simcoe. See [ACO Toronto](https://www.acotoronto.ca/building.php?ID=712) and the [City’s exterior photograph](https://www.toronto.ca/legdocs/mmis/2026/sb/bgrd/backgroundfile-287884.pdf#page=28). |
| **MTCC North** | Three projecting glass bays, a low canopy and the long exhibit roof follow the [convention centre’s exterior view](https://assets.simpleviewinc.com/simpleview/image/upload/v1/clients/toronto/MTCC_CompletePlanner_RE_AODA_59f1a551-e5ae-410d-82c7-1771dd0b48f5.pdf#page=3) and [hall layout](https://www.mtccc.com/facility/rooms-and-spaces/exhibit-halls/). The sheltered porch has a recessed screen frame to the west of the hall lettering. The service side stops short of the UP Express centreline. |
| **SkyWalk** | The five outdoor spans follow [way 32023075](https://www.openstreetmap.org/way/32023075). A steel and glass vault continues over the [existing gallery](https://www.openstreetmap.org/way/366983679) towards Union. Compare the [City’s interior view](https://www.toronto.ca/legdocs/mmis/2013/te/bgrd/backgroundfile-55760.pdf#page=8). |

## Export and checks

[orbit_north.py](orbit_north.py) uses the [same City and OpenStreetMap survey](ORBIT-MAP.md) as the surrounding scene. The measured parts of City buildings 460743, 461075, 461076, 461079 and 461080 set the principal heights and setbacks. Local coordinates follow the downtown street grid, rotated −16° around the CN Tower. A few building outlines aggregate unrelated heights. The model shortens the Wellington podium of the Ritz and separates the glass towers at Simcoe Place to avoid filling the whole block to its highest point.

The exporter reserves only the named parcels and replaces the CBC, MTCC North and five SkyWalk volumes in the orbit. It leaves the source bakes intact. Window patterns and architectural details are drawn directly on paired day and night surfaces. The player handles shadows, reflections, weather and time. Interior lighting, letterforms, planting and individual roof equipment are illustrative. No reference images or network calls are required at export time.

Run the [geometry checks](test_orbit_north.py) from the repository root with the [renderer dependencies](../README.md).

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_north.py
```
