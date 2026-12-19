"""Keep building use beside the model that owns it.

The static shadow prefix is stable-sorted. Make compact runs in that prefix
without changing survey-reader role 1, face addresses, poses or texture sizes.
"""
from contextlib import contextmanager

import numpy as np


@contextmanager
def facade(mesh, use):
    """Collect a single building or a group sharing the same window types."""
    first = len(mesh.chunks)
    yield
    if len(mesh.chunks) == first:
        return
    if not hasattr(mesh, 'facades'):
        mesh.facades = []
    mesh.facades.append((first, len(mesh.chunks), use))


def surface_runs(mesh, city):
    """Return [first quad, exclusive end, use] after the stable layer sort."""
    boundaries = np.cumsum([0] + [len(part) for part in mesh.chunks])
    positions = np.empty(len(city)+1, np.int32)
    positions[0] = 0
    np.cumsum(city, out=positions[1:])
    runs = []
    for a, b, use in getattr(mesh, 'facades', ()):
        # Clock faces are part of the wall batch but retain their own shader.
        if any(((part['role'] != 1) & (part['role'] != 16)).any()
               for part in mesh.chunks[a:b]):
            raise ValueError(f'{use} also tagged non-building surfaces')
        first, stop = [int(positions[boundaries[k]]) for k in (a, b)]
        if runs and runs[-1][1] > first:
            raise ValueError('Overlapping façade runs')
        if runs and runs[-1][2] == use and runs[-1][1] == first:
            runs[-1][1] = stop
        else:
            runs.append([first, stop, use])
    return runs
