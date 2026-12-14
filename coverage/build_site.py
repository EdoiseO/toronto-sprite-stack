"""Export the map, read-only public GitHub reader and matching player to a static site."""
import argparse
from pathlib import Path
from shutil import copyfile

import grid
import map as viewer


def build(destination):
    if not viewer.current():
        raise ValueError('The map inputs changed. Run python3 coverage/render.py first.')
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError('Use an empty output folder so no stale or unrelated files are published.')
    # Package the checked-in rows as an explicitly labelled fallback only.
    shell = viewer.page(viewer.read_board(False), hosted=True)
    viewer.build_player(destination / 'player')
    copyfile(grid.HERE / 'toronto.webp', destination / 'toronto.webp')
    (destination / 'index.html').write_bytes(shell)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    build(parser.parse_args().destination)
