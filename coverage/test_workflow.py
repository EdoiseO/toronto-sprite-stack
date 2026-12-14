"""No network, art dependencies, credentials or writes outside temporary folders."""
from copy import deepcopy
from datetime import timedelta
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import check_pr
import github_read
import grid
import rules
import work

TIME = '2026-12-14T12:00:00Z'
AT = grid.timestamp(TIME)
TILE = 'R16-C16'
OTHER = 'R16-C17'
SITE = 'L-TOWER'
SCENE = 'source/toronto-railway-lands/orbit_landmarks.py'
EVIDENCE = ('Manifesto: checked\nPhone: 346x208 day and night\n'
            'Scene: #harbour?at=2026-12-13T18:00Z&pose=100,53,161,13,33,1922')
PR = dict(number=17, user={'login': 'artist'}, created_at=TIME, draft=True, state='open',
          head={'sha': 'a' * 40}, body=f'Tiles: {TILE}\nLandmarks: none',
          base={'ref': rules.BRANCH, 'repo': {'full_name': rules.REPO}})
APPROVAL = dict(id=123, user={'login': rules.APPROVER}, state='APPROVED',
                commit_id=PR['head']['sha'], body=EVIDENCE)


def row(data, key=TILE):
    return rules.records(data)[key]


def draft(data, pr=PR):
    result = work.claim(data, [TILE], pr['user']['login'], AT)
    row(result)['pr'] = pr['number']
    return result


class Flow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = grid.checked()
        for p in rules.records(cls.base).values():
            p.update(grid.INITIAL)

    def setUp(self):
        self.pr = deepcopy(PR)
        self.data = draft(self.base)

    def verify(self, data, paths=(rules.REGISTER,), reviews=(), winners=None):
        return rules.verify(self.base, data, paths, self.pr,
                            {TILE: 17} if winners is None else winners, reviews, AT)

    def test_claim_date_and_owner_cannot_be_faked(self):
        self.assertIn('Draft', self.verify(self.data))
        for change in (dict(owner='someone-else'), dict(pr=42), dict(claimed_at='2026-12-13T12:00:00Z'),
                       dict(claimed_at='2026-11-31T24:00:00Z'), dict(claimed_at=None),
                       dict(claimed_at='local'), dict(owner='@person'), dict(owner=None)):
            data = deepcopy(self.data)
            row(data).update(change)
            with self.assertRaises(ValueError):
                self.verify(data)

    def test_expiry_without_pr_is_exact_and_retains_notes(self):
        data = work.claim(self.base, [TILE], 'one', AT)
        row(data)['notes'] = 'Check the spire'
        with self.assertRaisesRegex(ValueError, 'reserved'):
            work.claim(data, [TILE], 'two', AT + timedelta(days=14, microseconds=-1))
        renewed = work.claim(data, [TILE], 'two', AT + timedelta(days=14))
        self.assertEqual(row(renewed)['notes'], 'Check the spire')
        self.assertEqual(row(renewed)['owner'], 'two')
        rules.release_expired(data, AT + timedelta(days=14))
        self.assertEqual(row(data)['status'], 'unreviewed')
        self.assertEqual(row(data)['notes'], 'Check the spire')
        self.assertIsNone(row(data)['owner'])
        self.assertFalse(rules.expired(row(self.data), AT + timedelta(days=99)))

    def test_active_reservation_and_closed_pr(self):
        snapshot, winners = rules.pending(self.base, [self.pr], lambda _: self.data, AT)
        self.assertEqual(winners, {TILE: 17})
        with self.assertRaisesRegex(ValueError, 'reserved'):
            work.claim(snapshot, [TILE], 'new', AT)
        closed, winners = rules.pending(self.base, [], lambda _: self.data, AT)
        self.assertEqual(closed, self.base)
        self.assertEqual(winners, {})

    def test_first_valid_open_pr_wins_even_if_pages_are_reversed(self):
        second = dict(self.pr, number=18, user={'login': 'new'})
        snapshots = {17: self.data, 18: draft(self.base, second)}
        live, winners = rules.pending(self.base, [second, self.pr], lambda p: snapshots[p['number']], AT)
        self.assertEqual(winners, {TILE: 17})
        self.assertEqual(row(live)['owner'], 'artist')
        self.pr = second
        with self.assertRaisesRegex(ValueError, 'earlier PR'):
            self.verify(snapshots[18], winners=winners)
        row(snapshots[17])['owner'] = 'forged'
        _, winners = rules.pending(self.base, [PR, second], lambda p: snapshots[p['number']], AT)
        self.assertEqual(winners, {TILE: 18})

    def test_live_read_failure_cannot_look_available(self):
        with patch.object(github_read, 'pages', return_value=[self.pr]), \
                patch.object(github_read, 'head', side_effect=OSError('offline')):
            with self.assertRaisesRegex(OSError, 'offline'):
                github_read.live(self.base)
        with patch.object(github_read, 'get', side_effect=[list(range(100)), [100]]):
            self.assertEqual(len(list(github_read.pages('pulls'))), 101)

    def test_ids_and_diff_must_match(self):
        for body in ('', 'Tiles: none', f'Tiles: {TILE} {TILE}', 'Tiles: R00-C00',
                     f'Tiles: {OTHER}', f'Tiles: {TILE}\nTiles: {TILE}',
                     f'Tiles: {TILE}\nLandmarks: L-STADIUM'):
            self.pr['body'] = body
            with self.assertRaises(ValueError):
                self.verify(self.data)
        self.pr['body'] = PR['body']
        row(self.data, OTHER)['notes'] = 'Unrelated change'
        with self.assertRaisesRegex(ValueError, 'disagree'):
            self.verify(self.data)

    def test_scene_change_cannot_hide_behind_a_rename_or_cosmetic_edit(self):
        for path in (SCENE, 'clock/data/orbit.bin.gz', 'assets/pixel.png',
                     'skyline/scene.js', 'preview/new.webp', 'clock/render.js'):
            with self.assertRaisesRegex(ValueError, 'Scene files'):
                self.verify(self.base, [path, 'docs/renamed.md'])
        with self.assertRaisesRegex(ValueError, 'disagree'):
            self.verify(self.base, [SCENE, rules.REGISTER])
        row(self.data)['surface'] = 'water'
        with self.assertRaisesRegex(ValueError, 'metadata'):
            self.verify(self.data)
        self.pr['body'] = 'Tiles: none'
        self.assertIn('No scene', self.verify(self.base, ['README.md']))

    def test_outcomes_and_landmarks(self):
        self.pr['body'] = f'Tiles: {TILE}\nLandmarks: {SITE}'
        self.assertIn('Draft', self.verify(self.data))
        self.pr['draft'] = False
        for outcome in ('ok', 'needs-work'):
            final = work.result(self.data, self.pr, outcome, 'Short finding')
            self.assertIn(SITE, self.verify(final))
            for key in (TILE, SITE):
                self.assertEqual(row(final, key)['status'], outcome)
                self.assertIsNone(row(final, key)['owner'])
            with self.assertRaisesRegex(ValueError, 'scene change'):
                self.verify(final, [SCENE, rules.REGISTER])
        with self.assertRaises(ValueError):
            self.verify(self.data)

    def test_open_proposal_remains_in_review(self):
        self.pr['draft'] = False
        proposed = work.result(self.data, self.pr, 'fix', 'Corrected a roofline')
        live, winners = rules.pending(self.base, [self.pr], lambda _: proposed, AT)
        self.assertEqual(row(live)['status'], 'in-review')
        self.assertEqual(row(live)['owner'], 'artist')
        self.assertEqual(row(live)['pr'], 17)
        self.assertEqual(winners, {TILE: 17})
        grid.check(live)
        with self.assertRaisesRegex(ValueError, 'Phillip'):
            self.verify(proposed)
        self.assertIn(TILE, self.verify(proposed, [SCENE, rules.REGISTER], [APPROVAL]))

    def test_approval_requires_phillip_evidence_and_current_revision(self):
        self.assertTrue(rules.review_ok(self.pr, [APPROVAL], []))
        for updates in (dict(user={'login': 'other'}), dict(state='COMMENTED'),
                        dict(commit_id='b' * 40), dict(body='Looks good'),
                        dict(body=EVIDENCE.replace('day and night', 'day')),
                        dict(body=EVIDENCE.replace('checked', 'skipped')),
                        dict(body=EVIDENCE.replace('pose=', 'wrong='))):
            self.assertFalse(rules.review_ok(self.pr, [dict(APPROVAL, **updates)], []))
        for state in ('DISMISSED', 'CHANGES_REQUESTED'):
            reviews = [APPROVAL, dict(APPROVAL, id=124, state=state)]
            self.assertFalse(rules.review_ok(self.pr, reviews, []))
        self.assertFalse(rules.review_ok(self.pr, [APPROVAL], [rules.APPROVER.lower()]))
        self.pr['user']['login'] = rules.APPROVER.upper()
        self.assertFalse(rules.review_ok(self.pr, [APPROVAL], []))

    def test_bookmark_pose_from_the_player(self):
        scene = '#city?at=2026-12-13T18%3A00Z&pose=82%2C-409%2C50%2C-344%2C38%2C310'
        body = EVIDENCE.split('Scene: ')[0] + 'Scene: ' + scene
        for link in (body, body.replace('%2C', ','), body.replace('%2C', '%2c')):
            self.assertTrue(rules.review_ok(self.pr, [dict(APPROVAL, body=link)], []))
        broken = dict(APPROVAL, body=body.replace('%2C310', ''))
        self.assertFalse(rules.review_ok(self.pr, [broken], []))

    def test_maintenance_cannot_be_used_to_skip_review(self):
        self.pr['body'] += '\nCoverage refresh: yes'
        later = deepcopy(self.base)
        row(later)['surface'] = 'mixed'
        with self.assertRaisesRegex(ValueError, 'maintainer'):
            self.verify(later)
        self.pr['user']['login'] = rules.APPROVER
        self.assertIn('unchanged', self.verify(later))
        with self.assertRaisesRegex(ValueError, 'review fields'):
            self.verify(self.data)
        with self.assertRaisesRegex(ValueError, 'separate'):
            self.verify(later, [SCENE, rules.REGISTER])

    def test_cli_authentication_keeps_tokens_out_of_process_arguments(self):
        page = subprocess.CompletedProcess([], 0, stdout=b'[1, 2]')
        with patch.dict(os.environ, {}, clear=True), patch.object(github_read, 'signed_in', return_value=True), \
                patch.object(github_read.subprocess, 'run', return_value=page) as run:
            self.assertEqual(github_read.get('pulls'), [1, 2])
            self.assertEqual(run.call_args.args[0][:4], ['gh', 'api', '--hostname', 'github.com'])
            self.assertNotIn('token', ' '.join(run.call_args.args[0]))
            run.return_value = subprocess.CompletedProcess([], 1, stderr=b'offline')
            with self.assertRaises(OSError):
                github_read.get('pulls')

    def test_deleted_ledger_in_one_pr_does_not_break_the_next(self):
        broken = dict(self.pr, number=16, head={'sha': 'b' * 40})
        missing = HTTPError('contents', 404, 'Not Found', {}, None)
        with patch.object(github_read, 'pages', return_value=[broken, self.pr]):
            with patch.object(github_read, 'snapshot', side_effect=[missing, self.data]):
                _, winners = github_read.live(self.base)
                self.assertEqual(winners, {TILE: 17})
            with patch.dict(os.environ, {}, clear=True), patch.object(github_read, 'signed_in', return_value=True):
                gone = subprocess.CompletedProcess([], 1, stderr=b'gh: Not Found (HTTP 404)')
                valid = subprocess.CompletedProcess([], 0, stdout=grid.encode(self.data).encode())
                with patch.object(github_read.subprocess, 'run', side_effect=[gone, valid]):
                    _, winners = github_read.live(self.base)
                    self.assertEqual(winners, {TILE: 17})
                limited = subprocess.CompletedProcess([], 1, stderr=b'gh: rate limit (HTTP 403)')
                with patch.object(github_read.subprocess, 'run', return_value=limited):
                    with self.assertRaises(OSError):
                        github_read.live(self.base)
            with patch.object(github_read, 'snapshot', side_effect=HTTPError('contents', 503, 'Down', {}, None)):
                with self.assertRaises(HTTPError):
                    github_read.live(self.base)

    def test_pull_request_structure_is_separate_from_approval(self):
        self.pr['draft'] = False
        proposal = work.result(self.data, self.pr, 'fix', 'Fixed the gap')
        args = [self.base, proposal, [SCENE, rules.REGISTER], self.pr, {TILE: 17}, [], AT]
        self.assertIn('Awaiting', rules.verify(*args, structure_only=True))
        with self.assertRaisesRegex(ValueError, 'approval'):
            rules.verify(*args)
        args[-2] = [APPROVAL]
        self.assertIn(TILE, rules.verify(*args))
        self.pr['user']['login'] = rules.APPROVER
        with self.assertRaisesRegex(ValueError, 'his own'):
            rules.verify(*args, structure_only=True)

    def test_real_merge_commit_in_an_isolated_git_repository(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Demo',
                    '-c', 'user.email=demo@example.invalid', '-c', 'commit.gpgsign=false',
                    *args], cwd=root, text=True, stderr=subprocess.PIPE).strip()
            git('init', '-b', 'base')
            ledger = root / rules.REGISTER
            ledger.parent.mkdir()
            ledger.write_text(grid.encode(self.base))
            git('add', rules.REGISTER)
            git('commit', '-m', 'Base')
            self.pr['base']['sha'] = git('rev-parse', 'HEAD')
            git('switch', '-c', 'feature/demo')
            self.pr['draft'] = False
            proposal = work.result(self.data, self.pr, 'fix', 'Test roof change')
            ledger.write_text(grid.encode(proposal))
            (root / 'clock').mkdir()
            (root / 'clock/scene.js').write_text('/* fixture */')
            git('add', 'clock/scene.js')
            git('commit', '-am', 'Fix')
            self.pr['head']['sha'] = git('rev-parse', 'HEAD')
            git('switch', 'base')
            # An unrelated change lands after the PR opened and before review.
            (root / 'README.md').write_text('Concurrent branch update')
            git('add', 'README.md')
            git('commit', '-m', 'Other PR')
            latest = git('rev-parse', 'HEAD')
            git('merge', '--no-ff', '-m', 'Test merge', 'feature/demo')
            def read(*args):
                return subprocess.check_output(['git', *args], cwd=root)
            def pages(path, **params):
                if path == 'pulls':
                    return [self.pr]
                return [dict(APPROVAL, commit_id=self.pr['head']['sha'])]
            with patch.object(check_pr, 'git', read), patch.object(github_read, 'pages', pages):
                with patch.object(github_read, 'get', return_value={'commit': {'sha': latest}}):
                    self.assertIn(TILE, check_pr.check(self.pr))
                with patch.object(github_read, 'get', return_value={'commit': {'sha': 'other'}}):
                    with self.assertRaisesRegex(ValueError, 'advanced'):
                        check_pr.check(self.pr)
                self.pr['base']['sha'] = latest
                self.assertIn(TILE, check_pr.check(self.pr))
                self.pr['head']['sha'] = 'b' * 40
                with self.assertRaisesRegex(ValueError, 'Refresh'):
                    check_pr.check(self.pr)


if __name__ == '__main__':
    unittest.main()
