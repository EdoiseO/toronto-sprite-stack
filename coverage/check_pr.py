"""Read a GitHub PR merge commit from Git. Run this script from its first parent."""
import json
import os
from pathlib import Path
from urllib.parse import quote
import subprocess
import sys

import github_read
import grid
import rules


def git(*args):
    return subprocess.check_output(['git', *args])


def check(pr, *, structure_only=False):
    # No checkout, import, symlink resolution or shell evaluation of contributor files.
    parents = git('rev-list', '--parents', '-1', 'HEAD').decode().strip().split()
    if len(parents) != 3 or parents[2] != pr['head']['sha']:
        raise ValueError('Refresh the pull request against the current base')
    if pr['base']['ref'] != rules.BRANCH or pr['base']['repo']['full_name'] != rules.REPO:
        raise ValueError('Unexpected target repository or branch')
    if parents[1] != pr['base']['sha']:
        # The event may predate another PR merging. Trust the actual base
        # parent only if GitHub confirms it is the current target branch tip.
        latest = github_read.get('branches/' + quote(rules.BRANCH, safe=''))['commit']['sha']
        if parents[1] != latest:
            raise ValueError('Base branch advanced. Rerun against the latest GitHub merge result.')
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
        if not structure_only and not pr['draft']:
            reviews = list(github_read.pages(f'pulls/{int(pr["number"])}/reviews'))
    return rules.verify(before, after, paths, pr, winners, reviews, rules.now(),
                        structure_only=structure_only)


if __name__ == '__main__':
    try:
        event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
        message = check(event['pull_request'], structure_only=os.getenv('GITHUB_EVENT_NAME') == 'pull_request')
        print(message)
        if summary := os.getenv('GITHUB_STEP_SUMMARY'):
            with open(summary, 'a', encoding='utf-8') as out:
                print(message, file=out)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Coverage check failed: {exc}')
