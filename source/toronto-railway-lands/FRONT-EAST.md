# Front Street from Bay to Yonge

Look east from Union. Front Street bends between the curved limestone frontage of the Dominion Public Building and the former Bank of Montreal. Across Bay, Royal Bank Plaza’s taller tower stands at the southeast corner. The glass ridge between the Brookfield Place towers leads towards Yonge.

## What the 3D model replaces

| Site | Reference and model |
| --- | --- |
| **Dominion Public Building** | The [City heritage study](https://www.toronto.ca/legdocs/mmis/2016/te/bgrd/backgroundfile-86279.pdf#page=7) and [Front Street photographs](https://www.toronto.ca/wp-content/uploads/2024/03/94f7-G.3-Heritage-Impact-Assessment-Dominion-Public-Buildingreduced.pdf#page=34) show the arcaded walls and six-column entrance. The model follows the bend with a 25 m central pavilion, 21 m side roofs and 23 m street parapets. The old survey assigned 32 m to the entire site. |
| **Allen Lambert Galleria and Heritage Square** | [Santiago Calatrava’s project description](https://calatrava.com/index.php/projects/bce-place-galleria-heritage-square-toronto.html) gives a 130 × 14 × 27 m arcade and nine intersecting vaults over a 30 m square. The model includes the covered Bay Street approach and allows 32 m across the square including its enclosing walls. [Eight pairs of steel supports](https://jackrichardson.co.uk/portfolio-item/allen-lambert-galleria-calatrava-bce-place-toronto/) fork at 7 and 14 m. Only the adjoining low roofs come out of the survey. The two tall office buildings and their signs retain their original positions. |
| **Hockey Hall of Fame** | The [Hall’s architectural history](https://www.hhof.com/visit/essogreathallhistory.html) identifies the stone Hermes under the chimney and the interior stained glass. Both street porticos have pitched pediments above arched windows. A low octagonal roof light marks the Great Hall. |
| **Royal Bank Plaza** | City building 461263 contains the actual folds of both façades. The [tenant manual](https://royalbankplaza.com/wp-content/uploads/2026/05/RBP_TenantManual_R8.pdf#page=6) shows the opposing triangular towers, gold-bronze glass and tan granite. The main walls rise to 112 and 180 m, with rooftop equipment above. The central retail roof stays at 26 m. The day atlas uses the existing gold palette and highlight colours across the folds. Warm and cool groups of offices switch on in the night atlas. |

The Fairmont Royal York retains the wings, roof and sign from the station model. Its [well-known clock](https://www.fairmont.com/en/hotels/toronto/fairmont-royal-york/dining/clockwork-champagne-and-cocktails.bar.html) stands in the lobby.

## Source geometry and limits

[orbit_front_east.py](orbit_front_east.py) uses the [project survey and coordinate system](ORBIT-MAP.md). Building outlines include data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. The [Dominion outline](https://www.openstreetmap.org/way/31728090) and its [central](https://www.openstreetmap.org/way/303119588), [east](https://www.openstreetmap.org/way/963320223) and [west](https://www.openstreetmap.org/way/963320224) parts set the principal street edges. The [east](https://www.openstreetmap.org/way/963320228) and [west](https://www.openstreetmap.org/way/963320229) parapet strips supply the upper step. The [Galleria](https://www.openstreetmap.org/way/205385072) and [former bank](https://www.openstreetmap.org/way/62255416) use simplified ground plans fitted to the existing buildings.

Window and bay spacing, sculpture, signs, service equipment, roof lights and occupancy are illustrative. The geometry runs entirely from checked-in data. No imagery is bundled, and export makes no map requests.

The [checks](test_orbit_front_east.py) pack the actual quads and inspect their street clearance, roof seams, elevations, day and night atlas, and preservation of nearby buildings. Run from the repository root with the [renderer dependencies](../README.md).

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p test_orbit_front_east.py
```
