"""Two-way night traffic at the avenue's native 384 × 576 pixel scale."""

FPS = 30
FRAME_COUNT = 12 * FPS

# A vehicle and its headlight pool travel beyond the frame before wrapping.
OFFSCREEN = 88

# Each lane takes exactly twelve seconds to cover its own circuit. A shared
# speed within each lane preserves the spacing, including the northbound pair.
# Each car has a kind, a horizontal track, a starting ground pivot and a scale.
LANES = (
    (180, -752, (
        ("taxi", 174, 70, .95),
        ("coupe", 173, 209, .91),
        ("wagon", 175, 286, .98),
        ("ivory", 174, 502, .94),
    )),
    (0, 828, (
        ("teal", 209, 128, .91),
        ("delivery", 210, 337, .99),
        ("ivory", 211, 449, .94),
        ("coupe", 210, 636, .91),
        ("taxi", 209, -77, .95),
    )),
)


def traffic(frame: int) -> list[tuple[str, int, int, int, float]]:
    """Return (kind, screen x, ground y, yaw, scale) for each moving vehicle."""
    tick = frame % FRAME_COUNT
    cars = []
    for yaw, circuit, roster in LANES:
        displacement = tick * circuit // FRAME_COUNT
        for kind, x, start_y, scale in roster:
            y = (start_y + displacement + OFFSCREEN) % abs(circuit) - OFFSCREEN
            cars.append((kind, x, y, yaw, scale))
    return cars
