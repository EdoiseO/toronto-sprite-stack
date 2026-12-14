// Every label from GitHub is text. Commands are built only from validated register IDs.
'use strict';
const $ = id => document.getElementById(id);
const config = JSON.parse($('data').textContent);
const {side, size, key, repo, branch} = config;
const readme = repo + '/blob/' + branch + '/README.md#claim-a-toronto-tile';
const player = config.hosted ? '/player/index.html' : config.server ? '/index.html' :
  'https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/';
const mobile = matchMedia('(max-width:880px)');
let {board} = config, rows, tiles, landmarks, suggestions;
let area = null, selected = null, focusPlace = null, filter = null, busy = false;
const panel = $('panel'), chart = $('plate'), query = $('query');
const group = 4, across = side / group;
const pad = n => String(n).padStart(2, '0');
const idAt = (r,c) => 'R' + pad(r+1) + '-C' + pad(c+1);
const tileAt = (x,y) => idAt(Math.floor((y-config.north)/size), Math.floor((x-config.west)/size));
const row = id => Number(id.slice(1,3)) - 1, col = id => Number(id.slice(5)) - 1;
const areaOf = id => Math.floor(row(id)/group)*across + Math.floor(col(id)/group);
const origin = a => [Math.floor(a/across)*group, (a%across)*group];
const inUse = t => ['claimed','in-review'].includes(t.status);
const recheck = t => t.status === 'unreviewed' && !!t.notes.trim();
const label = t => key[t.status][0];
const count = n => n.toLocaleString('en-CA');
const sites = config.sites.map(([name,x,y,pose]) => ({name,x,y,pose,id:tileAt(x,y)}));
const stops = config.stops.map(([street,n,x,y,hash,...views]) =>
  ({name:street+' · Stop '+n,street,n,x,y,hash,views,id:tileAt(x,y)}));

function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children.filter(v => v != null));
  return node;
}
const div = (cls, ...children) => el('div',cls,...children);
const text = str => el('p','',str);
const small = str => el('small','',str);
const title = str => el('h2','',str);
const mono = str => el('span','mono',str);
function icon(id) {
  if (config.hosted && id==='arrow') return null;
  if (config.hosted && id==='back') id = 'tiles';
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use = document.createElementNS(svg.namespaceURI,'use');
  svg.setAttribute('aria-hidden','true');
  svg.classList.add('icon');
  use.setAttribute('href','#'+id);
  svg.append(use);
  return svg;
}
function button(cls, action, ...children) {
  const b = el('button',cls,...children);
  b.type = 'button';
  b.addEventListener('click', action);
  return b;
}
function link(href, name, cls='', glyph=null) {
  const a = el('a',cls,glyph && icon(glyph),name);
  a.href = href;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  return a;
}
function pin(t) {
  const hint = recheck(t);
  const mark = el('span','pin',hint ? '?' : key[t.status][2]);
  mark.style.background = hint ? config.recheck : key[t.status][1];
  mark.setAttribute('aria-hidden','true');
  return mark;
}
function badge(t) {
  return el('span','badge',pin(t),label(t));
}
function setBoard(next) {
  board = next;
  rows = next.rows;
  tiles = Object.values(rows).filter(t => t.surface);
  landmarks = Object.values(rows).filter(t => t.home_tile).sort((a,b) => a.name.localeCompare(b.name,'en-CA'));
  suggestions = tiles.filter(t => recheck(t) || t.status === 'needs-work')
    .sort((a,b) => Number(recheck(a)) - Number(recheck(b)));
}
function places(id) { return landmarks.filter(t => t.home_tile === id); }
function stopFor(t) { return stops.find(s => s.id === t.id && t.notes.includes('('+s.hash+')')); }
function areaName(i) {
  const [r,c] = origin(i);
  return 'R'+pad(r+1)+'–'+pad(r+4)+' · C'+pad(c+1)+'–'+pad(c+4);
}
function nameOf(t) {
  const named = sites.filter(s => s.id === t.id);
  return named.find(s => t.notes.startsWith(s.name+' · '))?.name || places(t.id)[0]?.name ||
    named[0]?.name || stops.find(s => s.id === t.id)?.street ||
    ({land:'City block',mixed:'Shoreline',water:'Open water'})[t.surface];
}
function entry(t, name, description, place=null) {
  const b = button('row',() => choose(t.id,place), pin(place?.home_tile ? place : t),
    div('copy',el('strong','',name),small(description)),mono(t.id),icon('arrow'));
  const preview = active => {
    const target = $('cells').querySelector('[data-tile="'+t.id+'"]') ||
      $('cells').querySelector('[data-area="'+areaOf(t.id)+'"]');
    target?.classList.toggle('preview',active);
  };
  b.onmouseenter = b.onfocus = () => preview(true);
  b.onmouseleave = b.onblur = () => preview(false);
  return b;
}
function listing(t) {
  const stop = stopFor(t);
  const street = stop?.street.replace(' Street West',' St W').replace(' Street East',' St E');
  return entry(t,nameOf(t),recheck(t) && stop ? street+' · Stop '+stop.n : label(t));
}

// Only the overview is grouped. A claim always resolves to a single real tile ID.
function shade(t) {
  const item = el('span');
  if (t.status !== 'unreviewed') item.style.background = key[t.status][1]+'b8';
  return item;
}
function areaCell(i) {
  const [r,c] = origin(i);
  const subset = Array.from({length:16},(_,j) => rows[idAt(r+(j>>2),c+j%4)]);
  const marks = subset.filter(recheck), work = subset.filter(t => t.status === 'needs-work');
  const b = button(subset.every(t => t.surface === 'water') ? 'water':'',() => zoom(i),
    div('gridShade',...subset.map(shade)));
  const description = ['Area '+areaName(i), '16 tiles'];
  if (marks.length) description.push(marks.length+' to recheck');
  if (work.length) description.push(work.length+' need work');
  if (marks.length || work.length) {
    const mark = pin(work[0] || marks[0]);
    if (marks.length+work.length > 1) mark.textContent = marks.length+work.length;
    b.append(mark);
  }
  b.dataset.area = i;
  b.setAttribute('aria-label',description.join(', '));
  return b;
}
function tileCell(t) {
  const b = button(t.surface,() => choose(t.id), el('span','tileID mono',t.id));
  b.dataset.tile = t.id;
  if (t.status !== 'unreviewed') b.style.backgroundColor = key[t.status][1]+'66';
  if (recheck(t) || t.status !== 'unreviewed') b.append(pin(t));
  b.classList.toggle('selected', t.id === selected);
  b.setAttribute('aria-pressed', t.id === selected);
  b.setAttribute('aria-label',[t.id,nameOf(t),label(t),recheck(t)?'recheck':''].filter(Boolean).join(', '));
  return b;
}
function navigation() {
  return [['West',-1,180,area%across===0],['North',-across,-90,area<across],
          ['South',across,90,area>=across*(across-1)],['East',1,0,area%across===across-1]]
    .map(([name,step,angle,disabled]) => {
      const b = button('',() => zoom(area+step),config.hosted ? name[0] : icon('arrow'));
      b.setAttribute('aria-label','Move '+name.toLowerCase());
      b.title = name;
      b.disabled = disabled;
      if (!config.hosted) b.firstChild.style.transform = 'rotate('+angle+'deg)';
      return b;
    });
}
function drawChart() {
  const zoomed = area !== null;
  const [r,c] = origin(area || 0);
  chart.classList.toggle('zoom',zoomed);
  $('city').style.left = -(c/group)*100+'%';
  $('city').style.top = -(r/group)*100+'%';
  $('labels').hidden = zoomed;
  $('areaTitle').replaceChildren(...(zoomed ?
    [button('',home,icon('back'),'All Toronto'), mono(areaName(area))] :
    [el('h1','','Choose an area')]));
  $('directions').replaceChildren(...(zoomed ? navigation():[]));
  $('hint').textContent = zoomed ? (config.hosted ? size+' m tiles' : 'Each tile is 128 m wide') :
    'Select an area to see its 16 tiles.';
  $('cells').setAttribute('aria-label',zoomed?'Choose one of 16 tiles':'Choose an area to see its tiles');
  const cells = zoomed ? Array.from({length:16},(_,i) => tileCell(rows[idAt(r+(i>>2),c+i%4)]))
                       : Array.from({length:64},(_,i) => areaCell(i));
  for (const cell of cells) cell.tabIndex = -1;
  (cells.find(b => b.classList.contains('selected')) || cells[0]).tabIndex = 0;
  $('cells').replaceChildren(...cells);
}
$('cells').onkeydown = e => {
  const n = area == null ? across : group;
  const index = Array.from($('cells').children).indexOf(e.target);
  const step = {ArrowLeft:-1, ArrowRight:1, ArrowDown:n, ArrowUp:-n}[e.key];
  if (!step || index < 0) return;
  e.preventDefault();
  if (Math.abs(step)===1 && Math.floor(index/n)!==Math.floor((index+step)/n)) return;
  const next = $('cells').children[index+step];
  if (!next) return;
  e.target.tabIndex = -1;
  next.tabIndex = 0;
  next.focus();
};
function navigate() {
  query.value = '';
  filter = null;
  drawChart();
  drawPanel();
  const target = selected ? panel.querySelector('h2') : $('cells').querySelector('[tabindex="0"]');
  if (target?.tagName === 'H2') target.tabIndex = -1;
  target?.focus({preventScroll:true});
  if (mobile.matches) (selected ? panel : document.querySelector('main')).scrollIntoView({block:'start'});
  else if (chart.getBoundingClientRect().top < 0) window.scrollTo(0,0);
}
function home() {
  const old = area;
  selected = focusPlace = area = null;
  navigate();
  if (old != null) {
    $('cells').children[0].tabIndex = -1;
    const back = $('cells').children[old];
    back.tabIndex = 0;
    back.focus({preventScroll:true});
  }
}
function zoom(i) {
  selected = focusPlace = null;
  area = i;
  navigate();
}
function choose(id, place=null) {
  selected = id;
  area = areaOf(id);
  focusPlace = place;
  navigate();
}

function overview() {
  let items = suggestions;
  if (area != null) items = items.filter(t => areaOf(t.id) === area);
  if (items.length) {
    const onlyHints = items.every(recheck);
    const list = div('list',...items.slice(0,3).map(listing));
    if (items.length>3) list.append(button('row',() => showList('suggestions'),'View all '+items.length,icon('arrow')));
    panel.append(div('stack',
      div('titleGroup',title(onlyHints?'Suggested rechecks':'Places to check'),
          text(onlyHints?'Check whether these earlier reports still apply to the current scene.':'Start with a reported issue or a previous finding.')),
      list));
  } else {
    panel.append(div('titleGroup',title(area==null?'Where to start':'Choose a tile'),
      text(area==null?'Choose an area or search for a place you know.':'Select a square to see its status, open the 3D view or start a claim.')));
  }
  const names = area == null ? landmarks : landmarks.filter(t => areaOf(t.home_tile)===area);
  const links = div('list');
  if (names.length) {
    const glyph = icon('landmark');
    glyph.classList.add('leading');
    links.append(button('row',() => showList('landmarks'),glyph,
      div('copy',el('strong','',area==null?'Browse landmarks':'Landmarks here')),small(names.length),icon('arrow')));
  }
  const active = tiles.filter(inUse);
  if (active.length) links.append(button('row',() => showList('pending'),icon('flag'),div('copy','Work in progress'),small(active.length),icon('arrow')));
  if (links.children.length) panel.append(links);
  const local = area == null ? tiles : tiles.filter(t => areaOf(t.id)===area);
  const done = local.filter(t => ['ok','needs-work','approved'].includes(t.status)).length;
  const progress = el('progress');
  progress.max = local.length;
  progress.value = done;
  progress.setAttribute('aria-label','Tiles reviewed');
  panel.append(div('stack rule',
    div('group',div('counts',el('strong','','Tiles reviewed'),mono(count(done)+' / '+count(local.length))),progress),
    small(area==null?'Railway Lands and Harbourfront · 128 m tiles':'This area covers 512 × 512 metres.')));
}
function showList(value) {
  filter = value;
  query.value = '';
  selected = focusPlace = null;
  drawChart();
  drawPanel();
  $('panel').querySelector('button')?.focus({preventScroll:true});
  if (mobile.matches) window.scrollTo(0,0);
}
function results() {
  let items, heading;
  if (filter==='landmarks') {
    heading = area==null?'Landmarks':'Landmarks here';
    items = landmarks.filter(t => area==null || areaOf(t.home_tile)===area)
      .map(t => () => entry(rows[t.home_tile],t.name,label(t),t));
  } else if (filter) {
    heading = filter==='pending'?'Work in progress':filter==='suggestions'?'Places to check':key[filter][0];
    const groupRows = filter==='pending'?tiles.filter(inUse):filter==='suggestions'?
      suggestions.filter(t => area==null || areaOf(t.id)===area):tiles.filter(t => t.status===filter);
    items = groupRows.map(t => () => listing(t));
  } else {
    heading = 'Search results';
    const normalize = s => s.normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g,'');
    const raw = query.value.trim();
    const exact = raw.match(/^(?:r\s*)?(\d{1,2})[-\s,]*c\s*(\d{1,2})$/i) || raw.match(/^(\d{1,2})[\s,]+(\d{1,2})$/);
    const term = normalize(exact?idAt(Number(exact[1])-1, Number(exact[2])-1):raw);
    items = [];
    const contains = str => term && normalize(str).includes(term);
    const seen = new Set();
    const add = (t,name,desc,p=null) => {
      const id = t.id+normalize(name);
      if (seen.has(id)) return;
      seen.add(id);
      items.push(() => entry(t,name,desc,p));
    };
    for (const t of tiles) if (contains(t.id)) add(t,nameOf(t),label(t));
    for (const t of landmarks) if (contains(t.id) || contains(t.name)) add(rows[t.home_tile],t.name,'Landmark · '+label(t),t);
    for (const s of sites) if (contains(s.name)) add(rows[s.id],s.name,label(rows[s.id]),s);
    for (const s of stops) if (contains(s.name) || contains(s.street+s.n) || term===s.hash)
      add(rows[s.id],s.name,label(rows[s.id]),s);
  }
  panel.append(div('flex',title(heading),button('link',() => {filter=null;query.value='';drawPanel();query.focus()},'Close',icon('close'))));
  const n = items.length;
  $('announce').textContent = count(n)+' results';
  if (!n) {
    panel.append(text('No matches. Try R16-C16, CN Tower or Front Street West.'));
    return;
  }
  const list = div('list resultList');
  let shown = 0;
  function more() {
    const start = shown;
    shown = Math.min(n,start+40);
    list.append(...items.slice(start,shown).map(make => make()));
    if (shown < n) list.append(button('row',e => { e.currentTarget.remove(); more(); },'Show more',small(count(n-shown)+' left')));
    if (start) list.children[start].focus();
  }
  more();
  panel.append(list);
}
function drawPanel() {
  panel.replaceChildren();
  const searching = Boolean(query.value.trim() || filter);
  document.querySelector('main').classList.toggle('searching',searching);
  if (searching) results();
  else if (selected) detail(rows[selected]);
  else overview();
}
query.oninput = () => {filter = null; drawPanel()};
query.onkeydown = e => {
  if (e.key==='Enter' || e.key==='ArrowDown') {
    const first = panel.querySelector('.resultList button');
    if (first) e.key==='Enter'?first.click():first.focus();
  }
};
function finding(t) {
  const hint = recheck(t);
  const box = div('note',el('h3','',hint?'Why recheck this tile?':'Review note'));
  const [first,...later] = t.notes.split('\n');
  const evidence = first.match(/^(.*?) · (.+\.) ([^.()]+, stop \d+) \(([a-f0-9]{16})\)\. Needs changes reported on model ([a-f0-9]{16})\. (https:\/\/github\.com\/EdoiseO\/toronto-sprite-stack\/issues\/1#issuecomment-\d+)$/);
  if (evidence) {
    const [,name,issue,street,hash,model,url] = evidence;
    const d = el('details','',el('summary','','Original report'));
    if (later.length) box.append(text(later.join('\n')));
    (later.length ? d : box).append(text(issue),small(street+' · Different build'));
    d.append(
      div('group',small(name+' · Model '+model),small('Stop key '+hash),link(url,'Read on GitHub')));
    box.append(d);
  } else box.append(text(t.notes));
  return box;
}
function poseFor(t) {
  const site = sites.find(s => s.id===t.id && s.name===focusPlace?.name) ||
    sites.find(s => s.id===t.id && s.name===nameOf(t));
  if (focusPlace?.pose || site?.pose) return focusPlace?.pose || site.pose;
  const x = focusPlace?.x ?? site?.x ?? config.west + (col(t.id)+.5)*size;
  const y = focusPlace?.y ?? site?.y ?? config.north + (row(t.id)+.5)*size;
  const clamp = n => Math.max(-1750,Math.min(1750,n));
  return [clamp(x),clamp(y),t.surface==='water'?0:65,0,65,
    Math.max(390,5*(Math.abs(x-clamp(x))+64),4*(Math.abs(y-clamp(y))+64))];
}
function cameraLink(pose,night) {
  const time = night?'2026-12-14T00:10Z':'2026-12-13T18:00Z';
  return player+'#city?at='+time+'&pose='+pose.join(',');
}
function views(t) {
  const stop = focusPlace?.views ? focusPlace : stopFor(t);
  const box = div('group',el('h3','',config.hosted?'Explore in 3D':config.server?'Local 3D scene':'Public 3D scene'));
  const links = div('actions');
  let pose = poseFor(t);
  const draw = () => {
    links.replaceChildren(link(cameraLink(pose,false),'Day','action','day'), link(cameraLink(pose,true),'Night','action','night'));
    if (config.server) links.append(button('action',() => phone(pose),icon('phone'),'Phone'));
  };
  if (stop) {
    const select = el('select','action');
    select.setAttribute('aria-label','Camera position');
    ['Tile overview','One side of the street','Opposite side'].forEach((name,i) => select.add(new Option(name,i)));
    select.onchange = () => { pose = stop.views[Number(select.value)-1] || poseFor(t); draw(); };
    box.append(select);
  }
  draw();
  box.append(links);
  if (!config.server) box.append(small('The published scene can differ from your checkout.'));
  if (Math.abs(pose[0])===1750 || Math.abs(pose[1])===1750) box.append(small('Edge tile. The player centres farther inland.'));
  return box;
}
function detail(t) {
  const target = focusPlace?.home_tile && rows[focusPlace.id];
  const name = focusPlace?.name || nameOf(t);
  const head = div('titleGroup',
    div('flex',mono(t.id+' · '+({water:'Water',mixed:'Shoreline',land:'Land'})[t.surface]),badge(t)),
    title(name));
  if (target) head.append(small('Landmark · '+label(target)+' · '+target.id));
  panel.append(head);
  if (inUse(t)) {
    const since = new Date(t.claimed_at).toLocaleDateString('en-CA',{day:'numeric',month:'short',timeZone:'UTC'});
    const advice = t.status==='claimed' ? 'Someone is working on this tile.' :
      'This submission is under review. Only Phillip can approve a fix.';
    panel.append(div('group',el('strong','','@'+t.owner+' · Since '+since), text(advice),
      t.pr?link(repo+'/pull/'+t.pr,'View pull request #'+t.pr):small('Unlinked claims expire after 14 days.'),
      button('link',home,icon('tiles'),'Choose another tile')));
  } else if (t.status==='ok' || t.status==='approved') {
    const result = t.status==='ok'?'Checked. No changes needed.':
      board.live?'Fixed and approved.':'Marked approved locally. Confirm the merge on GitHub.';
    panel.append(div('group',el('strong','',result),
      t.pr ? link(repo+'/pull/'+t.pr,'See the report (#'+t.pr+')') : null,
      button('link',() => claim(t,target),'Start a fresh review')));
  } else {
    panel.append(div('group',button('action primary',() => claim(t,target),icon('flag'),'Start a claim',icon('arrow')),
      t.pr ? link(repo+'/pull/'+t.pr,'See the report (#'+t.pr+')') : null));
  }
  if (t.notes.trim()) panel.append(finding(t));
  panel.append(views(t));
  const here = places(t.id), nearby = landmarks.filter(p => p.other_tiles.includes(t.id));
  if (here.length || nearby.length) {
    const list = div('list');
    for (const p of [...here,...nearby]) {
      const home = p.home_tile === t.id;
      list.append(entry(rows[p.home_tile],p.name,home?'Landmark · '+label(p):'Nearby · Open home tile',p));
      if (home && p.notes) list.append(div('card',finding(p)));
    }
    panel.append(div('group rule',el('h3','','Landmarks'),list));
  }
  panel.append(button('link',() => zoom(area),icon('back'),'Back to this area'));
}

const dialog = $('dialog'), content = $('content');
function modal(heading,...children) {
  $('dialogTitle').textContent = heading;
  content.replaceChildren(...children.filter(v => v != null));
  dialog.showModal();
  dialog.scrollTop = 0;
}
function phone(pose) {
  const frame = el('iframe');
  frame.title = '346 × 208 Toronto player';
  const switchTo = night => {
    frame.src = cameraLink(pose,night).replace('/index.html','/phone.html');
    dayButton.setAttribute('aria-pressed',!night);
    nightButton.setAttribute('aria-pressed',night);
  };
  const dayButton = button('action primary',() => switchTo(false),icon('day'),'Day');
  const nightButton = button('action primary',() => switchTo(true),icon('night'),'Night');
  const view = div('',frame);
  view.id = 'phoneView';
  modal('Phone view · 346 × 208',view,div('actions',dayButton,nightButton),
        text('Orbit slowly. Check the silhouette, quiet glass and grouped lights. The same rooms should stay lit as you turn.'));
  switchTo(false);
}
function commandBox(value) {
  const code = el('code','command');
  // Break only between arguments. Copy the original ASCII spaces and hyphens.
  const set = command => code.replaceChildren(...command.split(/( +)/).map(
    token => token.startsWith(' ') ? token : el('span','',token)));
  set(value);
  const copy = button('action primary',async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      copy.replaceChildren(icon('check'),'Copied');
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      copy.replaceChildren('Selected · Press ⌘C or Ctrl+C');
    }
  },icon('copy'),'Copy command');
  const box = div('group',code,copy);
  box.setValue = next => {
    set(next);
    copy.replaceChildren(icon('copy'),'Copy command');
  };
  return box;
}
function claim(t,target) {
  const form = div('group');
  const cmd = commandBox('');
  const update = () => {
    const sites = Array.from(form.querySelectorAll('input:checked'),item => ' --landmark '+item.value);
    cmd.setValue('python3 coverage/work.py claim '+t.id+sites.join('')+' --publish');
  };
  const choices = places(t.id);
  if (choices.length) {
    form.append(el('h3','','Include a landmark?'));
    for (const p of choices) {
      const box = el('input');
      box.type = 'checkbox';
      box.value = p.id;
      box.checked = p.id === target?.id;
      box.onchange = update;
      form.append(el('label','',box,p.name));
    }
  }
  update();
  modal('Claim '+t.id,
    text('Run this in a clean checkout. It checks for competing claims, pushes a new branch and opens a public draft pull request under your account.'),
    !board.live || !config.server || !$('notice').hidden ? small('This copy may miss recent claims. The command checks again before publishing.') : null,
    choices.length ? form : null,cmd,
    link(readme,'First time? Follow the setup steps'));
}
function legend() {
  const box = div('list');
  for (const [status,[name]] of Object.entries(key)) {
    const total = tiles.filter(t => t.status === status).length;
    const item = button('row',() => { dialog.close(); showList(status) },
      pin({status,notes:''}),div('copy',name),mono(count(total)),total ? icon('arrow'):null);
    item.disabled = !total;
    box.append(item);
  }
  modal('Map key',box,
    div('flex',pin({status:'unreviewed',notes:'hint'}),div('copy','Suggested recheck'),mono(count(tiles.filter(recheck).length))),
    text('A question mark flags a previous note on an unreviewed tile. Numbers group nearby findings. Select a status above to browse its tiles.'));
}
function guide() {
  modal('How it works',
    div('group',el('h3','','1. Find a tile'),text('Select an area, then one of its 16 tiles. You can also search by place, street stop or ID. The arrow keys move through the map. Escape goes back.')),
    div('group',el('h3','','2. Start a claim'),text('Copy the command for your tile. Run it in your checkout to open a public draft PR. That PR holds your place until it closes or merges.')),
    div('group',el('h3','','3. Check and submit'),text('Compare the scene by day and night at desktop and phone size. Submit your finding in the draft. Only Phillip can approve a fix by someone else.')),
    config.hosted ? small('Claims refresh on opening and every five minutes while visible. The 3D scene is the published version. Check edits in your checkout. The player can fetch public scores and, if you choose live weather, Toronto conditions from Open-Meteo.') : null,
    link(readme,'Open the step-by-step guide'));
}
function info() {
  modal('Map credits',
    text('Toronto Sprite Stack by Phillip Onofua. The illustration looks straight down on the 4,096 m square in the 3D scene, with north at the top. It omits moving actors.'),
    text('Contains information licensed under the Open Government Licence – Toronto.'),
    link('https://www.openstreetmap.org/copyright','© OpenStreetMap contributors, ODbL'),
    link(repo+'/blob/'+branch+'/source/Sources%20and%20credits.md','Survey and artwork credits'),
    link(repo+'/blob/'+branch+'/coverage/tiles.geojson','Open the GitHub grid'));
}
function sourceInfo() {
  const asOf = new Date(board.asOf).toLocaleString('en-CA',{dateStyle:'medium',timeStyle:'short'});
  modal('Saved copy',
    text((board.live?'GitHub snapshot':'Local register')+' · '+asOf.replace(/\.$/,'')+'. This file does not refresh.'),
    text('Open the map from your checkout to include active pull requests. Use Refresh after opening or updating a draft.'),
    commandBox('python3 coverage/map.py'),link(readme,'Setup and claim instructions'));
}
function sourceLabel(failed=false) {
  const live = board.live && config.server && !failed;
  const paused = Date.now()<retryAt;
  $('sync').classList.toggle('verified',live);
  $('sync').classList.toggle('failed',failed);
  $('sync').setAttribute('aria-busy',busy);
  const time = new Date(board.asOf).toLocaleTimeString('en-CA',{hour:'numeric',minute:'2-digit'});
  $('sync').setAttribute('aria-disabled',paused || busy);
  $('source').textContent = busy?'Checking…':paused?'Paused':failed?'Retry':live?'GitHub':config.server?'Local file':'Saved copy';
  if (live && !busy) $('source').append(el('span','stamp',' · '+time));
  $('sync').title = config.server?'Refresh coverage':'About this snapshot';
  $('sync').setAttribute('aria-label',$('sync').title+' · '+$('source').textContent);
  $('sync').querySelector('svg').style.display = config.server?'':'none';
}
async function localBoard() {
  const res = await fetch('/tiles',{headers:{'X-Toronto-Map':'1'},cache:'no-store',signal:AbortSignal.timeout(45000)});
  if (!res.ok) throw new Error('Refresh failed');
  return res.json();
}
const refreshPeriod = 5*60*1000;
let lastAttempt = 0, retryAt = 0, refreshTimer;
function checkIfDue() {
  clearTimeout(refreshTimer);
  if (document.hidden || busy) return;
  // If an early timer or tab resume arrives before the deadline, keep the
  // next check scheduled. Hidden tabs resume through visibilitychange.
  const remaining = (retryAt || lastAttempt+refreshPeriod) - Date.now();
  if (remaining>0) refreshTimer = setTimeout(checkIfDue,Math.min(remaining,refreshPeriod));
  else refresh();
}
async function refresh() {
  if (!config.server) return sourceInfo();
  if (busy || Date.now()<retryAt) return;
  busy = true;
  retryAt = 0;
  lastAttempt = Date.now();
  sourceLabel();
  const message = $('notice');
  try {
    const next = await (config.hosted ? PublicBoard.read(config) : localBoard());
    const same = board.live===next.live && JSON.stringify(board.rows)===JSON.stringify(next.rows);
    if (same) board = next;
    else {
      const active = document.activeElement?.dataset;
      const claimed = dialog.open && content.querySelector('.command') && selected && inUse(next.rows[selected]);
      const showingKey = dialog.open && $('dialogTitle').textContent==='Map key';
      if (claimed) dialog.close();
      setBoard(next);
      drawChart();
      drawPanel();
      if (showingKey) legend();
      if (claimed) panel.querySelector('h2')?.scrollIntoView({block:'nearest'});
      if (active?.area) $('cells').children[Number(active.area)]?.focus({preventScroll:true});
      if (active?.tile) $('cells').querySelector('[data-tile="'+active.tile+'"]')?.focus({preventScroll:true});
    }
    message.hidden = true;
    $('announce').textContent = board.live?'GitHub claims refreshed':'Local register refreshed';
  } catch (error) {
    if (config.hosted && error.retryAt) {
      retryAt = error.retryAt;
      const resume = new Date(retryAt);
      const time = resume.toDateString()===new Date().toDateString() ?
        resume.toLocaleTimeString('en-CA') :
        resume.toLocaleString('en-CA',{dateStyle:'medium',timeStyle:'medium'});
      message.textContent = 'GitHub asked us to wait. Showing a saved copy. Automatic checks resume at '+time;
    } else {
      message.textContent = config.online?'Could not check GitHub. Showing a saved copy. Retry before choosing a tile.':'Could not refresh. Check the local register and server.';
    }
    message.hidden = false;
  } finally {
    busy = false;
    sourceLabel(!message.hidden);
    if (config.hosted) checkIfDue();
  }
}
document.addEventListener('keydown',e => {
  if (dialog.open || e.ctrlKey || e.altKey || e.metaKey) return;
  if (e.key==='/' && e.target !== query) { e.preventDefault(); query.focus(); }
  if (e.key==='Escape') {
    if (query.value || filter) {query.value='';filter=null;drawPanel();query.focus();}
    else if (selected) zoom(area);
    else if (area!=null) home();
  }
});
$('home').onclick = home;
$('legend').onclick = legend;
$('guide').onclick = guide;
$('sync').onclick = refresh;
$('credits').onclick = info;
if (config.stale) {
  $('stale').hidden = false;
  $('rebuild').href = repo+'/blob/'+branch+'/CONTRIBUTING.md#coverage-map-exports';
  $('rebuild').target = '_blank';
  $('rebuild').rel = 'noopener noreferrer';
}
$('dismiss').onclick = () => dialog.close();
dialog.onclose = () => content.replaceChildren();
for (const [name,x,y,cls] of [
  ['City Hall',55,19],['King St W',19,43,'wide'],['Rogers Centre',43,54],
  ['Union Station',61.5,42.3,'station wide'],['Harbourfront',58,60],['Billy Bishop Airport',29,83,'wide'],
  ['Inner Harbour',77,77,'lake']
]) {
  const place = el('span',cls,name);
  place.style.left = x+'%';
  place.style.top = y+'%';
  $('labels').append(place);
}
setBoard(board);
drawChart();
drawPanel();
sourceLabel();
if (config.online) refresh();
if (config.hosted) document.addEventListener('visibilitychange',checkIfDue);
