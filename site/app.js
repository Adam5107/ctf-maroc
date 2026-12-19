{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const LEVEL = {beginner:'Beginner', intermediate:'Intermediate', advanced:'Advanced'};
const ELIG = {open:'Open to all', students_morocco:'Students in Morocco', academic_email:'University email', students_any:'Students, any country', uni_registered:'Registered universities', qualified:'By qualification'};
const FORMAT = {onsite:'On-site', hybrid:'Online quals + on-site final', online:'Online'};
const DAY = 86400000;

// Today as a local date (not toISOString).
const now = new Date();
const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
const parse = s => { if (!s) return null; const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const days = (a, b) => Math.round((b - a) / DAY);
const fmt = d => { const x = parse(d); return `${MONTHS[x.getMonth()]} ${x.getDate()}, ${x.getFullYear()}`; };
const short = d => `${MONTHS[d.getMonth()].slice(0, 3)} ${d.getDate()}`;
const inDays = n => n === 0 ? 'today' : n === 1 ? 'tomorrow' : `in ${n} days`;
// Lowercase without accents, for search.
const norm = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
// Region of a country (English names, as in the data).
const REGION = {
  mena: ['tunisia', 'algeria', 'egypt', 'united arab emirates', 'saudi arabia', 'qatar', 'jordan', 'senegal', "côte d'ivoire", 'ivory coast', 'rwanda', 'kenya', 'nigeria', 'ghana', 'south africa', 'oman', 'bahrain', 'kuwait', 'lebanon'],
  europe: ['france', 'spain', 'germany', 'italy', 'romania', 'netherlands', 'belgium', 'switzerland', 'united kingdom', 'portugal', 'poland', 'austria', 'czech republic', 'czechia', 'greece', 'sweden', 'norway', 'denmark', 'finland', 'hungary', 'bulgaria', 'croatia', 'luxembourg', 'malta', 'ireland', 'estonia', 'latvia', 'lithuania', 'slovenia', 'slovakia', 'serbia'],
  americas: ['united states', 'canada', 'brazil', 'mexico', 'argentina', 'chile'],
  asia: ['kazakhstan', 'uzbekistan', 'south korea', 'japan', 'singapore', 'india', 'indonesia', 'turkey', 'china', 'taiwan', 'malaysia', 'vietnam', 'australia', 'hong kong', 'thailand', 'philippines'],
};
const region = e => Object.keys(REGION).find(r => REGION[r].includes((e.country || '').toLowerCase())) || '';
const isMa = e => (e.country || '').toLowerCase() === 'morocco';
// Country -> flag file in flags/ (flag-icons, MIT).
const CC = {morocco:'ma', tunisia:'tn', algeria:'dz', egypt:'eg', 'united arab emirates':'ae', 'saudi arabia':'sa', qatar:'qa', jordan:'jo', senegal:'sn', "côte d'ivoire":'ci', 'ivory coast':'ci', kenya:'ke', nigeria:'ng', ghana:'gh', 'south africa':'za', rwanda:'rw', oman:'om', bahrain:'bh', kuwait:'kw', lebanon:'lb',
  france:'fr', spain:'es', germany:'de', italy:'it', romania:'ro', netherlands:'nl', belgium:'be', switzerland:'ch', 'united kingdom':'gb', portugal:'pt', poland:'pl', austria:'at', 'czech republic':'cz', czechia:'cz', greece:'gr', sweden:'se', norway:'no', denmark:'dk', finland:'fi', hungary:'hu', bulgaria:'bg', croatia:'hr', luxembourg:'lu', malta:'mt', ireland:'ie', estonia:'ee', latvia:'lv', lithuania:'lt', slovenia:'si', slovakia:'sk', serbia:'rs',
  'united states':'us', canada:'ca', brazil:'br', mexico:'mx', argentina:'ar', chile:'cl', kazakhstan:'kz', uzbekistan:'uz', 'south korea':'kr', japan:'jp', singapore:'sg', india:'in', indonesia:'id', turkey:'tr', china:'cn', taiwan:'tw', malaysia:'my', vietnam:'vn', australia:'au', 'hong kong':'hk', thailand:'th', philippines:'ph', israel:'il'};
const GLOBE = '<svg class="flag globe" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>';
function flag(e) {
  if (e.format === 'online') return GLOBE;
  const c = CC[(e.country || '').toLowerCase()];
  return c ? `<img class="flag" src="flags/${c}.svg" alt="" width="20" height="15" loading="lazy">` : '';
}
// How the CTF is played.
const STYLE = {jeopardy:'Jeopardy', 'attack-defense':'Attack-Defense', boot2root:'Boxes', koth:'King of the Hill', pentest:'Pentest', hardware:'Hardware'};
const styleOf = e => (e.style || []).filter(s => STYLE[s]).map(s => STYLE[s]).join(' → ');
const tba = s => /\b(tba|to be announced)\b/i.test(String(s || ''));
// Schengen area: apply no earlier than 6 months and no later than 15 days before you leave.
const SCHENGEN = ['france', 'switzerland', 'romania', 'germany', 'italy', 'spain', 'netherlands', 'belgium', 'portugal', 'poland', 'austria', 'greece', 'sweden', 'norway', 'denmark', 'finland', 'czech republic', 'czechia', 'hungary', 'bulgaria', 'croatia', 'luxembourg', 'malta', 'estonia', 'latvia', 'lithuania', 'slovenia', 'slovakia'];
function schengenWindow(e) {
  if (e.format === 'online' || e.final_tbd || e.visa !== 'required' || !SCHENGEN.includes((e.country || '').toLowerCase())) return null;
  const s = parse(e.start), from = new Date(s.getFullYear(), s.getMonth() - 6, s.getDate()), to = new Date(s.getFullYear(), s.getMonth(), s.getDate() - 15);
  const f = d => `${MONTHS[d.getMonth()]} ${d.getDate()}${d.getFullYear() !== s.getFullYear() ? ', ' + d.getFullYear() : ''}`;
  return {from, to, text: `Schengen visa: apply between ${f(from)} and ${f(to)}${e.quals_start || e.eligibility === 'qualified' ? ', if your team qualifies' : ''}.`};
}

// Estimated dates, but CTFtime already lists something that looks like it (added by build.py).
function ctftimeHint(e) {
  const h = e.ctftime_hint;
  if (!h || !h.start || e.confirmed) return '';
  const span = h.end && h.end !== h.start ? `${fmt(h.start)} to ${fmt(h.end)}` : fmt(h.start);
  const link = /^https:\/\//.test(h.url || '') ? ` <a href="${esc(h.url)}" rel="noopener">See it on CTFtime</a>` : '';
  return `<p class="hint">CTFtime lists “${esc(h.title)}”, ${esc(span)}. The dates above are estimated, this one is probably right.${link}</p>`;
}

// Status of a CTF, worked out when the page opens:
//  done       the final is over
//  live       the final is on today (or the online quals are)
//  reg / deadline  a registration deadline is known and not past (deadline if 14 days or less)
//  soon       next step (quals or final) within 30 days
//  later      everything else
function status(e) {
  const s = parse(e.start), f = parse(e.end) || s, dl = parse(e.reg_deadline);
  const qs = parse(e.quals_start), qe = parse(e.quals_end) || qs;
  if (f < today) return {key:'done', label:'Finished'};
  if (s <= today) return {key:'live', label: qs ? 'Final on now' : 'On now'};
  if (qs && qs <= today && qe >= today) return {key:'live', label:'Quals on now'};
  if (dl && dl >= today) {
    const n = days(today, dl);
    return {key: n <= 14 ? 'deadline' : 'reg', label: n === 0 ? 'Registration: last day' : `Registration: ${n} day${n === 1 ? '' : 's'} left`};
  }
  const next = qs && qe >= today ? qs : s, what = qs && qe >= today ? 'Quals' : (qs ? 'Final' : '');
  const n = days(today, next);
  if (n <= 30) return {key:'soon', label: what ? `${what} ${inDays(n)}` : inDays(n)[0].toUpperCase() + inDays(n).slice(1)};
  return {key:'later', label:'Upcoming'};
}

// On-site CTFs that only came from CTFtime (often local meetups) stay in the list, but not in the reminders.
const vetted = e => e.origin !== 'ctftime' || isMa(e);

// "My CTFs" as one .ics file: the .ics files of the followed CTFs, merged (quals, final and deadline included).
function mergeIcs(texts) {
  const ev = texts.flatMap(t => String(t).replace(/\r\n/g, '\n').match(/BEGIN:VEVENT\n[\s\S]*?\nEND:VEVENT/g) || []);
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ctf-calendar-maroc//my-ctfs//EN', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:My CTFs',
    ...ev.map(v => v.replace(/\n/g, '\r\n')), 'END:VCALENDAR', ''].join('\r\n');
}

// Counts shown at the top: upcoming CTFs, on-site, online, in Morocco.
function stats(list) {
  const live = list.filter(e => e._st.key !== 'done');
  const onsite = live.filter(e => e.format !== 'online');
  return {total: live.length, onsite: onsite.length, online: live.length - onsite.length, morocco: onsite.filter(isMa).length};
}

const CROWN = '<svg class="crown" viewBox="0 0 24 24" role="img" aria-label="Well-known CTF"><title>Well-known CTF</title><path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5z"/></svg>';

// Short list of unpicked filters: count of what's on besides the type tabs and search.
function activeFilters(v) {
  return ['where', 'city', 'year', 'level'].filter(k => v[k] && v[k] !== 'all').length
    + ['novisa', 'travel', 'free', 'top', 'fav', 'past'].filter(k => v[k]).length;
}

let all = [];

// "My CTFs": followed CTFs, kept in this browser only.
const FAV_KEY = 'ctf-maroc-favoris';
const favs = new Set((() => { try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch { return []; } })());
function toggleFav(id) {
  favs.has(id) ? favs.delete(id) : favs.add(id);
  try { localStorage.setItem(FAV_KEY, JSON.stringify([...favs])); } catch {}
}

function renderFavIcs() {
  const b = $('fav-ics'), n = all.filter(e => favs.has(e.id)).length;
  b.hidden = !n;
  b.textContent = `Export my ${n} CTF${n === 1 ? '' : 's'} (.ics)`;
}
async function downloadFavIcs() {
  const ids = all.filter(e => favs.has(e.id)).map(e => e.id);
  const texts = await Promise.all(ids.map(id => fetch(`ics/${encodeURIComponent(id)}.ics`).then(r => r.ok ? r.text() : '').catch(() => '')));
  const ics = mergeIcs(texts);
  if (!ics.includes('BEGIN:VEVENT')) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([ics], {type: 'text/calendar'}));
  a.download = 'my-ctfs.ics';
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function filtered() {
  const t = $('f-type').value, w = $('f-where').value, c = $('f-city').value,
        y = $('f-year').value, l = $('f-level').value, nv = $('f-novisa').checked, tr = $('f-travel').checked, free = $('f-free').checked, top = $('f-top').checked, past = $('f-past').checked, fav = $('f-fav').checked,
        q = norm($('f-q').value.trim());
  return all.filter(e => {
    if (fav && !favs.has(e.id)) return false;
    if (q && !norm([e.name, e.organizer, e.city, e.country, e.venue, e.notes].join(' ')).includes(q)) return false;
    if (t === 'place' && e.format === 'online') return false;
    if (t === 'online' && e.format !== 'online') return false;
    if (t === 'ma' && (e.format === 'online' || !isMa(e))) return false;
    // Travel paid: the organizers cover travel (fully or partly) to the on-site round.
    if (t === 'travel' && (e.format === 'online' || !['yes', 'partial'].includes(e.travel_covered))) return false;
    if (t === 'hybrid' && e.format !== 'hybrid') return false;
    // "No qualifier": you play on-site directly, with no online selection first.
    if (t === 'direct' && (e.format !== 'onsite' || e.quals_start || e.eligibility === 'qualified')) return false;
    if (w === 'ma' && !isMa(e)) return false;
    if (w === 'abroad' && (isMa(e) || e.format === 'online')) return false;
    if (w in REGION && (e.format === 'online' || region(e) !== w)) return false;
    if (c && e.city !== c) return false;
    if (y && !(e.years || []).includes(Number(y))) return false;
    if (l && e.level && e.level !== l) return false;
    if (nv && e.visa !== 'none') return false;
    if (tr && !['yes', 'partial'].includes(e.travel_covered)) return false;
    if (free && e.fees !== 'free') return false;
    if (top && !e.top) return false;
    if (!past && e._st.key === 'done') return false;
    return true;
  });
}

// Travel for a CTF abroad ("partial": lodging paid, or travel paid for some of the teams).
const TRAVEL = {yes: 'Travel paid', partial: 'Travel help', no: 'You pay travel'};
const VISA = {none: 'No visa', required: 'Visa needed', unknown: 'Check visa'};

function tags(e) {
  // "Upcoming" is the normal case, so it gets no badge: only news (on now, registration, soon) does.
  const t = e._st.key === 'later' ? [] : [`<span class="badge st-${e._st.key}">${esc(e._st.label)}</span>`];
  if (styleOf(e)) t.push(`<span class="badge style">${esc(styleOf(e))}</span>`);
  if (e.format === 'hybrid') t.push('<span class="badge fmt-hybrid">Online quals first</span>');
  if (e.format !== 'online' && !isMa(e)) t.push(`<span class="badge visa-${esc(e.visa || 'unknown')}">${VISA[e.visa] || VISA.unknown}</span>`);
  return t.join('');
}

function facts(e) {
  const f = [];
  if (e.quals_start) f.push(['Online quals', `${fmt(e.quals_start)}${e.quals_end && e.quals_end !== e.quals_start ? ' to ' + fmt(e.quals_end) : ''}`]);
  if (e.reg_deadline && parse(e.reg_deadline) >= today) f.push(['Register by', fmt(e.reg_deadline)]);
  if (e.eligibility) f.push(['Who', ELIG[e.eligibility] || e.eligibility]);
  if (e.level) f.push(['Level', LEVEL[e.level] || e.level]);
  if (e.team) f.push(['Team', e.team]);
  if (e.format !== 'online' && !isMa(e) && TRAVEL[e.travel_covered]) f.push(['Travel', TRAVEL[e.travel_covered]]);
  if (e.fees === 'free') f.push(['Cost', 'Free']);
  else if (e.fees && e.fees !== 'unknown') f.push(['Cost', e.fees]);
  return f.length ? `<dl class="facts">${f.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>` : '';
}

// "Add to Google Calendar" link for a period (all-day, end exclusive).
function gcal(title, start, end, e) {
  const d = s => s.replace(/-/g, '');
  const f = parse(end || start); f.setDate(f.getDate() + 1);
  const endX = `${f.getFullYear()}${String(f.getMonth() + 1).padStart(2, '0')}${String(f.getDate()).padStart(2, '0')}`;
  const p = new URLSearchParams({action: 'TEMPLATE', text: title, dates: `${d(start)}/${endX}`,
    location: e.format === 'online' ? 'Online' : [e.city, e.country].filter(Boolean).join(', '),
    details: [e.url, e.confirmed ? '' : 'Estimated date, check before you plan.'].filter(Boolean).join('\n')});
  return `https://calendar.google.com/calendar/render?${p}`;
}

function calLinks(e) {
  if (e._st.key === 'done') return '';
  const l = [];
  if (e.quals_start && parse(e.quals_end || e.quals_start) >= today) l.push(['Quals', gcal(`Online quals: ${e.name}`, e.quals_start, e.quals_end, e)]);
  l.push(e.final_tbd ? ['Quals', gcal(`Online quals: ${e.name}`, e.start, e.end, e)]
    : [e.quals_start ? 'Final' : 'CTF dates', gcal(e.quals_start ? `Final: ${e.name}` : e.name, e.start, e.end, e)]);
  if (e.reg_deadline && parse(e.reg_deadline) >= today) l.push(['Deadline', gcal(`Registration: ${e.name}`, e.reg_deadline, e.reg_deadline, e)]);
  return `<details class="cal"><summary>Add to calendar</summary><div class="menu">${l.map(([t, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">Google: ${esc(t)}</a>`).join('')}<a href="ics/${encodeURIComponent(e.id)}.ics" download>Apple or Outlook (.ics)</a></div></details>`;
}

// Ready-made message for the club group chat.
function share(e) {
  const page = new URL('#' + e.id, location.href).href;
  const when = e.quals_start && parse(e.quals_end || e.quals_start) >= today
    ? `online quals on ${fmt(e.quals_start)}, final on ${fmt(e.start)}` : `on ${fmt(e.start)}`;
  const place = e.format === 'online' ? 'online' : `in ${e.city}`;
  return 'https://wa.me/?text=' + encodeURIComponent(`${e.name}: ${when}, ${place}.\n${page}`);
}

function where(e) {
  if (e.format === 'online') return 'Online';
  const lc = x => String(x || '').toLowerCase();
  // CTFtime venues often repeat the city ("Bucharest, Romania"): keep only a real venue name.
  const venue = e.venue && ![e.city, e.country].some(x => x && lc(e.venue).includes(lc(x))) && !/^(uae|usa|uk)\b/i.test(e.venue) ? e.venue : '';
  return [...new Set([venue, e.city, e.country].filter(x => x && !tba(x)))].map(esc).join(' · ') || 'Place to be announced';
}

function card(e) {
  const s = parse(e.start), f = parse(e.end) || s;
  const span = f > s ? `to ${f.getMonth() === s.getMonth() ? f.getDate() : short(f)}` : '';
  const url = /^https:\/\//.test(e.url || '') ? e.url : null;
  const sw = schengenWindow(e);
  const more = [
    e.final_tbd ? `<p>The date shown is the online quals. The on-site final in ${esc(e.city)} has no date yet.</p>` : '',
    ctftimeHint(e),
    sw && sw.to >= today ? `<p>${esc(sw.text)}</p>` : '',
    e.organizer ? `<p class="muted">By ${esc(e.organizer)}</p>` : '',
    e.notes ? `<p>${esc(e.notes)}</p>` : '',
    e.checked ? `<p class="checked">Checked on ${esc(fmt(e.checked))}${/^https:\/\//.test(e.source || '') ? ` · <a href="${esc(e.source)}" rel="noopener">source</a>` : ''}</p>` : '',
  ].join('');
  return `<article class="ev${e.format === 'online' ? ' is-online' : ''}${e._st.key === 'done' ? ' is-done' : ''}${e._st.key === 'deadline' ? ' closing' : ''}${e.top ? ' top' : ''}" id="${esc(e.id)}">
  <div class="date" aria-hidden="true"><span class="mo">${esc(MONTHS[s.getMonth()].slice(0, 3))}</span><span class="d">${s.getDate()}</span><span class="to">${esc(span)}</span></div>
  <div class="body">
    <button type="button" class="star" data-fav="${esc(e.id)}" aria-pressed="${favs.has(e.id)}" aria-label="Follow ${esc(e.name)}" title="Follow">${favs.has(e.id) ? '★' : '☆'}</button>
    <h3>${e.top ? CROWN : ''}${url ? `<a href="${esc(url)}" rel="noopener">${esc(e.name)}</a>` : esc(e.name)}</h3>
    <p class="where">${flag(e)}${where(e)}${e.confirmed ? '' : ' · <span class="est">date estimated</span>'}</p>
    <div class="badges">${tags(e)}</div>
    <details class="notes"><summary>Details</summary>${facts(e)}${more}
      <div class="actions">${calLinks(e)}<a class="act" href="${esc(share(e))}" target="_blank" rel="noopener">Share</a><a class="act" href="#${esc(e.id)}">Link</a></div>
    </details>
  </div></article>`;
}

function render() {
  const list = filtered();
  $('count').textContent = `${list.length} CTF${list.length === 1 ? '' : 's'}`;
  let html = '', month = '';
  for (const e of list) {
    const s = parse(e.start), m = `${MONTHS[s.getMonth()]} ${s.getFullYear()}`;
    if (m !== month) { html += `${month ? '</div>' : ''}<h3 class="month">${esc(m)}</h3><div class="grid">`; month = m; }
    html += card(e);
  }
  if (month) html += '</div>';
  $('list').innerHTML = html || ($('f-fav').checked && !favs.size
    ? '<div class="empty card"><p>You aren\'t following any CTF yet. Press “☆ Follow” on a CTF to keep it here.</p></div>'
    : '<div class="empty card"><p>No CTF matches these filters.</p><button type="button" class="btn small" data-reset>Reset filters</button></div>');
  syncControls();
}

function syncControls() {
  const t = $('f-type').value;
  for (const b of $('type-tabs').children) b.setAttribute('aria-pressed', String(b.dataset.type === t));
  const n = activeFilters({where: $('f-where').value, city: $('f-city').value, year: $('f-year').value, level: $('f-level').value,
    novisa: $('f-novisa').checked, travel: $('f-travel').checked, free: $('f-free').checked, top: $('f-top').checked, fav: $('f-fav').checked, past: $('f-past').checked});
  $('active-n').hidden = !n; $('active-n').textContent = n;
}

function renderNext() {
  const e = all.find(e => e.format !== 'online' && !e.final_tbd && e._st.key !== 'done' && vetted(e));
  if (!e) { $('next').innerHTML = '<p class="muted">No on-site CTF announced yet.</p>'; return; }
  const n = Math.max(0, days(today, parse(e.start)));
  const url = /^https:\/\//.test(e.url || '') ? e.url : null;
  $('next').innerHTML = `
    <p class="kicker">Next on-site CTF</p>
    <h2>${e.top ? CROWN : ''}<a href="#${esc(e.id)}">${esc(e.name)}</a></h2>
    <p class="where">${flag(e)}${where(e)}</p>
    <div class="countdown"><div>${n ? `<b>${n}</b><span>day${n === 1 ? '' : 's'} to go</span>` : (parse(e.start) < today ? '<b>Now</b><span>on now</span>' : '<b>Today</b><span>starts today</span>')}</div><div><b>${esc(short(parse(e.start)))}</b><span>${parse(e.start).getFullYear()}${e.confirmed ? '' : ' · estimated'}</span></div></div>
    ${url ? `<a class="btn primary block" href="${esc(url)}" rel="noopener">Official site</a>` : ''}`;
}

function renderStats() {
  const s = stats(all);
  $('stats').innerHTML = [[s.total, 'CTFs ahead'], [s.onsite, 'on-site'], [s.online, 'online'], [s.morocco, 'in Morocco']]
    .map(([n, l]) => `<div><b>${n}</b><span>${l}</span></div>`).join('');
}

// City list of the City filter: on-site cities still to come.
function fillCities() {
  const set = new Set(all.filter(e => e.format !== 'online' && e._st.key !== 'done' && e.city && !tba(e.city)).map(e => e.city));
  $('f-city').insertAdjacentHTML('beforeend', [...set].sort((a, b) => a.localeCompare(b, 'en')).map(c => `<option>${esc(c)}</option>`).join(''));
}

// Absolute link of the .ics feed, to paste in Google Calendar.
(() => {
  const pick = () => document.querySelector('input[name=feed]:checked')?.value || 'calendar.ics';
  const set = () => { $('feed').value = new URL(pick(), location.href).href; $('copy').textContent = 'Copy'; };
  set();
  for (const r of document.querySelectorAll('input[name=feed]')) r.addEventListener('change', set);
  $('copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('feed').value); $('copy').textContent = 'Copied'; }
    catch { $('feed').select(); $('copy').textContent = 'Selected'; }
  });
})();

// Light or dark theme, remembered in this browser.
(() => {
  $('theme').addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('flagmap-mode', document.documentElement.dataset.theme); } catch {}
  });
})();

// Filters live in the address (?type=online&where=ma...), to share a search with your club.
const URL_FILTERS = {q: 'f-q', type: 'f-type', where: 'f-where', city: 'f-city', year: 'f-year', level: 'f-level', novisa: 'f-novisa', travel: 'f-travel', free: 'f-free', top: 'f-top', past: 'f-past'};
const FILTER_DEFAULTS = {};
function readUrlFilters() {
  const p = new URLSearchParams(location.search);
  for (const [k, id] of Object.entries(URL_FILTERS)) {
    const el = $(id);
    FILTER_DEFAULTS[id] = el.type === 'checkbox' ? el.checked : el.value;
    if (!p.has(k)) continue;
    if (el.type === 'checkbox') { el.checked = p.get(k) === '1'; continue; }
    el.value = p.get(k);
    if (el.tagName === 'SELECT' && el.value !== p.get(k)) el.value = FILTER_DEFAULTS[id];
  }
}
function writeUrlFilters() {
  const p = new URLSearchParams();
  for (const [k, id] of Object.entries(URL_FILTERS)) {
    const el = $(id), v = el.type === 'checkbox' ? el.checked : el.value.trim();
    if (v !== FILTER_DEFAULTS[id] && v !== '') p.set(k, v === true ? '1' : v === false ? '0' : v);
  }
  const qs = p.toString();
  try { history.replaceState(null, '', (qs ? '?' + qs : location.pathname) + location.hash); } catch { /* preview without history */ }
}
function resetFilters() {
  for (const id of Object.values(URL_FILTERS)) { const el = $(id); if (id in FILTER_DEFAULTS) el.type === 'checkbox' ? el.checked = FILTER_DEFAULTS[id] : el.value = FILTER_DEFAULTS[id]; }
  $('f-fav').checked = false;
  render(); writeUrlFilters();
}

// schema.org structured data (Event) so search engines show upcoming CTFs.
const MODE = {onsite: 'Offline', hybrid: 'Mixed', online: 'Online'};
function eventsLd(list) {
  const graph = list.filter(e => e._st.key !== 'done' && !(e.format !== 'online' && tba(e.city))).slice(0, 60).map(e => ({
    '@type': 'Event', name: e.name, startDate: e.start, endDate: e.end || e.start, url: e.url || undefined,
    eventStatus: 'https://schema.org/EventScheduled',
    eventAttendanceMode: `https://schema.org/${MODE[e.format] || 'Offline'}EventAttendanceMode`,
    location: e.format === 'online' ? {'@type': 'VirtualLocation', url: e.url || undefined}
      : {'@type': 'Place', name: e.venue || e.city, address: {'@type': 'PostalAddress', addressLocality: e.city, addressCountry: e.country}},
    organizer: e.organizer ? {'@type': 'Organization', name: e.organizer} : undefined,
    description: e.notes ? String(e.notes).slice(0, 300) : undefined,
  }));
  return {'@context': 'https://schema.org', '@graph': graph};
}

fetch('events.json', {cache: 'no-cache'}).then(r => r.json()).then(d => {
  all = (d.events || []).filter(e => e.start).map(e => ({...e, _st: status(e)}));
  if (d.built_at) $('built').textContent = `Data updated ${new Date(d.built_at).toLocaleDateString('en-GB', {day: 'numeric', month: 'long', year: 'numeric'})}.`;
  renderNext(); renderStats(); fillCities();
  try { const ld = document.createElement('script'); ld.type = 'application/ld+json'; ld.textContent = JSON.stringify(eventsLd(all)); document.head.append(ld); } catch { /* no effect on the page */ }
  readUrlFilters();
  // A #id link to a finished or online CTF still shows it.
  const hash = decodeURIComponent(location.hash.slice(1)), target = all.find(e => e.id === hash);
  if (target) { $('f-type').value = 'all'; if (target._st.key === 'done') $('f-past').checked = true; }
  if (activeFilters({where: $('f-where').value, city: $('f-city').value, year: $('f-year').value, level: $('f-level').value, novisa: $('f-novisa').checked, travel: $('f-travel').checked, free: $('f-free').checked, top: $('f-top').checked, past: $('f-past').checked})) { $('filter-more').hidden = false; $('more').setAttribute('aria-expanded', 'true'); }
  render(); renderFavIcs();
  $('fav-ics').addEventListener('click', () => downloadFavIcs().catch(() => {}));
  // Jump again once the cards are in, so #calendar or #subscribe lands in the right place.
  if (hash) document.getElementById(hash)?.scrollIntoView();
  for (const id of ['f-type','f-where','f-city','f-year','f-level','f-novisa','f-travel','f-free','f-top','f-past','f-fav']) $(id).addEventListener('change', () => { render(); writeUrlFilters(); });
  $('f-q').addEventListener('input', () => { render(); writeUrlFilters(); });
  $('type-tabs').addEventListener('click', ev => { const b = ev.target.closest('[data-type]'); if (!b) return; $('f-type').value = b.dataset.type; render(); writeUrlFilters(); });
  $('more').addEventListener('click', () => { const open = $('filter-more').hidden; $('filter-more').hidden = !open; $('more').setAttribute('aria-expanded', String(open)); });
  $('reset').addEventListener('click', resetFilters);
  $('list').addEventListener('click', ev => {
    if (ev.target.closest('[data-reset]')) return resetFilters();
    const b = ev.target.closest('[data-fav]'); if (!b) return;
    toggleFav(b.dataset.fav);
    renderFavIcs();
    if ($('f-fav').checked) return render();
    const on = favs.has(b.dataset.fav);
    b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '★' : '☆';
  });
  // Close an open "Add to calendar" menu when clicking elsewhere.
  document.addEventListener('click', ev => { for (const m of document.querySelectorAll('details.cal[open]')) if (!m.contains(ev.target)) m.open = false; });
}).catch(() => { $('next').innerHTML = '<p class="muted">Couldn\'t load the CTFs. Try reloading the page.</p>'; });

// Offline: keep the last version seen (not inside a preview embedded in another page).
if ('serviceWorker' in navigator && location.protocol === 'https:' && self === top) navigator.serviceWorker.register('sw.js').catch(() => {});
}
