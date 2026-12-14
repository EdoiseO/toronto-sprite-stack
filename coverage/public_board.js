// Read-only counterpart of grid.check, rules.pending and github_read.live for the
// hosted map. Use the public repository directly. Never request or store a token.
'use strict';
const PublicBoard = (() => {
  const day = 86_400_000;
  // A PR head is immutable by SHA. Recheck the base and list on every refresh
  // but spare mobile connections a full register request per unchanged draft.
  const byConfig = new WeakMap();
  const active = p => ['claimed', 'in-review'].includes(p.status);
  const equals = (a,b) => a === b || (!!a && !!b && typeof a === 'object' && typeof b === 'object'
    && Array.isArray(a) === Array.isArray(b) && Object.keys(a).length === Object.keys(b).length
    && Object.keys(a).every(k => Object.hasOwn(b,k) && equals(a[k],b[k])));
  const check = good => { if (!good) throw new Error('Invalid coverage data'); };
  const keys = (obj, expected) => obj && Object.keys(obj).length === expected.length
    && expected.every(k => Object.hasOwn(obj,k));
  function timestamp(s) {
    check(typeof s === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(s));
    const value = Date.parse(s);
    check(!s.startsWith('0000') && Number.isFinite(value) && new Date(value).toISOString() === s.slice(0,19)+'.000Z');
    return value;
  }

  function parse(raw) {
    const data = JSON.parse(raw);
    // JSON.parse silently keeps the last duplicate key. Reject such a register
    // just as the CLI does, including escaped spellings of the same key.
    const seen = [];
    for (const [token,key] of raw.matchAll(/("(?:\\.|[^"\\])*")\s*:?|[{}]/g)) {
      if (token === '{') seen.push(new Set());
      else if (token === '}') seen.pop();
      else if (token.endsWith(':')) {
        const name = JSON.parse(key);
        check(!seen.at(-1).has(name));
        seen.at(-1).add(name);
      }
    }
    return data;
  }

  function validate(raw, config) {
    const {features, ...header} = parse(raw);
    const {gridHeader, eastEdges, southEdges} = config.reference;
    const ids = Object.keys(config.board.rows);
    check(equals(header, gridHeader) && Array.isArray(features) && features.length === ids.length);
    const rows = Object.create(null);
    for (const [index, id] of ids.entries()) {
      const f = features[index];
      const p = f.properties;
      const tile = index < config.side ** 2;
      check(keys(f,['type','id','properties','geometry']) && f.type==='Feature' && f.id===id);
      check(keys(p,Object.keys(config.board.rows[id])) && p.id===id && typeof p.notes==='string');
      check(typeof p.status==='string' && Object.hasOwn(config.key,p.status));
      check(p.pr===null || (Number.isSafeInteger(p.pr) && p.pr>0 && p.status!=='unreviewed'));
      check(p.pr || !['in-review','approved'].includes(p.status));
      if (tile && active(p)) {
        check(typeof p.owner==='string' && p.owner.length<=39 && /^[a-z0-9]+(?:-[a-z0-9]+)*$/i.test(p.owner));
        timestamp(p.claimed_at);
      } else check(p.owner===null && p.claimed_at===null && p.status!=='claimed');
      if (tile) {
        const c = index % config.side, r = Math.floor(index/config.side);
        const w = eastEdges[c], e = eastEdges[c+1], n = southEdges[r], s = southEdges[r+1];
        check(['land','water','mixed'].includes(p.surface));
        check(equals(f.geometry, {type:'Polygon',coordinates:[[[w,n],[w,s],[e,s],[e,n],[w,n]]]}));
      } else {
        const g = f.geometry;
        check(keys(g,['type','coordinates']) && g.type==='Point' && Array.isArray(g.coordinates)
          && g.coordinates.length===2 && g.coordinates.every(Number.isFinite));
        const [lon,lat] = g.coordinates;
        const c = eastEdges.findIndex(x=>x>lon)-1, r = southEdges.findIndex(y=>y<lat)-1;
        check(r>=0 && c>=0 && p.home_tile===ids[r*config.side+c]);
        check(typeof p.name==='string' && p.name.trim() && Array.isArray(p.other_tiles));
        check(p.other_tiles.every((t,i) => typeof t==='string' && rows[t]?.surface &&
          t!==p.home_tile && (!i || t>p.other_tiles[i-1])));
      }
      rows[id] = p;
    }
    return rows;
  }

  function selection(body, rows) {
    const lines = (body || '').split(/\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/);
    const ids = name => {
      const matches = lines.filter(s=>s.startsWith(name+':'));
      if (!matches.length && name==='Landmarks') return [];
      check(matches.length===1);
      const value = matches[0].slice(name.length+1).trim();
      if (value.toLowerCase()==='none') return [];
      const list = value.split(/[,\s]+/).filter(Boolean);
      check(list.length && new Set(list).size===list.length);
      return list;
    };
    const tiles = ids('Tiles'), sites = ids('Landmarks');
    check(tiles.length && tiles.every(id=>rows[id]?.surface));
    check(sites.every(id=>tiles.includes(rows[id]?.home_tile)));
    return {tiles, sites};
  }

  function candidate(p, pr, term) {
    check(p.status!=='unreviewed');
    check(p.pr===pr.number || (pr.draft && p.status==='claimed' && p.pr===null));
    if (p.home_tile || !active(p)) return;
    check(p.owner.toLowerCase()===pr.user.login.toLowerCase());
    const age = timestamp(pr.created_at) - timestamp(p.claimed_at);
    check((!p.pr || age===0) && age>=-300000 && age<term);
  }

  async function read(config, request=fetch, now=Date.now()) {
    const api = 'https://api.github.com/repos/' + config.repo.slice('https://github.com/'.length);
    const term = config.reference.claimDays * day;
    const signal = AbortSignal.timeout(45000);
    async function get(path, file=false, optional=false) {
      const headers = {Accept:file?'application/vnd.github.raw+json':'application/vnd.github+json'};
      const response = await request(api+'/'+path,{headers,credentials:'omit',referrerPolicy:'no-referrer',
        cache:'no-store',redirect:'error',signal});
      if (optional && response.status===404) return null;
      if (response.status===403 || response.status===429) {
        // GitHub reports the primary reset in epoch seconds and Retry-After
        // as a duration. A shared mobile address can exhaust either quota.
        const header = key => response.headers?.get(key);
        const reset = header('x-ratelimit-remaining')==='0' ?
          Number(header('x-ratelimit-reset'))*1000 : 0;
        const at = Date.now();
        const wait = Number(header('retry-after'))*1000;
        const retryAt = Math.max(reset || 0,wait>0 ? at+wait : 0);
        // A bad proxy timestamp can overflow a browser timer. Recheck after
        // at most one quota window plus a second, even on a misdated phone.
        const delay = Number.isFinite(retryAt) && retryAt>at ?
          Math.min(retryAt-at,60*60*1000)+1000 : 5*60*1000;
        throw Object.assign(new Error('GitHub unavailable'),{retryAt:at+delay});
      }
      if (!response.ok) throw new Error('GitHub unavailable');
      return file ? response.text() : response.json();
    }
    const ref = encodeURIComponent(config.branch), file = 'contents/coverage/tiles.geojson?ref=';
    const rows = validate(await get(file+ref,true),config);
    for (const p of Object.values(rows)) {
      if (p.status==='claimed' && !p.pr && now-timestamp(p.claimed_at)>=term)
        Object.assign(p,{status:'unreviewed',claimed_at:null,owner:null});
    }
    const pulls = [];
    for (let page=1;;page++) {
      const batch = await get('pulls?state=open&base='+ref+'&per_page=100&page='+page);
      check(Array.isArray(batch));
      pulls.push(...batch);
      if (batch.length<100) break;
    }
    pulls.sort((a,b) => timestamp(a.created_at)-timestamp(b.created_at) || a.number-b.number);
    const reserved = new Set();
    const snapshots = byConfig.get(config) || new Map();
    byConfig.set(config, snapshots);
    for (const pr of pulls) {
      let chosen;
      try { chosen = selection(pr.body,rows); } catch { continue; }
      const {tiles,sites} = chosen;
      if (tiles.some(t=>reserved.has(t))) continue;
      const sha = pr.head.sha;
      check(typeof sha==='string' && /^[0-9a-f]{40}$/.test(sha));
      // Only a missing or malformed register is skipped. A network failure
      // must leave the last view in place with an explicit warning.
      let proposed = snapshots.get(sha);
      if (!proposed) {
        const raw = await get(file+sha,true,true);
        if (raw===null) continue;
        try { proposed = validate(raw,config); } catch { continue; }
        if (snapshots.size>=24) snapshots.delete(snapshots.keys().next().value);
        snapshots.set(sha,proposed);
      }
      try {
        for (const id of [...tiles,...sites]) {
          if (pr.draft && sites.includes(id) && equals(proposed[id],rows[id])) continue;
          candidate(proposed[id],pr,term);
          if (tiles.includes(id) && active(rows[id])) check(rows[id].pr===pr.number);
        }
      } catch { continue; }
      for (const id of [...tiles,...sites]) {
        const p = rows[id];
        if (tiles.includes(id)) {
          reserved.add(id);
          p.owner = pr.user.login;
          p.claimed_at = pr.created_at;
        } else if (pr.draft && equals(proposed[id],p)) continue;
        // A proposed result, including 'approved', is never final before merge.
        p.status = pr.draft && tiles.includes(id) ? 'claimed' : 'in-review';
        p.pr = pr.number;
      }
    }
    return {rows,live:true,asOf:new Date(now).toISOString()};
  }

  return {read};
})();
if (typeof module!=='undefined') module.exports = PublicBoard;
