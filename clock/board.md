# Event boards

Open **Events** and select **June game preview** for Yankees at Blue Jays on June 12, 2026. **Pixel bubble** shows the visitor on the left, Toronto on the right and a bouncing baseball, basketball or sliding puck below **VS**. **Compact** keeps the marks and team codes in a shorter bubble. Concerts get an equalizer. Open a bubble with a click, tap, Enter or Space to choose another event.

**Schedule** shows both team marks in every matchup. Open **Teams** to filter clubs by league or name. Select a club to see its Toronto fixtures. The sliders button controls board visibility, style and confetti. Use the arrow beside a fixture to open the official event details.

Search by opponent, home team, artist or league. With no search term, the list starts on the selected date. During a search any earlier matches follow under their own heading. Try **Miami Marlins**, **MLB BAL**, **Raptors**, **Marlies** or **Trans Siberian**. Enter opens the first result. Use the venue selector to isolate concerts at one building.

Scotiabank Arena has both [December 29 orchestra performances](https://www.scotiabankarena.com/events/detail/trans-siberian-orchestra-2), two dates for [Gracie Abrams](https://www.scotiabankarena.com/events/detail/gracie-abrams), [Konstantinos Argiros](https://www.scotiabankarena.com/events/detail/konstantinos-argiros) and [Sam Fender](https://www.scotiabankarena.com/events/detail/sam-fender). February 19, 2027 has a concert at each venue. Select either and switch to Harbour to see both.

Each venue gets one board. When two would overlap, the selected fixture takes priority. When a bubble approaches the CN Tower or a camera control, it slides sideways while its pointer stays over the same venue. Close crops can trigger Compact or hide the board. On a narrow Classic view the stadium badge leaves the CN Tower visible. The train camera and the New Year fireworks keep upcoming boards out of view. Pausing motion freezes the bob and the animation inside the board. Reduced motion starts paused.

## Scores

[**Scores**](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/#scores) shows the last started home matchup for each of the Maple Leafs, Raptors and Blue Jays in the loaded schedule. A click opens its venue. The visitor is always on the left. **Live** uses a recent score report, with period, quarter or inning where available. **Final** keeps the result after the estimated game window, including overnight until 06:00 Toronto time for late starts. Older games are available in the schedule. Selecting an event before its start, using the time slider or running a tour plays a separate illustration. **Projected** describes that estimated time window or a game without a confirmed status.

On the web, the clock checks today’s Toronto home dates on load, including games added since the snapshot. It checks active games roughly every 30 seconds. Browsing **Scores** also loads the most recent home fixture for each league. **Refresh** requests an update. Finished games stop polling. Delays and suspensions back off, hidden tabs stop, and failures retry with increasing delays. After two minutes unconfirmed in-game numbers are labelled **Last score**. A final is never replaced by an older live response. League feeds can lag behind play. Game times use Toronto civil dates, even across UTC midnight. Doubleheaders use separate MLB game IDs.

The sliders button controls **Automatic scores** for this browser. Standalone files start with automatic checks off. With updates off, **Refresh** is still available. The schedule, artwork, roof and sample game continue to work offline. Confetti illustrates an active baseball game under an open roof. It does not identify a scoring play.

### Deploy and verify

Run `python3 clock/build.py --worker dist` to build `dist/client` and `dist/server/index.js`. Serve the client files at the web root and route `GET /api/scores/{NHL|NBA|MLB}/YYYY-MM-DD` to the Worker. Static exports and the local player read that path at the [public player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site). A Worker build reads it from its own origin. No player API key or account is required.

The [score service](score-worker.mjs) uses the [NHL scoreboard](https://api-web.nhle.com/v1/score/2026-12-13), [ESPN NBA](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261207), [MLB Stats API](https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&hydrate=team,linescore&date=2026-09-27) and [ESPN NHL backup](https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates=20261213). It accepts only the three leagues and an ISO date, discards other clubs’ fixtures and sends no viewer cookies or authorization to the providers. A shared edge cache can retain active answers for 15 seconds and finals for five minutes. Providers may change format or availability. No continuous feed, score history database or push notifications run in the background.

Run `node --test clock/scores.test.cjs clock/scene.test.cjs` to exercise the providers, status transitions, venue filtering, interruptions, retries and late games. With Playwright available, `node preview/tools/score-check.cjs dist/client` uses controlled responses to check the real board and the phone layout, including recovery after a failed refresh.

## Team artwork and portfolio exports

The [public player](https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site) uses team marks belonging to their respective clubs and leagues. No endorsement or redistribution licence is implied. For a portfolio export without the league artwork, run `python3 clock/build.py --no-crests` or `python3 clock/build.py --web --no-crests PATH`. These builds omit both logo sheets. Pixel bubble uses original jersey sprites above the team abbreviations. Compact uses abbreviations. Team names and fixture links remain available.

The [offline artwork](crests.js) includes 30 MLB, 30 NBA and 32 NHL marks plus the Marlies and Belleville Senators for the [Dec 27 AHL game](https://www.scotiabankarena.com/events/detail/toronto-marlies-vs-belleville-senators-7). Both the 22 × 22 and 54 × 54 sheets are rendered from league and team artwork, including the [Marlies site](https://www.marlies.ca/). Choose a game and reopen **Events** to inspect the two featured team marks at 54 pixels.

Game boards sample the detailed sheet at 44 or 33 pixels in Pixel bubble and 24 or 18 pixels in Compact. Tiny Classic badges use the smaller sheet. Each larger sprite averages 100 samples per pixel. Selective edge lighting keeps dark marks distinct from navy and leaves the Raptors’ three claw cuts transparent. Use these as small score graphics. They are not production brand artwork.

| League | Club schedule | Example source artwork | Usage terms |
| --- | --- | --- | --- |
| MLB | [Blue Jays](https://www.mlb.com/bluejays/schedule) | [Toronto cap](https://www.mlbstatic.com/team-logos/team-cap-on-dark/141.svg), [Baltimore](https://www.mlbstatic.com/team-logos/team-cap-on-dark/110.svg), [Miami](https://www.mlbstatic.com/team-logos/team-cap-on-dark/146.svg), [solid orange Mets cap](https://www.mlbstatic.com/team-logos/team-cap-on-light/121.svg) | [MLB](https://www.mlb.com/official-information/terms-of-use) |
| NBA | [Raptors](https://www.nba.com/raptors/schedule) | [Toronto primary for dark backgrounds](https://cdn.nba.com/logos/nba/1610612761/primary/D/logo.svg) | [NBA](https://www.nba.com/termsofuse) |
| NHL | [Maple Leafs](https://www.nhl.com/mapleleafs/schedule) | [Toronto dark variant](https://assets.nhle.com/logos/nhl/svg/TOR_dark.svg) | [NHL](https://www.nhl.com/info/terms-of-service) |

## Refresh and verify

The ordinary player build uses the checked-in sheets. To refresh the art, run `node preview/tools/crests.cjs` with Node.js including `zlib.crc32`, curl, Playwright and Chromium available. Add `--mlb` to refresh only the 30 large baseball sprites, or `--arena` for the 62 large arena sprites and 14 selected small marks. Use `--ahl` to update both Marlies and Senators sprites. Each option preserves all other sprites pixel-for-pixel. Set `CHROMIUM_PATH` to select a local browser. This optional network operation follows the [team-to-source mapping](../preview/tools/crests.cjs), keeps the source SVGs in memory and writes the atlas only after every mark renders. The league and team code together identify each sprite. Unknown opponents fall back to jersey art and abbreviations.

For a [standalone inspection page](../preview/tools/proof-crests.cjs), run `node preview/tools/proof-crests.cjs ../Toronto-scoreboard.html`. Select a league, then a team. The page shows all 94 marks at seven display sizes. For a close look at individual sprites, add `#MLB:BAL`, `#MLB:MIA` or `#NBA:TOR` to the file address.

Run `node --test clock/crests.test.cjs clock/scene.test.cjs` to check fixture coverage, transparency, contrast, Baltimore’s eyes, Miami’s fin and sweep, the Raptors’ silhouette and three claw openings, placement, collisions, venue selection and status handling. To see simultaneous boards, select the February 12, 2027 concert and switch to Harbour.
