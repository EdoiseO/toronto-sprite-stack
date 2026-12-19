# The MetroCentre ensemble and its neighbours

From the CN Tower, look north past the red-framed CBC building. The curved office buildings on King and Wellington flank Metro Hall. Turning east towards Union reveals the diagonal ends of Citigroup Place. West of John Street, two shorter buildings share a party wall on Wellington.

## The buildings

| Site and City outline | Details in the orbit |
| --- | --- |
| **Metro Hall**, 55 John Street, 460758 | The survey put a 120 m plateau around a recessed centre. The model follows the curved plate, first stepping back from John Street at 74 m and then narrowing above 106 m. The entrance rotunda and winter garden open onto David Pecaut Square. A green glass crown reaches the [Skyscraper Center’s 128 m architectural height](https://www.skyscrapercenter.com/toronto/metro-hall/17326). [Vik Pahwa’s aerial photograph](https://vikpahwa.com/20220516-an-aerial-and-symmetric-view-of-the-postmodern-city-administration-building-complex-metro-hall/) shows how the three buildings relate. |
| **MetroCentre**, 225 King Street West and 200 Wellington Street West, 461068 and 461071 | The paired office blocks turn their rounded corners towards the streets. Rose granite, green glazing and open steel screens wrap the service floors. Compare [Oxford Properties’ photographs](https://www.oxfordproperties.com/lease/complex/METROCTR) and the [King Tower commissioning description](https://www.cfms.ca/clients-projects/project/225-king-street-west-metro-centre). The original City top elevations of about 72 and 74 m include the screens. Each office has its own night occupancy pattern. |
| **Citigroup Place**, 123 Front Street West, 461054 | The two chamfered ends frame a recessed wall of glass. A projecting canopy covers the retail entrance. The [City’s sign report](https://www.toronto.ca/legdocs/mmis/2007/te/bgrd/backgroundfile-8551.pdf#page=2) gives 6.17 × 4.14 m on the north and south façades. See [Oxford Properties](https://www.oxfordproperties.com/lease/office/citigroup-place) and [ACO Toronto](https://acotoronto.ca/building.php?ID=714). The [Skyscraper Center](https://www.skyscrapercenter.com/building/citigroup-place/17344) lists 63 m for this 20-storey building. [SkyscraperPage’s roof estimate](https://skyscraperpage.com/b6258/toronto/citigroup-place) is about 80.5 m. The model keeps the project’s City-derived 83.68 m upper extent for rooftop equipment, with the main cornice at about 77 m. That discrepancy remains unresolved. |
| **Residence Inn**, 255 Wellington Street West, 460749 | The [City’s 2026 exterior view](https://www.toronto.ca/legdocs/mmis/2026/sb/bgrd/backgroundfile-287884.pdf#page=25) shows dark reflective room windows and the contrasting light header above the entrance. The stepped west wall includes a warm masonry strip. |
| **263 Wellington Street West**, 460748 | A narrow residential neighbour with two stacks of pale projecting balconies, a central entrance and a flat mechanical roof. See [UrbanToronto’s street photograph](https://urbantoronto.ca/news/2010/05/daily-poll-2-may-13-2010-pug-awards-263-wellington-street-west.3459). |

## Survey and checks

[orbit_wellington.py](orbit_wellington.py) uses the [project’s Toronto building outlines and street grid](ORBIT-MAP.md). Additional geometry checks used data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. The [Metro Hall footprint](https://www.openstreetmap.org/way/96144517) and its [west](https://www.openstreetmap.org/way/290462097), [upper](https://www.openstreetmap.org/way/290462098) and [curved](https://www.openstreetmap.org/way/290462099) parts informed the massing. The [King](https://www.openstreetmap.org/way/97870770) and [Wellington](https://www.openstreetmap.org/way/96144516) office outlines each carry a 52 m tag. The City’s more detailed building survey sets the upper limits here. Further checks covered [Citigroup Place](https://www.openstreetmap.org/way/32742071), [255](https://www.openstreetmap.org/way/150353093) and [263 Wellington](https://www.openstreetmap.org/way/34587972).

The models share the existing paired day and night atlas. The renderer receives separate office, civic, hotel and residential façade ranges. The small signs, canopy depths, crown details, roof equipment, planting and individual room occupancy are illustrative. The existing structures at 253 Wellington and 151 Front remain in place. No external images or network connections are needed for the export.

Run the [geometry tests](test_orbit_wellington.py) from the repository root with the [renderer dependencies](../README.md).

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_wellington.py
```
