"""Read the ledger and pending changes from GitHub. Never run a contributor's code."""
from functools import lru_cache
import json
import os
import re
import shutil
import subprocess
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import grid
import rules


@lru_cache(None)
def signed_in():
    """Keep credentials in GitHub CLI. No token export or local credential files."""
    if not shutil.which('gh'):
        return False
    try:
        return subprocess.run(['gh', 'auth', 'status', '--hostname', 'github.com'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=15).returncode == 0
    except subprocess.TimeoutExpired as exc:
        raise OSError('GitHub sign-in check timed out') from exc


def get(path, raw=False):
    headers = {'Accept': 'application/vnd.github.raw+json' if raw else 'application/vnd.github+json',
               'User-Agent': 'TorontoSpriteStackCoverage'}
    if token := os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    elif signed_in():
        try:
            result = subprocess.run(['gh', 'api', '--hostname', 'github.com', '-H',
                                     'Accept: ' + headers['Accept'], f'repos/{rules.REPO}/{path}'],
                                    capture_output=True, timeout=25)
        except subprocess.TimeoutExpired as exc:
            raise OSError('GitHub request timed out') from exc
        if result.returncode:
            if b'HTTP 404' in result.stderr:
                raise HTTPError(path, 404, 'Not Found', {}, None)
            if any(code in result.stderr for code in (b'HTTP 403', b'HTTP 429', b'HTTP 5')):
                raise OSError('GitHub refused the request or is unavailable. Wait and retry.')
            raise OSError('Cannot read from GitHub. Check gh auth status and retry.')
        return result.stdout if raw else json.loads(result.stdout)
    req = Request(f'https://api.github.com/repos/{rules.REPO}/{path}', headers=headers)
    with urlopen(req, timeout=15) as response:
        return response.read() if raw else json.load(response)


def pages(path, **params):
    page = 1
    while True:
        batch = get(path + '?' + urlencode(dict(params, per_page=100, page=page)))
        if not isinstance(batch, list):
            raise ValueError('Expected a page of GitHub results')
        yield from batch
        if len(batch) < 100:
            break
        page += 1


def snapshot(ref):
    return grid.parse(get('contents/' + rules.REGISTER + '?' + urlencode({'ref': ref}), raw=True))


def head(pr):
    sha = pr['head']['sha']
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('Invalid PR revision')
    try:
        return snapshot(sha)
    except HTTPError as exc:
        exc.close()  # Repeated map refreshes must release failed responses too.
        if exc.code == 404:
            return None  # That PR removed the ledger. It cannot reserve a tile.
        raise
    except (ValueError, UnicodeError):
        return None


def live(base=None, current=None, proposed=None):
    if base is None:
        base = snapshot(rules.BRANCH)
    grid.check(base)
    pulls = list(pages('pulls', state='open', base=rules.BRANCH))
    if current:
        actual = next((p for p in pulls if p['number'] == current['number']), None)
        if (not actual or actual['head']['sha'] != current['head']['sha']
                or actual['body'] != current['body'] or actual['draft'] != current['draft']):
            raise ValueError('The pull request changed. Check the newest run.')
    def read_head(pr):
        return proposed if current and pr['number'] == current['number'] else head(pr)
    return rules.pending(base, pulls, read_head, rules.now())
