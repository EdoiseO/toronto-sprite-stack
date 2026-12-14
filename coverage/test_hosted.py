"""Compare the exported browser reader with the CLI, using only offline fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import build_site
import grid
import map as viewer
import rules


NOW = '2026-12-14T12:00:00Z'
AT = grid.timestamp(NOW)
HOME = 'R16-C16'
SITE = 'L-TOWER'

# Use the actual GitHub request shapes, including pagination. No real fetch is allowed.
DRIVER = r"""
const {read} = require('./public_board.js');
const assert = require('node:assert/strict');
const {config,base,heads,rounds,now} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
Date.now = () => Date.parse(now);
let current, files=0, pages=0, revisions=0;
async function request(url,options) {
  assert.ok(url.startsWith('https://api.github.com/repos/EdoiseO/toronto-sprite-stack/'));
  assert.equal(options.credentials,'omit');
  assert.equal(options.referrerPolicy,'no-referrer');
  assert.equal(options.redirect,'error');
  assert.equal(options.method || 'GET','GET');
  assert.deepEqual(Object.keys(options.headers),['Accept']);
  const target = new URL(url), q = target.searchParams;
  let body;
  if (target.pathname.endsWith('/pulls')) {
    pages++;
    assert.equal(q.get('state'),'open');
    assert.equal(q.get('base'),config.branch);
    assert.equal(q.get('per_page'),'100');
    const i = Number(q.get('page'))-1;
    assert.ok(i>=0 && i<=current.length/100);
    body = current.slice(i*100,(i+1)*100);
  } else {
    assert.ok(target.pathname.endsWith('/contents/coverage/tiles.geojson'));
    const ref = q.get('ref');
    if (ref===config.branch) { files++; body = base; }
    else { revisions++; body = heads[ref]; }
  }
  assert.notEqual(body,undefined);
  if (body.status) return {ok:false,status:body.status,headers:{get:name=>body.headers[name]}};
  if (typeof body==='number') return {ok:false,status:body};
  return {ok:true, text:async()=>body, json:async()=>body};
}
(async()=>{
  const boards=[], pauses=[];
  for (current of rounds) {
    try {
      const board=await read(config,request,Date.parse(now));
      assert.equal(board.live,true);
      boards.push(board.rows);
    } catch (e) {
      if (!['Invalid coverage data','GitHub unavailable'].includes(e.message)) throw e;
      boards.push(e.message);
      if (e.retryAt) pauses.push((e.retryAt-Date.now())/1000);
    }
  }
  process.stdout.write(JSON.stringify({boards,files,pages,revisions,pauses}));
})().catch(error=>{ console.error(error); process.exitCode=1; });
"""


def pr(number, tile=HOME, draft=True, who='artist'):
    return dict(number=number, user=dict(login=who), created_at=NOW, draft=draft,
                head=dict(sha=f'{number:040x}'), body=f'Tiles: {tile}\r\nLandmarks: none')


class Export(unittest.TestCase):
    def test_rejects_stale_or_nonempty_targets(self):
        with TemporaryDirectory() as folder, patch('map.current') as current:
            root = Path(folder)
            current.return_value = False
            with self.assertRaisesRegex(ValueError, 'render'):
                build_site.build(root)
            current.return_value = True
            (root / 'other.txt').write_text('keep')
            with self.assertRaisesRegex(ValueError, 'empty'):
                build_site.build(root)
            self.assertEqual((root / 'other.txt').read_text(), 'keep')


@unittest.skipUnless(shutil.which('node'), 'Node is required to exercise the browser reader')
class Hosted(unittest.TestCase):
    def setUp(self):
        self.base = grid.checked()
        for p in rules.records(self.base).values():
            p.update(grid.INITIAL)
        self.heads = {}
        html = viewer.page(viewer.read_board(False), hosted=True).decode()
        self.assertIn('src="toronto.webp"', html)
        self.assertNotIn('data:image/webp;base64,', html)
        self.config = json.loads(html.split('<script type="application/json" id="data">')[1]
                                 .split('</script>')[0])
        self.assertTrue(all(self.config[k] for k in ['server', 'online', 'hosted']))

    def add(self, request, tile=HOME, **changes):
        head = deepcopy(self.base)
        p = rules.records(head)[tile]
        p.update(status='claimed', owner=request['user']['login'], pr=request['number'],
                 claimed_at=request['created_at'])
        p.update(changes)
        self.heads[request['head']['sha']] = head
        return head

    def run_js(self, *rounds, base=None):
        heads = {k: grid.encode(v) if isinstance(v, dict) else v for k, v in self.heads.items()}
        fixture = dict(config=self.config, base=base or grid.encode(self.base),
                       heads=heads, rounds=rounds, now=NOW)
        result = subprocess.run(['node', '-e', DRIVER], cwd=grid.HERE, text=True,
                                input=json.dumps(fixture), capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr[-800:])
        return json.loads(result.stdout)

    def compare(self, *rounds):
        result = self.run_js(*rounds)
        for expected, pulls in zip(result['boards'], rounds, strict=True):
            def head(item):
                value = self.heads[item['head']['sha']]
                return value if isinstance(value, dict) else None
            ledger, _ = rules.pending(self.base, pulls, head, AT)
            self.assertTrue(expected == rules.records(ledger), 'Browser and CLI results differ')
        return result

    def test_draft_tie_linked_expiry_cache_close_and_approval(self):
        rows = rules.records(self.base)
        rows['R01-C01'].update(status='claimed', owner='past', claimed_at='2026-11-30T12:00:00Z',
                               notes='Keep this finding.')
        rows['R01-C02'].update(status='claimed', owner='fresh', claimed_at='2026-11-30T12:00:01Z')
        rows['R01-C03'].update(status='claimed', owner='linked', claimed_at='2026-10-01T12:00:00Z', pr=9)
        first, second = pr(11), pr(12, who='second')
        first['body'] = f'Tiles: {HOME}\nLandmarks: {SITE}'
        self.add(first, pr=None)
        self.add(second)
        ready = dict(first, draft=False, head=dict(sha='e' * 40))
        ledger = self.add(ready, status='approved', owner=None, claimed_at=None)
        rules.records(ledger)[SITE].update(status='approved', pr=11)
        result = self.compare([second, first], [first], [ready], [second], [])
        self.assertEqual((result['files'], result['pages'], result['revisions']), (5, 5, 3))
        self.assertEqual(result['boards'][0][HOME]['owner'], 'artist')
        self.assertEqual(result['boards'][2][SITE]['status'], 'in-review')
        self.assertEqual(result['boards'][4]['R01-C01']['notes'], 'Keep this finding.')

    def test_invalid_heads_declarations_and_second_page(self):
        pulls = [pr(n) for n in range(1, 101)]
        self.add(pulls[0], owner='another')
        self.add(pulls[1], claimed_at='2026-12-14T11:59:59Z')
        self.add(pulls[2])['features'][0]['geometry']['coordinates'][0][1][0] = -1
        self.heads[pulls[3]['head']['sha']] = 404
        self.heads[pulls[4]['head']['sha']] = grid.encode(self.add(pulls[4])).replace(
            '"id":', r'"i\u0064":"other","id":', 1)
        self.add(pulls[5], claimed_at='2026-11-31T12:00:00Z')
        for p in pulls[6:]:
            p['body'] += '\nTiles: R16-C17'
        valid = pr(101)
        self.add(valid)
        result = self.compare([*pulls, valid])
        self.assertEqual(result['pages'], 2)
        self.assertEqual(result['boards'][0][HOME]['pr'], 101)

    def test_transport_error_is_not_an_empty_list_of_claims(self):
        request = pr(7)
        self.heads[request['head']['sha']] = 503
        self.assertEqual(self.run_js([request])['boards'], ['GitHub unavailable'])
        self.assertEqual(self.run_js([], base=429)['boards'], ['GitHub unavailable'])
        bad = grid.encode(self.base).replace('"Polygon"', '"Point"', 1)
        self.assertEqual(self.run_js([], base=bad)['boards'], ['Invalid coverage data'])

    def test_github_rate_limit_respects_latest_deadline(self):
        reset = str(int(AT.timestamp()) + 1200)
        for status, headers, seconds in (
                (403, {'x-ratelimit-remaining': '0', 'x-ratelimit-reset': reset,
                       'retry-after': '90'}, 1201),
                (429, {'x-ratelimit-remaining': '15', 'x-ratelimit-reset': reset,
                       'retry-after': '90'}, 91),
                (403, {}, 300)):
            result = self.run_js([], base=dict(status=status, headers=headers))
            self.assertEqual(result['pauses'], [seconds])

    def test_invalid_reset_cannot_disable_refresh_for_weeks(self):
        distant = str(int(AT.timestamp()) + 40*86400)
        for headers in ({'x-ratelimit-remaining': '0', 'x-ratelimit-reset': distant},
                        {'retry-after': '3456000'}):
            result = self.run_js([], base=dict(status=429, headers=headers))
            self.assertEqual(result['pauses'], [3601])
