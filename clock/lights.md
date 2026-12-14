# Toronto at night

Open **Lights**, choose the CN Tower, the observation deck, the harbour or the current camera, then choose a date. **Current view** keeps the framing, including Classic. Selecting **Fireworks** takes you to the inner harbour. The clock and weather controls still work. **Live** returns to Toronto's current time.

## CN Tower

The [CN Tower describes separately addressable fixtures and lights that come on at sunset](https://www.cntower.ca/lighting-schedule/lighting-information). The model eases in its illuminated palette as the sun sinks below the horizon. The shaft, radome, restaurant, SkyPod and antenna retain their own materials. The tower's running lights and the red tips on the other towers remain visible during a colour change.

In the rotating view, follow the warm squares in the gaps between the three concrete arms. These are the six elevator cars. The taller coloured strips are [programmable fixtures along the elevator shafts](https://www.colorkinetics.com/global/showcase/cntower). They can change colour while the cars stand still. The stepped concrete picks up less colour than the observation ring. The entrance and the restaurant windows keep their own warm light.

The [ride to the main observation level](https://www.cntower.ca/explore-the-tower) takes 58 seconds. The animation allows three seconds to reach speed and three to slow down within that interval. Each car waits four seconds before turning around. The starts, stops and stagger between cars are illustrative. The pod hides the last part of the climb. Classic retains its original baked cars.

The table in [solar.js](solar.js) contains a selection from the [published 2026 lighting calendar](https://www.cntower.ca/lighting-schedule), checked on December 13. The colour combinations are dated to a single year. The previous evening's theme continues past midnight until dawn. Unlisted nights use the artwork's rose shaft with ice blue trim. The division of colours across the structure, exact shades and motion are interpretations.

| Toronto evening | Colour |
| --- | --- |
| Nov 30 | Periwinkle |
| Dec 1 and 13 | Red |
| Dec 3 | Purple |
| Dec 4 and 21 | Blue and white |
| Dec 6 | Purple and white |
| Dec 10 | Blue |
| Dec 12 | Light blue and purple |
| Dec 25 | Red, white and green |
| Dec 26 | Red, black and green |
| Dec 31 | Rainbow |

The [lighting policy](https://www.cntower.ca/lighting-schedule/lighting-requests) describes a show on the hour and a rainbow on the half-hour. The player uses a soft ten-minute chase and a five-minute rainbow. The rainbow duration is a design choice. The policy treats first home playoff games, series finals and prior commitments separately. The game's regular-season schedule therefore controls the stadium lighting only. No playoff lighting is inferred.

## Downtown

- The Rogers Centre roof takes on violet light at night and shifts towards blue on game dates during the modelled pre-game and game period. Each leaf receives light in its current position. The concrete drum and entrances have separate washes. See [the stadium photographs in Sika's project history](https://usa.sika.com/content/dam/dms/us01/m/Final-50-Year-Sarnafil-Anniversary-Book.pdf#page=63).
- In 3D, Scotiabank Arena's west screen and perimeter bands use a multicolour mosaic on ordinary dates, blue for Leafs games and red and black for Raptors games. [The arena's signage policy](https://www.scotiabankarena.com/venue-information/about/exterior-signage) specifies these colours and explains why it does not publish its special events calendar. The model uses [the projected game windows](board.md), including when event boards are hidden.
- In 3D, one stepped line of cool light traces the diamond folds at 81 and 141 Bay. It comes on at sunset and reaches full brightness when the sun is 6° below the horizon. Only the window groups dim with office occupancy. The inset wall above each lower roof stays dark. Classic keeps the earlier grazing light inspired by [GVA Lighting's installation](https://gvalighting.com/portfolio-items/cibc-square-toronto-on-canada/). Selected residential crowns use warm edges inspired by [CityPlace's Warm by Night](https://saco.com/wp-content/uploads/2016/01/Shockwave-Brochure-2015.pdf#page=16). Other crown colours are artistic choices.
- Window colour and occupancy vary by building and floor. Office windows tend cooler, residential windows tend warmer and Royal Bank Plaza keeps its gold. Antenna lights and the six CN Tower elevator cars run on the animation clock.
- Both cameras use the colour programme in [render.js](render.js). The 3D view applies it to the individual materials in [orbit.glsl](orbit.glsl). Classic changes the tower at compositing time, so a moving ribbon does not require recalculating the solar field. The 3D mirror uses the current camera, geometry, roof position and lighting.

## Midnight

Toronto's [2026 New Year's Eve programme](https://www.toronto.ca/explore-enjoy/festivals-events/new-years-eve/) announces a ten-minute midnight display over the inner harbour. From 00:00 through 00:09 Toronto time on January 1, 2027, the scene adds illustrated sky bursts and moving water reflections. Use **Lights → Fireworks** for a replay. Pausing freezes the scene, including the particles. Locations, colours and patterns are invented for the miniature.
