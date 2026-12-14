"""Read a GitHub PR merge commit from Git. Run this script from its first parent."""
import json
import os
from pathlib import Path
import subprocess
import sys

import github_read
import grid
import rules


def git(*args):
    return subprocess.check_output(['git', *args])


def check(pr):
    # No checkout, import, symlink resolution or shell evaluation of contributor files.
    parents = git('rev-list', '--parents', '-1', 'HEAD').decode().strip().split()
    if parents[1:] != [pr['base']['sha'], pr['head']['sha']]:
        raise ValueError('Refresh the pull request against the current base')
    if pr['base']['ref'] != rules.BRANCH or pr['base']['repo']['full_name'] != rules.REPO:
        raise ValueError('Unexpected target repository or branch')
    paths = git('diff', '--no-renames', '--name-only', '-z', 'HEAD^1', 'HEAD')
    paths = [os.fsdecode(p) for p in paths.split(b'\0') if p]
    before = grid.parse(git('show', 'HEAD^1:' + rules.REGISTER))
    raw = git('show', 'HEAD:' + rules.REGISTER)
    after = grid.parse(raw)
    grid.check(after)
    if grid.encode(after).encode() != raw:
        raise ValueError('Keep one blank line between GeoJSON features')
    winners, reviews = {}, []
    if rules.REGISTER in paths:
        _, winners = github_read.live(before, pr, after)
        if not pr['draft']:
            reviews = list(github_read.pages(f'pulls/{int(pr["number"])}/reviews'))
    return rules.verify(before, after, paths, pr, winners, reviews, rules.now())


if __name__ == '__main__':
    try:
        event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
        print(check(event['pull_request']))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Coverage check failed: {exc}')
