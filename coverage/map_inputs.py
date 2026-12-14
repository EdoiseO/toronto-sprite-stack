"""Fingerprint the local files that determine the north-up image and search index."""
from hashlib import sha256

import grid

INPUTS = (
    'coverage/render.py', 'clock/data/orbit.json', 'clock/data/orbit.gz',
    'clock/data/orbit-ground.png', 'clock/data/orbit-water.png', 'clock/data/orbit-day.png',
    'clock/data/streets.json', 'clock/places.js', 'clock/landmarks.js',
    'source/toronto-railway-lands/district_blocks.py', 'preview/tools/street-review.cjs',
)


def fingerprint():
    digest = sha256()
    for name in INPUTS:
        data = (grid.ROOT / name).read_bytes()
        if name.endswith(('.json', '.js', '.py', '.cjs')):
            data = data.replace(b'\r\n', b'\n')
        digest.update(sha256(data).digest())
    return digest.hexdigest()
