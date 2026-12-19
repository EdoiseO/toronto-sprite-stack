# Bathurst Quay Common and Ireland Park

`orbit_bathurst.py` supplies the rotating camera with the restored Canada Malting
elevators at 5 Éireann Quay, the Corleck at 3 Éireann Quay, the Ireland Park
memorial and the City Waterfront Building. Their positions come from the City
Building Outline rings already bundled in `district_extension`. The ferry slip,
airport, waterfront trail and nearby apartments retain their own geometry.

## Replacing the survey blocks

The coarse survey assigned 52–62 m roof heights to almost the entire elevator
complex, including a narrow former connection across today's footpath. The two
banks have different profiles. Toronto's [heritage designation, pages 3–4](https://www.toronto.ca/wp-content/uploads/2017/11/9766-cp-bathurst-quay-neighbourhood-plan-5-eireann-quay-by-law.pdf#page=3)
describes 15 exposed circular bins in the 1929 bank, rising 30.48 m, and 14 bins
behind a solid rectangular shell in the 1944 bank, rising 38.1 m. The taller
sections in the model are distribution galleries and narrow headhouses. The
[restoration walkthrough](https://urbantoronto.ca/news/2024/07/peek-inside-canada-malting-silos-bathurst-quay-revitalization.56491)
shows why there is now a passage through the middle.

Positions below are east and south in metres from the CN Tower. Plan envelopes
use the local quay axes at −32°. Heights of galleries, equipment and individual
towers are miniature estimates based on the survey and the restoration images.

| City owner | Element | Centre x, y | Width × depth | Height |
| --- | --- | --- | --- | --- |
| 460649 | South bank | −716.3, 851.3 | 25 × 39.5 | 30.5, central gallery 37 |
| 460649 | South headhouse | −728.7, 830.4 | 9.5 × 12.2 | 54.4 |
| 951574 | North bank | −745.9, 790.7 | 12 × 39 | 38.1, upper gallery 46 |
| 460649 / 951574 | North headhouse | −731.7, 809.6 | 8 × 8 | 62.1 |
| 460651 | West offices | −776.9, 913.3 | 17.5 × 11 | 9 |
| 460651 | East hall | −761.2, 903.5 | 19.5 × 12 | 10 plus terrace |
| 460650 | Small east wing | −747.6, 897.4 | 8 × 6.5 | 9.4 |
| 460656 | Waterfront Building | −802.4, 743.2 | 44.5 × 85.5 tapered | 14.5 plus plant |

## Surfaces and lighting

The curved bank follows a single scalloped perimeter. Each arc ends at the next
bin's intersection, so there are no overlapping cylinder skins. Local bin centres
relative to the bank centre use a spacing of 8.25 m across and 7.75 m along,
with 4.25 m radii. The `malt` material covers only the exposed vertical surfaces
from 1 to 30.5 m. The plinth, scalloped lid, equipment, north bank and surrounding
buildings use `public`. Both long northern faces carry dark, non-emissive
pixel lettering, following the [architects’ restoration account, pages 65–68](https://www.toronto.ca/wp-content/uploads/2025/07/9685-city-planning-tuda-2025-all-submission-part-1.pdf#page=65).

The [neighbourhood association’s lighting demonstration](https://www.bqna.ca/post/canada-malting-silos-ambient-lighting-demonstration)
documents several test colours, including green, and an intended 11 pm cutoff
for the south bank. The [City’s opening announcement](https://www.toronto.ca/news/city-of-toronto-unveils-bathurst-quay-common-a-new-waterfront-oasis/)
confirms architectural lighting. Neither source provides a current nightly
colour calendar. The model's lighting is an interpretation.

## Smaller landmarks

- [The Corleck](https://corleck.ca/) retains the former administration building.
  The miniature shows its buff masonry, stepped entrance, two office floors,
  taller event glazing, curved stair returns and rooftop terrace.
- [Kearns Mancini’s Ireland Park](https://kmai.com/projects/ireland-park/) and
  the [Canada Ireland Foundation’s account](https://irishfaminestories.ca/en/about_ireland_park)
  inform the split limestone memorial, translucent beacon and five small bronze
  silhouettes. Their arrangement within the park and proportions are approximate.
- The [Waterfront Neighbourhood Centre facility study](https://waterfrontnc.ca/wp-content/uploads/2018/10/WNC_Facility-Needs-Assessment-2018.pdf#page=12)
  places the centre and child care on the first floor, with schools above. Its
  brick piers and mural panels are simplified here. Rows of roof panels represent
  the [100 kW solar retrofit](https://www.toronto.ca/services-payments/water-environment/environmentally-friendly-city-initiatives/greening-city-operations/green-city-buildings/city-waterfront-building-627-635-queens-quay-w/).
  The layout of individual panels is illustrative.

Run `python3 -m unittest test_orbit_bathurst` from this directory to check the
replacement bounds, open passage, bank arcs, paired materials, two painted
inscriptions and clearances from neighbouring parcels and infrastructure.
