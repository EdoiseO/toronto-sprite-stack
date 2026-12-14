"""One set of claim and review rules for the map, local helper and read-only CI."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import re

import grid

REPO = 'EdoiseO/toronto-sprite-stack'
BRANCH = 'feature/toronto-coverage-map'
APPROVER = 'EdoiseO'
TERM = timedelta(days=14)
REGISTER = 'coverage/tiles.geojson'
ACTIVE = ('claimed', 'in-review')
OUTCOMES = ('ok', 'needs-work', 'approved')


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def records(data):
    return {f['id']: f['properties'] for f in data['features']}


def expired(p, at):
    return (p['status'] == 'claimed' and p['pr'] is None
            and at >= grid.timestamp(p['claimed_at']) + TERM)


def release_expired(data, at):
    """Work on a copy for a view. Keep the finding even if its owner has left."""
    for p in records(data).values():
        if expired(p, at):
            # A historical observation is not a verdict on the current artwork.
            # Closing a linked draft instead reveals its original merged row.
            p.update(status='unreviewed', owner=None, claimed_at=None)


def names(body, label):
    lines = [line for line in (body or '').splitlines() if line.startswith(label + ':')]
    if not lines and label == 'Landmarks':
        return []
    if len(lines) != 1:
        raise ValueError(f'Include exactly one line starting "{label}:"')
    value = lines[0].split(':', 1)[1].strip()
    if value.lower() == 'none':
        return []
    ids = value.replace(',', ' ').split()
    if not ids or len(set(ids)) != len(ids):
        raise ValueError(f'List each {label.lower()} ID once or write none')
    return ids


def selection(body, rows):
    tiles, sites = names(body, 'Tiles'), names(body, 'Landmarks')
    for t in tiles:
        if t not in rows or 'surface' not in rows[t]:
            raise ValueError(f'Unknown tile {t!r}')
    for site in sites:
        home = rows.get(site, {}).get('home_tile')
        if not home or home not in tiles:
            raise ValueError(f'Include the home tile for {site!r}: {home or "unknown landmark"}')
    return tiles, sites


def scene_file(path):
    if path.lower().endswith(('.md', '.txt', '.rst')) or path.endswith('.test.cjs'):
        return False
    return (path.startswith(('source/', 'clock/', 'skyline/', 'assets/')) or
            path.startswith('preview/') and not path.startswith('preview/tools/'))


def changed(before, after):
    """Compare the exact merge result with its first parent, including deletions."""
    grid.check(before)
    grid.check(after)
    found = set()
    for old, new in zip(before['features'], after['features']):
        if old == new:
            continue
        key = old['id']
        previous, current = old['properties'], new['properties']
        if (old['geometry'] != new['geometry'] or
                any(current[k] != previous[k] for k in current if k not in grid.INITIAL)):
            raise ValueError(f'{key}: keep scene metadata separate from a contribution')
        found.add(key)
    return found


def check_candidate(p, pr):
    """Bind a pending row to GitHub's identity and clock, including first push."""
    if p['status'] == 'unreviewed':
        raise ValueError('A claim cannot reset a row')
    if p['pr'] != pr['number']:
        if not (pr['draft'] and p['status'] == 'claimed' and p['pr'] is None):
            raise ValueError(f'{p["id"]}: link the current PR number')
    if 'home_tile' in p or p['status'] not in ACTIVE:
        return
    if p['owner'].casefold() != pr['user']['login'].casefold():
        raise ValueError(f'{p["id"]}: owner must match the PR author')
    delta = grid.timestamp(pr['created_at']) - grid.timestamp(p['claimed_at'])
    if (p['pr'] and delta) or not -timedelta(minutes=5) <= delta < TERM:
        raise ValueError(f'{p["id"]}: use the PR creation time or renew the unlinked claim')


def pending(data, pulls, read_head, at):
    """Show only matching rows from open PRs. Never copy proposed approvals as final."""
    live = deepcopy(data)
    release_expired(live, at)
    rows = records(live)
    winners = {}
    for pr in sorted(pulls, key=lambda p: (p['created_at'], p['number'])):
        try:
            tiles, sites = selection(pr['body'], rows)
        except ValueError:
            continue  # No valid declaration, no reservation.
        if not tiles or any(t in winners for t in tiles):
            continue
        # A network failure must propagate. Offline maps cannot promise availability.
        snapshot = read_head(pr)
        try:
            grid.check(snapshot)
            proposed = records(snapshot)
            for key in tiles + sites:
                p = proposed[key]
                # Initial draft claims leave optional landmark rows alone.
                if key in sites and pr['draft'] and p == rows[key]:
                    continue
                check_candidate(p, pr)
                if key in tiles and rows[key]['status'] in ACTIVE and rows[key]['pr'] != pr['number']:
                    raise ValueError('Existing reservation')
        except (ValueError, KeyError):
            continue
        for key in tiles + sites:
            p = rows[key]
            if key in tiles:
                winners[key] = pr['number']
                p.update(owner=pr['user']['login'], claimed_at=pr['created_at'])
            if key in sites and pr['draft'] and proposed[key] == p:
                continue
            p.update(status='claimed' if pr['draft'] and key in tiles else 'in-review',
                     pr=pr['number'])
    return live, winners


def review_ok(pr, reviews, owners):
    """The latest decisive review must attest to this exact revision."""
    banned = {name.casefold() for name in owners if name}
    banned.add(pr['user']['login'].casefold())
    if APPROVER.casefold() in banned:
        return False
    decision = None
    for review in sorted(reviews, key=lambda r: r['id']):
        if (review['user']['login'].casefold() == APPROVER.casefold()
                and review['state'] in ('APPROVED', 'CHANGES_REQUESTED', 'DISMISSED')):
            decision = review
    if not decision or decision['state'] != 'APPROVED' or decision['commit_id'] != pr['head']['sha']:
        return False
    # The player's Bookmarks link uses URLSearchParams, which escapes pose commas.
    lines = {line.strip().casefold().replace('%2c', ',')
             for line in (decision['body'] or '').splitlines()}
    return ('manifesto: checked' in lines and 'phone: 346x208 day and night' in lines
            and any(re.fullmatch(r'scene: #(city|harbour|portfolio)\?(?:[^ ]*&)?pose='
                                 r'(?:-?\d+(?:\.\d+)?,){5}\d+(?:\.\d+)?(?:&[^ ]*)?', line)
                    for line in lines))


def verify_refresh(before, after, paths, pr, winners):
    """A separate maintainer refresh can change sampled geography only."""
    if (set(paths) != {REGISTER} or pr['user']['login'].casefold() != APPROVER.casefold()):
        raise ValueError('A refresh requires a separate maintainer PR')
    old, new = records(before), records(after)
    tiles, sites = selection(pr['body'], new)
    affected = set()
    for a, b in zip(before['features'], after['features']):
        if a == b:
            continue
        key = a['id']
        if any(old[key][field] != new[key][field] for field in grid.INITIAL):
            raise ValueError('Refresh cannot change any review fields')
        affected.add(key)
        if 'surface' in old[key]:
            continue
        for home in {old[key]['home_tile'], new[key]['home_tile']}:
            affected.add(home)
            if home in winners or old[home]['status'] in ACTIVE or old[key]['status'] in ACTIVE:
                raise ValueError('Finish work before moving a landmark')
    if not affected or affected != set(tiles + sites):
        raise ValueError('Name the changed tiles, landmarks and their old and new home tiles')
    return 'Reviewed register structure and unchanged review fields'


def verify(before, after, paths, pr, winners, reviews, at, *, structure_only=False):
    """Validate a PR without executing its code or granting a write token."""
    scene = any(map(scene_file, paths))
    if REGISTER not in paths:
        if scene:
            raise ValueError(f'Scene files changed. Update {REGISTER} and declare the tile IDs.')
        if names(pr['body'], 'Tiles') or names(pr['body'], 'Landmarks'):
            raise ValueError('Declared tiles need a row change')
        return 'No scene or tile changes'
    if 'Coverage refresh: yes' in (pr['body'] or '').splitlines():
        grid.check(before)
        grid.check(after)
        return verify_refresh(before, after, paths, pr, winners)
    touched = changed(before, after)
    old, new = records(before), records(after)
    tiles, sites = selection(pr['body'], old)
    if not tiles:
        raise ValueError('Declare at least one tile')
    expected = set(tiles + sites)
    if pr['draft'] and not scene:
        expected -= {s for s in sites if new[s] == old[s]}
    if expected != touched:
        raise ValueError(f'IDs and changed rows disagree: {sorted(expected ^ touched)}')
    for key in tiles:
        p = old[key]
        if p['status'] in ACTIVE and not expired(p, at) and p['pr'] != pr['number']:
            raise ValueError(f'{key} is already reserved')
        winner = winners.get(key)
        if winner != pr['number']:
            raise ValueError(f'{key}: earlier PR #{winner} owns this tile' if winner else
                             f'{key}: no matching open claim. Check owner, PR and date.')
    for key in sorted(touched):
        p = new[key]
        check_candidate(p, pr)
        if scene and not p['pr']:
            raise ValueError('Link the work PR before changing scene files')
        if not pr['draft'] and p['status'] not in OUTCOMES:
            raise ValueError('Submit a result before marking this PR ready')
        if p['status'] in OUTCOMES and not p['notes'].strip():
            raise ValueError(f'{key}: add a short finding')
        if scene and p['status'] in ('ok', 'needs-work'):
            raise ValueError('A scene change needs a reviewed fix, not a survey result')
    if pr['draft']:
        return 'Draft reserved · the live view shows the GitHub author'
    if scene or any(new[k]['status'] == 'approved' for k in touched):
        owners = [old[t]['owner'] for t in tiles]
        if any(name and name.casefold() == APPROVER.casefold()
               for name in [pr['user']['login'], *owners]):
            raise ValueError('Phillip cannot approve his own work')
        if structure_only:
            return 'Rows checked. Awaiting the separate Phillip approval check before merging.'
        if not review_ok(pr, reviews, owners):
            raise ValueError('Waiting for an independent approval by Phillip on this revision. '
                             'Include the manifesto, phone check and scene link in the review.')
    return 'Checked ' + ', '.join(sorted(touched))
