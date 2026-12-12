# Toronto Sprite Stack

[![Open the interactive Railway Lands player. The city cycles through dusk, rain, snow and sunrise as the Rogers Centre roof closes and reopens.](preview/Toronto-cycle.webp)](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site)

**[Open the interactive player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site)** · [Watch all 18 weather presets](preview/README.md)

Click the animation to open the private preview in your browser. Drag the timeline to change Toronto time, then open **Clear skies** to choose the weather. Use **Bookmarks** to save a favourite time and weather combination in this browser. Only the owner can access the player through ChatGPT sign-in.

## Toronto solar clock · Experimental

The 20-second loop combines a game day with a few weather studies. **Live** returns the player to the current time in Toronto.

[Watch a June game day in 40 seconds](preview/Toronto-game-day.mp4) · [Full weather video](preview/Toronto-weather.mp4) · [Player and renderer notes](clock/README.md)

**Game day** shows the roof opening, the sunset over the Railway Lands and the roof closing after an estimated game. **Roof replay** lets you inspect the moving panels at any hour.

**Toronto now** connects to [Open-Meteo](https://open-meteo.com/en/docs) for the current weather estimate at the Railway Lands. The roof and traffic are illustrative.

For the offline version, run `python3 clock/build.py` from the repository root and open `clock/Toronto.html`.

The solar clock uses the original camera, building survey and moving sprites. The portfolio window stays separate. The files below remain available for the approved Figma prototype.

## Explore the skyline · Desktop and mobile

[![White corner icon and expanded Explore the skyline label](preview/Skyline-button.png)](skyline/README.md)

Tap the white corners to reveal **Explore the skyline**. Tap again to hide the marketplace and see the city. Desktop shows the full scene. On a phone the CN Tower and Rogers Centre stay in view when you rotate. The camera saves a clean PNG of the current view.

[Watch the transition](preview/Explore-the-skyline.mp4) · [Build both viewers](skyline/README.md) · [Mobile artwork](skyline/mobile) · [Rebuild the README loops](preview/tools/README.md)

## Student Market · v1.0.0

This scene uses stacked sprites to show Toronto’s Railway Lands from above in Phillip Onofua’s portfolio. The fixed camera keeps the CN Tower and Rogers Centre in frame as the tower changes colour, trains pass and traffic moves through the city.

![Toronto at midnight with the CN Tower, Rogers Centre and the financial district](assets/Toronto-midnight.png)

## Use the artwork

| File | Use |
| --- | --- |
| [Midnight PNG](assets/Toronto-midnight.png) | Night background and animation poster |
| [Daylight PNG](assets/Toronto-daylight.png) | Day background at the same camera position |
| [Animated GIF](assets/Toronto-lights.gif) | 16.5-second loop used in the Figma prototype |
| [City MP4](assets/Toronto-motion.mp4) | Clean 16.5-second animation at 16 fps |
| [Student Market preview](preview/Student-Market-shadows.mp4) | Animation with the marketplace window in place |

The four city assets are 2320 × 1316. All share the same framing. Keep the marketplace window on a separate layer so its link and size remain editable. The preview shows the desktop composition at 1160 × 658.

## Recreate the portfolio layout

[Open the Student Market design in Figma](https://www.figma.com/design/RYtaMatsm0ejS71YcamffN/Phillip-Onofua-Portfolio-Directions?node-id=498-11051)

| Placement in pixels | Desktop | Mobile |
| --- | --- | --- |
| Hero size | 1160 × 658 | 346 × 208 |
| City size | 1160 × 658 | 366.69 × 208 |
| City origin | (0, 0) | (−4.48, 0) |
| Browser width | 568 | 170 |
| Browser origin | (296, 119.56) | (88, 39.58) |

Use the same crop for all three states. The prototype starts at midnight, changes to the animated scene after four seconds and returns to the still after 15 seconds of animation. Tapping the city switches between day and night. The marketplace window opens the live project.

## Edit or render the scene

Open the [renderer instructions](source/README.md) for dependencies, camera settings and lighting controls. The two source directories share code. Keep them together. The saved artwork is ready for reuse without rendering. Within the source tree, older review images support the original scene tools.

To render just the stills from the repository root after installing the dependencies, run

```sh
cd source
python3 toronto-railway-lands/city_motion.py --daylight --stills-only --output wide
```

The `v1.0.0` tag preserves the approved night shadows, detailed skyline and matching day view. Verify the packaged files from the repository root on macOS with `shasum -a 256 -c SHA256SUMS`.

## Credits

Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. See [sources and credits](source/Sources%20and%20credits.md) for the full attribution.
