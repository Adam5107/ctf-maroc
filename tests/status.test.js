// Tests for the site logic in site/app.js (node --test tests/status.test.js)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const src = fs.readFileSync(path.join(__dirname, '..', 'site', 'app.js'), 'utf8');
const status = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return status;')();
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const t = new Date();
const day = n => iso(new Date(t.getFullYear(), t.getMonth(), t.getDate() + n));

test('finished, on now, soon, upcoming', () => {
  assert.equal(status({start: day(-5), end: day(-1)}).key, 'done');
  assert.equal(status({start: day(0), end: day(1)}).label, 'On now');
  assert.equal(status({start: day(1), end: day(2)}).label, 'Tomorrow');
  assert.equal(status({start: day(200), end: day(201)}).key, 'later');
});

test('deadline near or far', () => {
  assert.equal(status({start: day(60), end: day(61), reg_deadline: day(10)}).key, 'deadline');
  assert.equal(status({start: day(60), end: day(61), reg_deadline: day(40)}).key, 'reg');
  assert.equal(status({start: day(60), end: day(61), reg_deadline: day(0)}).label, 'Registration: last day');
});

test('online quals then on-site final', () => {
  assert.equal(status({start: day(90), end: day(91), quals_start: day(5), quals_end: day(6)}).label, 'Quals in 5 days');
  assert.equal(status({start: day(90), end: day(91), quals_start: day(-1), quals_end: day(0)}).label, 'Quals on now');
  assert.equal(status({start: day(20), end: day(21), quals_start: day(-10), quals_end: day(-9)}).label, 'Final in 20 days');
  assert.equal(status({start: day(0), end: day(1), quals_start: day(-10), quals_end: day(-9)}).label, 'Final on now');
});

test('Google Calendar link: exclusive end and title', () => {
  const s = src.slice(src.indexOf('const MONTHS'), src.indexOf('function where'));
  const gcal = new Function(s + ';return gcal;')();
  const u = new URL(gcal('Final: X', '2027-05-09', '2027-05-10', {format: 'onsite', city: 'Dakhla', country: 'Morocco', url: 'https://a.b', confirmed: true}));
  assert.equal(u.hostname, 'calendar.google.com');
  assert.equal(u.searchParams.get('dates'), '20270509/20270511');
  assert.equal(u.searchParams.get('text'), 'Final: X');
  assert.equal(u.searchParams.get('location'), 'Dakhla, Morocco');
});

test('every id app.js uses exists in index.html', () => {
  const html = fs.readFileSync(path.join(__dirname, '..', 'site', 'index.html'), 'utf8');
  const ids = new Set([...src.matchAll(/\$\('([\w-]+)'\)/g)].map(m => m[1]));
  for (const m of src.matchAll(/\[('[\w-]+'(?:,\s*'[\w-]+')*)\]\)\s*\$\(id\)/g))
    for (const id of m[1].match(/[\w-]+/g)) ids.add(id);
  const missing = [...ids].filter(id => !html.includes(`id="${id}"`));
  assert.deepEqual(missing, []);
});

test('WhatsApp message with quals and final', () => {
  const s = src.slice(src.indexOf('const MONTHS'), src.indexOf('function where'));
  global.location = {href: 'https://x.github.io/ctf-maroc/'};
  const share = new Function(s + ';return share;')();
  const t2 = new Date(), iso2 = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const q = iso2(new Date(t2.getFullYear() + 1, 0, 10)), f = iso2(new Date(t2.getFullYear() + 1, 2, 5));
  const u = new URL(share({id: 'x-1', name: 'X', format: 'hybrid', city: 'Paris', quals_start: q, start: f}));
  const text = u.searchParams.get('text');
  assert.equal(u.hostname, 'wa.me');
  assert.match(text, /^X: online quals on January 10, \d{4}, final on March 5, \d{4}, in Paris\./);
  assert.match(text, /https:\/\/x\.github\.io\/ctf-maroc\/#x-1$/);
});

test('every foreign country in the data has a region', () => {
  const s = src.slice(src.indexOf('const MONTHS'), src.indexOf('let all'));
  const region = new Function(s + ';return region;')();
  const yaml = fs.readFileSync(path.join(__dirname, '..', 'data', 'events.yaml'), 'utf8');
  const countries = new Set([...yaml.matchAll(/^  country: (.+)$/gm)].map(m => m[1].trim()))
  const missing = [...countries].filter(c => !['Morocco', 'Online', 'TBA'].includes(c) && !region({country: c}));
  assert.deepEqual(missing, []);
});

test('filters: Americas region and My CTFs', () => {
  const store = {'ctf-maroc-favoris': JSON.stringify(['b'])};
  const ui = {'f-type': {value: 'all'}, 'f-where': {value: 'americas'}, 'f-city': {value: ''}, 'f-year': {value: ''},
              'f-level': {value: ''}, 'f-novisa': {checked: false}, 'f-travel': {checked: false}, 'f-free': {checked: false}, 'f-past': {checked: false}, 'f-fav': {checked: false}, 'f-q': {value: ''}};
  const body = src.slice(src.indexOf('const MONTHS'), src.indexOf('function tags'));
  const make = new Function('$', 'localStorage', body + ';return (ev) => { all = ev; return filtered().map(e => e.id); };');
  const run = make(id => ui[id], {getItem: k => store[k] ?? null, setItem: () => {}});
  const ev = [{id: 'a', country: 'United States', format: 'hybrid', _st: {key: 'later'}},
              {id: 'b', country: 'France', format: 'onsite', _st: {key: 'later'}}];
  assert.deepEqual(run(ev), ['a']);
  ui['f-where'].value = 'all'; ui['f-fav'].checked = true;
  assert.deepEqual(run(ev), ['b']);
  ui['f-fav'].checked = false; ui['f-travel'].checked = true;
  ev[0].travel_covered = 'partial'; ev[1].travel_covered = 'unknown';
  assert.deepEqual(run(ev), ['a'], 'Travel help keeps yes and partial');
  ui['f-travel'].checked = false; ui['f-free'].checked = true;
  ev[0].fees = 'unknown'; ev[1].fees = 'free';
  assert.deepEqual(run(ev), ['b'], 'Free keeps only fees: free');
  ui['f-free'].checked = false; ui['f-type'].value = 'direct';
  ev[0].quals_start = '2027-01-01';
  assert.deepEqual(run(ev), ['b'], 'No qualifier keeps on-site CTFs with no selection');
});

test('every region of the Where filter exists in app.js', () => {
  const html = fs.readFileSync(path.join(__dirname, '..', 'site', 'index.html'), 'utf8');
  const sel = html.slice(html.indexOf('id="f-where"'), html.indexOf('</select>', html.indexOf('id="f-where"')));
  const values = [...sel.matchAll(/value="([^"]+)"/g)].map(m => m[1]).filter(v => !['all', 'ma', 'abroad'].includes(v));
  const REGION = new Function(src.slice(src.indexOf('const REGION'), src.indexOf('const region')) + ';return REGION;')();
  for (const v of values) assert.ok(v in REGION, v);
});

test('filters go into the address and come back', () => {
  const s = src.slice(src.indexOf('const URL_FILTERS'), src.indexOf("fetch('events.json')"));
  const opts = {'f-type': ['upcoming', 'all', 'onsite'], 'f-where': ['all', 'ma', 'mena'], 'f-city': [''], 'f-year': ['all', '1'], 'f-level': ['all']};
  const make = () => {
    const els = {};
    for (const [id, o] of Object.entries(opts)) {
      const el = {tagName: 'SELECT', type: 'select-one', _v: o[0]};
      Object.defineProperty(el, 'value', {get() { return this._v; }, set(v) { this._v = o.includes(v) ? v : ''; }});
      els[id] = el;
    }
    els['f-q'] = {tagName: 'INPUT', type: 'search', value: ''};
    els['f-novisa'] = {tagName: 'INPUT', type: 'checkbox', checked: false};
    els['f-travel'] = {tagName: 'INPUT', type: 'checkbox', checked: false};
    els['f-free'] = {tagName: 'INPUT', type: 'checkbox', checked: false};
    els['f-past'] = {tagName: 'INPUT', type: 'checkbox', checked: false};
    return els;
  };
  const run = (search, els) => {
    const loc = {search, pathname: '/ctf-maroc/', hash: ''}, hist = {url: null, replaceState(a, b, u) { this.url = u; }};
    const fns = new Function('$', 'location', 'history', s + ';return {readUrlFilters, writeUrlFilters};')(id => els[id], loc, hist);
    fns.readUrlFilters();
    return {fns, hist};
  };
  const a = make();
  const {hist} = run('?type=onsite&where=ma&novisa=1&year=9', a);
  assert.equal(a['f-type'].value, 'onsite');
  assert.equal(a['f-where'].value, 'ma');
  assert.equal(a['f-novisa'].checked, true);
  assert.equal(a['f-year'].value, 'all', 'an unknown value falls back to the default');
  const b = make(), r = run('', b);
  b['f-type'].value = 'onsite'; b['f-q'].value = ' dakhla '; b['f-past'].checked = true;
  r.fns.writeUrlFilters();
  assert.equal(r.hist.url, '?q=dakhla&type=onsite&past=1');
  b['f-type'].value = 'upcoming'; b['f-q'].value = ''; b['f-past'].checked = false;
  r.fns.writeUrlFilters();
  assert.equal(r.hist.url, '/ctf-maroc/');
  assert.equal(hist.url, null);
});

test('visa reminder: on-site, visa needed, within 75 days', () => {
  const visaSoon = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return visaSoon;')();
  const got = visaSoon([
    {id: 'a', visa: 'required', format: 'onsite', start: day(40)},
    {id: 'b', visa: 'required', format: 'onsite', start: day(100)},
    {id: 'c', visa: 'none', format: 'onsite', start: day(10)},
    {id: 'd', visa: 'required', format: 'online', start: day(10)},
    {id: 'e', visa: 'required', format: 'hybrid', start: day(20), quals_start: day(-20)},
    {id: 'h', visa: 'required', format: 'onsite', start: day(3)},
    {id: 'f', visa: 'required', format: 'onsite', start: day(-3)},
    {id: 'g', visa: 'required', format: 'hybrid', start: day(5), final_tbd: true},
    {id: 'i', visa: 'required', format: 'onsite', start: day(30), origin: 'ctftime', country: 'France'},
  ]).map(e => e.id);
  assert.deepEqual(got, ['e', 'a']);
});

test('eventsLd: upcoming CTFs as schema.org Event, without finished ones or TBA places', () => {
  const body = src.slice(src.indexOf('const MODE'), src.indexOf("fetch('events.json')"));
  const tbaSrc = src.slice(src.indexOf('const tba'), src.indexOf('\n', src.indexOf('const tba')));
  const eventsLd = new Function(tbaSrc + ';' + body + ';return eventsLd;')();
  const ld = eventsLd([
    {id: 'a', name: 'A', format: 'hybrid', city: 'Tangier', country: 'Morocco', start: '2027-04-02', end: '2027-04-03', _st: {key: 'later'}},
    {id: 'b', name: 'B', format: 'online', city: 'Online', country: 'Online', start: '2027-01-01', url: 'https://x.test', _st: {key: 'later'}},
    {id: 'c', name: 'C', format: 'onsite', city: 'TBA', country: 'TBA', start: '2027-01-01', _st: {key: 'later'}},
    {id: 'd', name: 'D', format: 'onsite', city: 'Rabat', country: 'Morocco', start: '2025-01-01', _st: {key: 'done'}},
  ]);
  assert.equal(ld['@context'], 'https://schema.org');
  assert.deepEqual(ld['@graph'].map(e => e.name), ['A', 'B']);
  assert.equal(ld['@graph'][0].eventAttendanceMode, 'https://schema.org/MixedEventAttendanceMode');
  assert.equal(ld['@graph'][0].location.address.addressLocality, 'Tangier');
  assert.equal(ld['@graph'][1].location['@type'], 'VirtualLocation');
  assert.equal(ld['@graph'][1].endDate, '2027-01-01');
});

test('offline: service worker files and manifest icons exist', () => {
  const site = path.join(__dirname, '..', 'site');
  const sw = fs.readFileSync(path.join(site, 'sw.js'), 'utf8');
  const core = JSON.parse(sw.match(/const CORE = (\[[^\]]+\])/)[1].replace(/'/g, '"'));
  for (const f of core.filter(f => f !== './')) assert.ok(fs.existsSync(path.join(site, f)), f);
  const man = JSON.parse(fs.readFileSync(path.join(site, 'manifest.webmanifest'), 'utf8'));
  for (const i of man.icons) assert.ok(fs.existsSync(path.join(site, i.src)), i.src);
});

test('print: the list stays, filters and buttons go', () => {
  const css = fs.readFileSync(path.join(__dirname, '..', 'site', 'style.css'), 'utf8');
  const print = css.slice(css.indexOf('@media print'));
  assert.ok(print.length > 20);
  for (const sel of ['.filters', '.star', '.cal', '.guide']) assert.ok(print.includes(sel), sel);
  assert.ok(!/\.ev\{[^}]*display:none/.test(print));
});

test('quals reminder: on-site final, online quals within 14 days', () => {
  const qualsSoon = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return qualsSoon;')();
  const got = qualsSoon([
    {id: 'a', format: 'hybrid', quals_start: day(10), start: day(60)},
    {id: 'b', format: 'hybrid', quals_start: day(20), start: day(60)},
    {id: 'c', format: 'hybrid', quals_start: day(0), start: day(30)},
    {id: 'd', format: 'hybrid', quals_start: day(-1), start: day(30)},
    {id: 'e', format: 'online', quals_start: day(5), start: day(30)},
    {id: 'f', format: 'hybrid', quals_start: day(5), start: day(30), origin: 'ctftime', country: 'France'},
  ]).map(e => e.id);
  assert.deepEqual(got, ['c', 'a']);
});

test('My CTFs as .ics: VEVENTs of the files merged in one calendar', () => {
  const mergeIcs = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return mergeIcs;')();
  const one = id => `BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:${id}\r\nBEGIN:VALARM\r\nTRIGGER:-P3D\r\nEND:VALARM\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n`;
  const out = mergeIcs([one('a'), '', one('b')]);
  assert.equal((out.match(/BEGIN:VEVENT/g) || []).length, 2);
  assert.equal((out.match(/BEGIN:VCALENDAR/g) || []).length, 1);
  assert.ok(out.includes('UID:a\r\nBEGIN:VALARM') && out.includes('UID:b'));
  assert.ok(!/[^\r]\n/.test(out));
  assert.ok(out.endsWith('END:VCALENDAR\r\n'));
});

test('Schengen visa window: 6 months to 15 days before, on-site in Schengen only', () => {
  const schengenWindow = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return schengenWindow;')();
  const w = schengenWindow({format: 'onsite', visa: 'required', country: 'France', start: '2027-03-26'});
  assert.equal(w.text, 'Schengen visa: apply between September 26, 2026 and March 11.');
  assert.match(schengenWindow({format: 'hybrid', visa: 'required', country: 'Switzerland', start: '2027-02-05', quals_start: '2027-01-01'}).text, /if your team qualifies\.$/);
  assert.equal(schengenWindow({format: 'onsite', visa: 'required', country: 'Japan', start: '2027-02-20'}), null);
  assert.equal(schengenWindow({format: 'online', visa: 'required', country: 'France', start: '2027-02-20'}), null);
  assert.equal(schengenWindow({format: 'hybrid', visa: 'required', country: 'France', start: '2027-02-20', final_tbd: true}), null);
});

test('summary: upcoming on-site, Morocco, abroad with no visa', () => {
  const summaryLine = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return summaryLine;')();
  const st = key => ({key});
  assert.equal(summaryLine([
    {format: 'onsite', country: 'Morocco', _st: st('later')},
    {format: 'hybrid', country: 'Tunisia', visa: 'none', _st: st('soon')},
    {format: 'onsite', country: 'France', visa: 'required', _st: st('later')},
    {format: 'onsite', country: 'Morocco', _st: st('done')},
    {format: 'online', country: 'Online', _st: st('later')},
  ]), '3 upcoming on-site CTFs: 1 in Morocco, 2 abroad (1 with no visa).');
  assert.equal(summaryLine([]), '');
});

test('CTFtime listing on an estimated entry', () => {
  const s = src.slice(src.indexOf('const MONTHS'), src.indexOf('let all'));
  const escSrc = src.slice(src.indexOf("const esc"), src.indexOf("\n", src.indexOf("const esc")));
  const ctftimeHint = new Function(escSrc + ";" + s + ";return ctftimeHint;")();
  const h = {title: 'HackDay 2027 <Quals>', start: '2027-01-23', end: '2027-01-25', url: 'https://ctftime.org/event/9/'};
  const out = ctftimeHint({confirmed: false, ctftime_hint: h});
  assert.match(out, /“HackDay 2027 &lt;Quals&gt;”, January 23, 2027 to January 25, 2027/);
  assert.match(out, /href="https:\/\/ctftime\.org\/event\/9\/"/);
  assert.equal(ctftimeHint({confirmed: true, ctftime_hint: h}), '');
  assert.equal(ctftimeHint({confirmed: false}), '');
  assert.doesNotMatch(ctftimeHint({confirmed: false, ctftime_hint: {...h, url: 'javascript:x'}}), /href/);
});

test('deadline list: upcoming only, nearest first', () => {
  const fn = src.slice(src.indexOf('function deadlines'), src.indexOf('function renderAlerts'));
  const deadlines = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + fn + ';return deadlines;')();
  const ev = [{id: 'a', reg_deadline: day(30)}, {id: 'b', reg_deadline: day(-2)}, {id: 'c', reg_deadline: day(3)}, {id: 'd'}];
  assert.deepEqual(deadlines(ev).map(e => e.id), ['c', 'a']);
});

test('watchlist: text escaped, hidden when empty', () => {
  const fn = src.slice(src.indexOf('function renderWatch'), src.indexOf('function renderAlerts'));
  const els = {watch: {hidden: true}, 'watch-in': {innerHTML: ''}};
  const renderWatch = new Function('$', src.slice(src.indexOf('const esc'), src.indexOf('let all')) + fn + ';return renderWatch;')(id => els[id]);
  renderWatch([]);
  assert.equal(els.watch.hidden, true);
  renderWatch([{name: 'A <b>', what: 'no date', checked: '2026-12-18'}]);
  assert.equal(els.watch.hidden, false);
  assert.match(els['watch-in'].innerHTML, /A &lt;b&gt;/);
  assert.match(els['watch-in'].innerHTML, /checked/);
});

test('active filter count ignores defaults', () => {
  const activeFilters = new Function(src.slice(src.indexOf('const MONTHS'), src.indexOf('let all')) + ';return activeFilters;')();
  assert.equal(activeFilters({where: 'all', city: '', year: '', level: '', novisa: false}), 0);
  assert.equal(activeFilters({where: 'ma', city: 'Rabat', year: '2', level: '', novisa: true, past: true}), 5);
});

test('old French filter links still work', () => {
  const s = src.slice(src.indexOf('const URL_FILTERS'), src.indexOf('function resetFilters'));
  const els = {'f-q': {tagName: 'INPUT', type: 'search', value: ''}, 'f-type': {tagName: 'INPUT', type: 'text', value: 'place'},
    'f-where': {tagName: 'INPUT', type: 'text', value: 'all'}, 'f-city': {tagName: 'INPUT', type: 'text', value: ''},
    'f-year': {tagName: 'INPUT', type: 'text', value: ''}, 'f-level': {tagName: 'INPUT', type: 'text', value: ''},
    'f-novisa': {type: 'checkbox', checked: false}, 'f-travel': {type: 'checkbox', checked: false}, 'f-free': {type: 'checkbox', checked: false}, 'f-past': {type: 'checkbox', checked: false}};
  const fns = new Function('$', 'location', 'history', s + ';return {readUrlFilters};')(id => els[id], {search: '?ou=ma&sansvisa=1', pathname: '/', hash: ''}, {});
  fns.readUrlFilters();
  assert.equal(els['f-where'].value, 'ma');
  assert.equal(els['f-novisa'].checked, true);
});

test('place names: TBA is hidden', () => {
  const s = src.slice(src.indexOf('const MONTHS'), src.indexOf('function render()'));
  const where = new Function(src.slice(src.indexOf('const esc'), src.indexOf('\n', src.indexOf('const esc'))) + ';' + s + ';return where;')();
  assert.equal(where({format: 'onsite', city: 'TBA', country: 'TBA', venue: 'Venue to be announced'}), 'Place to be announced');
  assert.equal(where({format: 'onsite', city: 'Dakhla', country: 'Morocco', venue: 'Venue to be announced'}), 'Dakhla · Morocco');
  assert.equal(where({format: 'online'}), 'Online');
  assert.equal(where({format: 'onsite', city: 'Bucharest', country: 'Romania', venue: 'Bucharest, Romania'}), 'Bucharest · Romania');
  assert.equal(where({format: 'onsite', city: 'Dubai', country: 'United Arab Emirates', venue: 'UAE, Dubai'}), 'Dubai · United Arab Emirates');
  assert.equal(where({format: 'onsite', city: 'Rabat', country: 'Morocco', venue: 'ENSIAS'}), 'ENSIAS · Rabat · Morocco');
});

test('deadline card: next three, then the rest folded', () => {
  const fn = src.slice(src.indexOf('function regsCard'), src.indexOf('function renderAlerts'));
  const regsCard = new Function(src.slice(src.indexOf('const $'), src.indexOf('let all')) + fn + ';return regsCard;')();
  const ev = ['a', 'b', 'c', 'd', 'e'].map((id, i) => ({id, name: id.toUpperCase() + ' <x>', reg_deadline: day(i + 1), city: 'Rabat', confirmed: true}));
  const html = regsCard(ev);
  assert.match(html, /2 more deadlines/);
  assert.match(html, /A &lt;x&gt;/);
  assert.equal(regsCard(ev.slice(0, 3)).includes('<details>'), false);
  assert.match(regsCard([{...ev[0], format: 'online', confirmed: false}]), /Online · estimated/);
});
