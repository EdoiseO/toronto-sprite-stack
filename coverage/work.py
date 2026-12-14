"""Claim one or more Toronto tiles, then submit a finding on the same draft."""
import argparse
from copy import deepcopy
import hashlib
import json
import secrets
import subprocess
import sys
from urllib.parse import quote, urlencode

import github_read
import grid
import rules
from rules import BRANCH, REGISTER, REPO, records

URL = 'https://github.com/' + REPO


def run(*args):
    return subprocess.check_output(args, cwd=grid.ROOT, text=True).strip()


def gh(*args):
    return run('gh', *args)


def git(*args):
    return run('git', *args)


def require_clean():
    if git('status', '--porcelain'):
        raise ValueError('Commit your intended changes first. No files were staged or published.')


def claim(data, ids, owner, at):
    result = deepcopy(data)
    rows = records(result)
    for key in ids:
        p = rows[key]
        if p['status'] in rules.ACTIVE and not rules.expired(p, at):
            raise ValueError(f'{key} is already reserved by @{p["owner"]}')
        p.update(owner=owner, claimed_at=at.strftime('%Y-%m-%dT%H:%M:%SZ'), pr=None, status='claimed')
    grid.check(result)
    return result


def body_for(ids, sites):
    template = (grid.ROOT / '.github/pull_request_template.md').read_text(encoding='utf-8')
    return (template.replace('Tiles: none', 'Tiles: ' + ' '.join(ids))
            .replace('Landmarks: none', 'Landmarks: ' + (' '.join(sites) or 'none')))


def save_and_push(before, after, repo, branch, message):
    if not branch.startswith('feature/coverage-'):
        raise ValueError('Only a coverage topic branch can be published')
    grid.save(after, grid.encode(before).encode())
    git('add', '--', REGISTER)
    git('commit', '-m', message, '--', REGISTER)
    # No force pushes. Do not alter the contributor's existing remotes.
    git('push', f'https://github.com/{repo}.git', f'HEAD:refs/heads/{branch}')


def destination(login):
    root, slug = REPO.split('/')
    if login.casefold() == root.casefold():
        return REPO
    gh('repo', 'fork', REPO, '--clone=false', '--remote=false')
    fork = f'{login}/{slug}'
    parent = gh('repo', 'view', fork, '--json', 'parent', '--jq',
                '.parent.owner.login + "/" + .parent.name')
    if parent.casefold() != REPO.casefold():
        raise ValueError(f'{fork} is not a fork of {REPO}')
    return fork


def my_draft(number, login):
    pr = json.loads(gh('api', f'repos/{REPO}/pulls/{number}'))
    branch = git('branch', '--show-current')
    if (not pr['draft'] or pr['state'] != 'open' or pr['base']['ref'] != BRANCH
            or pr['user']['login'] != login or pr['head']['ref'] != branch
            or pr['head']['repo']['owner']['login'] != login
            or not branch.startswith('feature/coverage-')):
        raise ValueError('Switch to your open coverage draft branch')
    return pr


def link(data, number, login):
    pr = my_draft(number, login)
    after = deepcopy(data)
    rows = records(after)
    ids, _ = rules.selection(pr['body'], rows)
    if not ids:
        raise ValueError('Missing tile IDs in the draft')
    for key in ids:
        p = rows[key]
        if p['owner'] != login or p['status'] != 'claimed' or p['pr'] not in (None, number):
            raise ValueError(f'{key}: expected your claim')
        p.update(claimed_at=pr['created_at'], pr=number)
    if data != after:
        save_and_push(data, after, pr['head']['repo']['full_name'], pr['head']['ref'],
                      f'Link {" ".join(ids)} to #{number}')
    print(f'{URL}/pull/{number} · {", ".join(ids)} · draft by @{login}')


def start(args):
    before = grid.checked()
    body = body_for(args.tiles, args.landmark)
    ids, _ = rules.selection(body, records(before))
    if not ids:
        raise ValueError('Choose at least one tile')
    if not args.publish:
        if not args.owner:
            raise ValueError('Add --owner YOUR-LOGIN for local practice or --publish for GitHub')
        after = claim(before, ids, args.owner, rules.now())
        grid.save(after, grid.encode(before).encode())
        print('Local claim only. No public reservation. Run git diff -- ' + REGISTER)
        return
    require_clean()
    if args.owner:
        raise ValueError('Published claims use the signed-in GitHub account')
    login = gh('api', 'user', '--jq', '.login')
    target = gh('api', f'repos/{REPO}/commits/{quote(BRANCH, safe="")}', '--jq', '.sha')
    if git('rev-parse', 'HEAD') != target:
        raise ValueError(f'Start on the latest {BRANCH}. See the README for an update command.')
    board, _ = github_read.live(before)
    at = rules.now()
    claim(board, ids, login, at)  # refuses a pending reservation
    after = claim(before, ids, login, at)
    repo = destination(login)
    branch = f'feature/coverage-{ids[0].lower()}-{secrets.token_hex(3)}'
    title = f'{" ".join(ids)} · Toronto review'
    git('switch', '-c', branch)
    save_and_push(before, after, repo, branch, f'Claim {" ".join(ids)}')
    head = branch if repo == REPO else login + ':' + branch
    url = gh('pr', 'create', '--repo', REPO, '--base', BRANCH, '--head', head,
             '--draft', '--title', title, '--body', body)
    number = int(url.rstrip('/').split('/')[-1])
    print(f'Draft #{number} opened. If interrupted, run python3 coverage/work.py link {number} --publish')
    link(after, number, login)


def result(data, pr, outcome, notes):
    if not notes.strip():
        raise ValueError('Provide a short finding without personal information')
    after = deepcopy(data)
    rows = records(after)
    ids, sites = rules.selection(pr['body'], rows)
    if not ids:
        raise ValueError('Missing tile IDs')
    for key in ids + sites:
        p = rows[key]
        if key in ids and (p['owner'] != pr['user']['login'] or p['pr'] != pr['number']):
            raise ValueError(f'{key}: link your own draft before submitting')
        # This is the proposed merge result. The live view shows in-review until
        # the PR closes. A proposed fix fails CI without Phillip's review of this commit.
        p.update(status='approved' if outcome == 'fix' else outcome,
                 owner=None, claimed_at=None, pr=pr['number'],
                 notes='\n'.join(filter(None, [p['notes'], notes.strip()])))
    grid.check(after)
    return after


def submit(args):
    require_clean()
    login = gh('api', 'user', '--jq', '.login')
    branch = git('branch', '--show-current')
    query = urlencode(dict(head=f'{login}:{branch}', base=BRANCH, state='open'))
    number = gh('api', f'repos/{REPO}/pulls?{query}', '--jq', '.[0].number // empty')
    if not number:
        raise ValueError('No open draft on this branch. Run claim with --publish first.')
    pr = my_draft(int(number), login)
    before = grid.checked()
    after = result(before, pr, args.outcome, args.note)
    ids, _ = rules.selection(pr['body'], records(before))
    if not args.publish:
        print(f'Preview only · #{number} · {", ".join(ids)} · {args.outcome}')
        return
    _, winners = github_read.live()
    if any(winners.get(key) != pr['number'] for key in ids):
        raise ValueError('Check the live map. This draft does not hold every named tile.')
    if args.outcome == 'fix' and login.casefold() == rules.APPROVER.casefold():
        raise ValueError('Phillip cannot approve his own fix. Keep the draft open for independent review.')
    save_and_push(before, after, pr['head']['repo']['full_name'], branch,
                  f'Propose {args.outcome} for {" ".join(ids)}')
    gh('pr', 'ready', number, '--repo', REPO)
    print(f'{URL}/pull/{number} is ready. Check the result after review and merge.')


def status(args):
    if args.live:
        data, _ = github_read.live()
        print('GitHub · merged tiles and open pull requests')
    else:
        data = grid.checked()
        rules.release_expired(data, rules.now())
        print('Local file · open GitHub claims have not been checked')
    rows = records(data)
    for key in args.tiles:
        if key not in rows:
            raise ValueError(f'Unknown ID {key!r}')
        p = rows[key]
        home = rows[p.get('home_tile', key)]
        label = p['status']
        if home['owner']:
            label += ' · @' + home['owner']
        if home['pr']:
            label += f' · {URL}/pull/{home["pr"]}'
        print(f'{key} · {label}')
        if p['notes']:
            print(''.join(c for c in p['notes'] if c.isprintable() or c == '\n'))


def hashes():
    """Hash only staged packaged files, including deletes, without staging other work."""
    path = grid.ROOT / 'SHA256SUMS'
    table = {name: digest for digest, name in
             (s.split('  ', 1) for s in path.read_text().splitlines())}
    names = subprocess.check_output(['git', 'diff', '--cached', '--no-renames', '--name-only', '-z'],
                                    cwd=grid.ROOT).decode().split('\0')
    for name in names:
        if not name or name in ('SHA256SUMS', REGISTER):
            continue
        if not git('ls-files', '--stage', '--', name):
            table.pop(name, None)
        else:
            content = subprocess.check_output(['git', 'show', ':' + name], cwd=grid.ROOT)
            table[name] = hashlib.sha256(content).hexdigest()
    path.write_text(''.join(f'{table[name]}  {name}\n' for name in sorted(table)))
    print('Updated SHA256SUMS. Inspect the diff before staging it.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    view = commands.add_parser('status', help='show local results or check --live')
    view.add_argument('tiles', nargs='+')
    view.add_argument('--live', action='store_true')
    start_cmd = commands.add_parser('claim', help='edit locally or open a public draft with --publish')
    start_cmd.add_argument('tiles', nargs='+')
    start_cmd.add_argument('--landmark', action='append', default=[])
    start_cmd.add_argument('--owner', help='GitHub username for a local practice claim')
    start_cmd.add_argument('--publish', action='store_true', help='fork if needed, push a new branch and open a PR')
    attach = commands.add_parser('link', help='resume linking an interrupted draft')
    attach.add_argument('number', type=int)
    attach.add_argument('--publish', required=True, action='store_true')
    finish = commands.add_parser('submit', help='propose a result on your current draft')
    finish.add_argument('outcome', choices=('ok', 'needs-work', 'fix'))
    finish.add_argument('note')
    finish.add_argument('--publish', action='store_true', help='push committed work plus results and mark ready')
    commands.add_parser('hashes', help='update checksums for staged files')
    args = parser.parse_args()
    try:
        if args.cmd == 'link':
            require_clean()
            link(grid.checked(), args.number, gh('api', 'user', '--jq', '.login'))
        elif args.cmd == 'hashes':
            hashes()
        else:
            {'claim': start, 'status': status, 'submit': submit}[args.cmd](args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Coverage: {exc}')


if __name__ == '__main__':
    main()
