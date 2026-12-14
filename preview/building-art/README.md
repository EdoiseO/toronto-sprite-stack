# Office buildings in the miniature

[Building art manifesto](../../AGENTS.md#building-art-manifesto) · [Render a building](../../CONTRIBUTING.md#render-a-building) · [References for each address](../../source/toronto-railway-lands/LANDMARKS.md#td-terrace-at-160-front-west)

Use these paired player renders to judge a new building against its neighbours. Each pair holds the camera, time, weather and viewport fixed. The decisions concern the miniature. Verify the real building separately with daytime and after-dark references.

## Edge and window decisions

| Avoid | Keep |
| --- | --- |
| ![A ruler-straight roof on the earlier RBC stack](rbc-rim-avoid.jpg) | ![The same view of RBC with small steps in the rim, equipment and walls](rbc-rim-keep.jpg) |
| **A rotated box.** The artist drew 2 m cells along the street and turned the completed mesh. The long rim cuts a straight line across the frame, unlike the building behind it. | **A stepped silhouette.** Sample each floor at the city’s cell centres before joining the exposed faces. Follow the small steps past the two shields and around the roof. |
| ![Light wraps over the steps on TD Terrace, creating rows of bright zigzags](td-corner-avoid.jpg) | ![Short groups of lit windows end at each step on the same TD wall](td-corner-keep.jpg) |
| **Light around the turn.** One lamp on a projecting cell exposes two bright faces. Several together draw a zigzag across the office floors. | **A dark divider.** Give the corner its unlit glass colour. Seat the lamp on a free pane along the same wall and floor if there is room. Keep the narrow green architectural lights separate. |

Watch a slow turn. The roof steps should remain fixed to the building. Check the front, a shallow angle along the wall and the opposite side. A backing must reach the glass, and the outermost step must clear the whole symbol. If a sign crosses a fold, fit it to the available bay.

## RBC Centre · 155 Wellington West

| Avoid | Keep |
| --- | --- |
| ![Earlier night view with long, evenly spaced light bars and a bright vertical blue edge](rbc-night-avoid.jpg) | ![Revised night view with space around the rooms and a stronger blue at the crown](rbc-night-keep.jpg) |
| Long runs of windows merge into bars. The blue corner draws the eye all the way down to the lower wing. | Look at the lower wing separately. Short groups of warm and cool rooms leave dark glass between them. The blue crown and shields stay legible. |
| ![Earlier daylight view where the shaded wall reads as a single blue slab](rbc-day-avoid.jpg) | ![Revised daylight view with a darker side face, quiet bays and visible floor edges](rbc-day-keep.jpg) |
| The shaded glass and the strips between floors are close in value. The two walls blend together. | The darker Simcoe wall still shows each floor. The roof and the Wellington entrance stay in place. |

Most lit panes here belong to groups of two or three 2 m cells. That spacing fits this building. Use the neighbouring blocks to judge the size of the groups on another street.

## TD Terrace · 160 Front West

| Avoid | Keep |
| --- | --- |
| ![Earlier view of TD Terrace with continuous bright strips on the corner and long window bars](td-night-avoid.jpg) | ![Revised TD Terrace with short groups, darker floors and small green marks at the roof](td-night-keep.jpg) |
| Rows of lit rooms join up across the busiest parts of the tower. A pale edge competes with the roof. | A pair of dark floors below the upper terrace separates two busy groups. Keep the stepped roof, green signs and silver corner. |

TD still has more lit rooms than RBC. Check the tower [from Front Street](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=202,-289,136,16,25.8,387&boards=off), then [from the north](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=160,-320,119,159,29,520&boards=off). The dark floors are easier to see head-on.

## Repeat the comparison

Start the [local player](../../CONTRIBUTING.md#render-a-building) on port 8053. Use clear weather, Smooth quality and hidden boards. The examples use a 512 × 480 viewport at pixel ratio 1 on December 13, 2026 in Toronto.

| View | Camera in the player | Look for |
| --- | --- | --- |
| RBC roof · 13:00 | [Day](http://127.0.0.1:8053/#city?at=2026-12-13T18:00Z&pose=107,-335,162,147,29,116&boards=off) | Small steps along the parapet |
| TD corner · 19:10 | [Night](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=202,-289,151,57,26,164&boards=off) | A dark return at the end of each room |
| RBC · 13:00 | [Day](http://127.0.0.1:8053/#city?at=2026-12-13T18:00Z&pose=102,-335,105,159,29,258&boards=off) | The turn from light to shade |
| RBC · 19:10 | [Night](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=102,-335,105,159,29,258&boards=off) | The podium, upper rooms and blue screen |
| TD · 19:10 | [Night](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=202,-289,135,57,26,320&boards=off) | Dark gaps below the green crown |

Check the [full harbour](../../AGENTS.md#limit-the-work), a phone viewport and a slow turn as well. If another building hides a wall, show it from a second angle. Record what remains hidden.

## Before sharing a change

1. Save a baseline. Rebuild the actual player with the changed model. Check the two buildings together [by day](http://127.0.0.1:8053/#city?at=2026-12-13T18:00Z&pose=160,-320,119,159,29,520&boards=off) and [at night](http://127.0.0.1:8053/#city?at=2026-12-14T00:10Z&pose=160,-320,119,159,29,520&boards=off). At this distance TD should still read as the busier, curved tower and RBC as the quieter one with the blue screen.
2. For a new street, pick a comparable nearby block and repeat the [render checks](../../AGENTS.md#render-every-building-you-change). Include one paired view that makes the decision easy to see. Keep a note of any side with limited photographic evidence.
3. Run the [office tests](../../source/toronto-railway-lands/test_orbit_office_grid.py) and [mounted sign tests](../../clock/landmarks.test.cjs) from the repository root. Add a matching check when you extend the technique to another model. The recorded heights, room spacing and sign clearances here belong to these addresses.

```sh
python3 -m unittest discover -s source/toronto-railway-lands -p 'test_orbit_office_grid.py'
node --test clock/landmarks.test.cjs
```
