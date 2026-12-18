{
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const MONTHS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'];
const LEVEL = {beginner:'Débutant', intermediate:'Intermédiaire', advanced:'Avancé'};
const ELIG = {open:'Ouvert à tous', students_morocco:'Étudiants au Maroc', academic_email:'Email universitaire', students_any:'Étudiants (toutes nationalités)', uni_registered:'Université inscrite', qualified:'Sur qualification'};
const FORMAT = {onsite:'Sur place', hybrid:'Quals online + finale sur place', online:'Online'};
const DAY = 86400000;

// Aujourd'hui en date locale (pas toISOString).
const now = new Date();
const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
const parse = s => { if (!s) return null; const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const days = (a, b) => Math.round((b - a) / DAY);
const fmt = d => { const x = parse(d); return `${x.getDate()} ${MONTHS[x.getMonth()]} ${x.getFullYear()}`; };
// Minuscules sans accents, pour la recherche.
const norm = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
// Région d'un pays (noms en français, comme dans les données).
const REGION = {
  mena: ['tunisie', 'algérie', 'égypte', 'émirats arabes unis', 'arabie saoudite', 'qatar', 'jordanie', 'sénégal', "côte d'ivoire", 'rwanda', 'kenya', 'nigeria', 'ghana', 'afrique du sud'],
  europe: ['france', 'espagne', 'allemagne', 'italie', 'roumanie', 'pays-bas', 'belgique', 'suisse', 'royaume-uni', 'portugal', 'pologne', 'autriche', 'république tchèque', 'grèce', 'suède', 'norvège', 'danemark', 'finlande', 'hongrie', 'bulgarie', 'croatie', 'luxembourg'],
  americas: ['états-unis', 'canada', 'brésil', 'mexique'],
  asia: ['kazakhstan', 'ouzbékistan', 'corée du sud', 'japon', 'singapour', 'inde', 'indonésie', 'turquie', 'chine', 'taïwan', 'malaisie', 'viêt nam', 'australie'],
};
const region = e => Object.keys(REGION).find(r => REGION[r].includes((e.country || '').toLowerCase())) || '';
const isMa = e => (e.country || '').toLowerCase() === 'maroc';
// Espace Schengen : la demande de visa se dépose au plus tôt 6 mois et au plus tard 15 jours avant le départ.
const SCHENGEN = ['france', 'suisse', 'roumanie', 'allemagne', 'italie', 'espagne', 'pays-bas', 'belgique', 'portugal', 'pologne', 'autriche', 'grèce', 'suède', 'norvège', 'danemark', 'finlande', 'république tchèque', 'hongrie', 'bulgarie', 'croatie', 'luxembourg'];
function schengenWindow(e) {
  if (e.format === 'online' || e.final_tbd || e.visa !== 'required' || !SCHENGEN.includes((e.country || '').toLowerCase())) return null;
  const s = parse(e.start), from = new Date(s.getFullYear(), s.getMonth() - 6, s.getDate()), to = new Date(s.getFullYear(), s.getMonth(), s.getDate() - 15);
  const f = d => `${d.getDate()} ${MONTHS[d.getMonth()]}${d.getFullYear() !== s.getFullYear() ? ' ' + d.getFullYear() : ''}`;
  return {from, to, text: `Visa Schengen : dépose la demande entre le ${f(from)} et le ${f(to)}${e.quals_start || e.eligibility === 'qualified' ? ', si ton équipe se qualifie' : ''}.`};
}

// Date estimée dans la liste mais CTFtime a déjà une annonce qui ressemble (ajoutée par build.py).
function ctftimeHint(e) {
  const h = e.ctftime_hint;
  if (!h || !h.start || e.confirmed) return '';
  const span = h.end && h.end !== h.start ? `${fmt(h.start)} au ${fmt(h.end)}` : fmt(h.start);
  const link = /^https:\/\//.test(h.url || '') ? ` <a href="${esc(h.url)}" rel="noopener">voir sur CTFtime</a>` : '';
  return `<p class="meta hint">Annonce sur CTFtime : « ${esc(h.title)} », ${esc(span)}. Les dates ci-dessus sont estimées, celle-ci est sans doute la bonne.${link}</p>`;
}

// Statut d'un CTF, calculé à l'ouverture de la page :
//  terminé            fin de la finale passée
//  en cours           aujourd'hui pendant la finale (ou pendant les quals online)
//  inscriptions       date limite connue et pas encore passée (urgent si 14 jours ou moins)
//  bientôt            prochaine étape (quals ou finale) dans 30 jours ou moins
//  à venir            le reste
function status(e) {
  const s = parse(e.start), f = parse(e.end) || s, dl = parse(e.reg_deadline);
  const qs = parse(e.quals_start), qe = parse(e.quals_end) || qs;
  if (f < today) return {key:'done', label:'Terminé'};
  if (s <= today) return {key:'live', label: qs ? 'Finale en cours' : 'En cours'};
  if (qs && qs <= today && qe >= today) return {key:'live', label:'Quals en cours'};
  if (dl && dl >= today) {
    const n = days(today, dl);
    return {key: n <= 14 ? 'deadline' : 'reg', label: n === 0 ? "Inscription : dernier jour" : `Inscription : encore ${n} j`};
  }
  const next = qs && qe >= today ? qs : s, what = qs && qe >= today ? 'Quals' : (qs ? 'Finale' : '');
  const n = days(today, next);
  const when = n === 1 ? 'demain' : `dans ${n} j`;
  if (n <= 30) return {key:'soon', label: what ? `${what} ${when}` : when[0].toUpperCase() + when.slice(1)};
  return {key:'later', label:'À venir'};
}

// CTF sur place dans un pays qui demande un visa, dans 15 à 75 jours : le visa prend du temps (Schengen : au plus tard 15 jours avant).
// Les CTF sur place venus seulement de CTFtime (souvent des rencontres locales) restent dans la liste, mais pas dans les rappels.
const vetted = e => e.origin !== 'ctftime' || isMa(e);

function visaSoon(list) {
  return list.filter(e => e.visa === 'required' && e.format !== 'online' && !e.final_tbd && e.start && vetted(e))
    .filter(e => { const n = days(today, parse(e.start)); return n >= 15 && n <= 75; })
    .sort((a, b) => a.start.localeCompare(b.start));
}

// Quals online d'un CTF à finale sur place dans 14 jours ou moins : c'est l'étape à ne pas rater.
function qualsSoon(list) {
  return list.filter(e => e.format === 'hybrid' && e.quals_start && vetted(e))
    .filter(e => { const n = days(today, parse(e.quals_start)); return n >= 0 && n <= 14; })
    .sort((a, b) => a.quals_start.localeCompare(b.quals_start));
}

// « Mes CTF » en un seul fichier .ics : les fiches .ics des CTF suivis, fusionnées (quals, finale et date limite comprises).
function mergeIcs(texts) {
  const ev = texts.flatMap(t => String(t).replace(/\r\n/g, '\n').match(/BEGIN:VEVENT\n[\s\S]*?\nEND:VEVENT/g) || []);
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ctf-calendar-maroc//mes-ctf//FR', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Mes CTF',
    ...ev.map(v => v.replace(/\n/g, '\r\n')), 'END:VCALENDAR', ''].join('\r\n');
}

// Petit résumé chiffré sous le titre : CTF sur place à venir, au Maroc, sans visa.
function summaryLine(list) {
  const up = list.filter(e => e.format !== 'online' && e._st.key !== 'done');
  if (!up.length) return '';
  const ma = up.filter(isMa).length, free = up.filter(e => !isMa(e) && e.visa === 'none').length;
  return `${up.length} CTF sur place à venir : ${ma} au Maroc, ${up.length - ma} à l'étranger${free ? ` (dont ${free} sans visa)` : ''}.`;
}

let all = [], cityPick = '';

// « Mes CTF » : les CTF suivis, gardés dans ce navigateur seulement.
const FAV_KEY = 'ctf-maroc-favoris';
const favs = new Set((() => { try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch { return []; } })());
function toggleFav(id) {
  favs.has(id) ? favs.delete(id) : favs.add(id);
  try { localStorage.setItem(FAV_KEY, JSON.stringify([...favs])); } catch {}
}

function renderFavIcs() {
  const b = $('fav-ics'), n = all.filter(e => favs.has(e.id)).length;
  b.hidden = !n;
  b.textContent = `Mes CTF (${n}) dans mon agenda (.ics)`;
}
async function downloadFavIcs() {
  const ids = all.filter(e => favs.has(e.id)).map(e => e.id);
  const texts = await Promise.all(ids.map(id => fetch(`ics/${encodeURIComponent(id)}.ics`).then(r => r.ok ? r.text() : '').catch(() => '')));
  const ics = mergeIcs(texts);
  if (!ics.includes('BEGIN:VEVENT')) return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([ics], {type: 'text/calendar'}));
  a.download = 'mes-ctf.ics';
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function filtered() {
  const t = $('f-type').value, w = $('f-where').value, c = $('f-city').value || cityPick,
        y = $('f-year').value, l = $('f-level').value, nv = $('f-novisa').checked, tr = $('f-travel').checked, free = $('f-free').checked, past = $('f-past').checked, fav = $('f-fav').checked,
        q = norm($('f-q').value.trim());
  return all.filter(e => {
    if (fav && !favs.has(e.id)) return false;
    if (q && !norm([e.name, e.organizer, e.city, e.country, e.venue, e.notes].join(' ')).includes(q)) return false;
    if (t === 'place' && e.format === 'online') return false;
    if (t === 'online' && e.format !== 'online') return false;
    // « Sans quals » : on vient jouer directement sur place, sans passer par une sélection online.
    if (t === 'direct' && (e.format !== 'onsite' || e.quals_start || e.eligibility === 'qualified')) return false;
    if (w === 'ma' && !isMa(e)) return false;
    if (w === 'abroad' && (isMa(e) || e.format === 'online')) return false;
    if (w in REGION && (e.format === 'online' || region(e) !== w)) return false;
    if (c && e.city !== c) return false;
    if (y && !(e.years || []).includes(Number(y))) return false;
    if (l && e.level && e.level !== l) return false;
    if (nv && e.visa !== 'none') return false;
    if (tr && !['yes', 'partial'].includes(e.travel_covered)) return false;
    if (free && e.fees !== 'gratuit') return false;
    if (!past && e._st.key === 'done') return false;
    return true;
  });
}

// Voyage pour une épreuve à l'étranger (« partial » : logement payé, ou voyage payé pour une partie des équipes).
const TRAVEL = {yes: 'Voyage payé', partial: 'Aide au voyage', no: 'Voyage à ta charge'};

function tags(e) {
  const st = e._st, cls = {live:'on', deadline:'hot', soon:'on', done:'done'}[st.key] || '';
  const t = [`<span class="tag ${cls}">${esc(st.label)}</span>`, `<span class="tag">${esc(FORMAT[e.format] || e.format)}</span>`];
  if (!e.confirmed) t.push('<span class="tag est">Date estimée</span>');
  if (e.level) t.push(`<span class="tag">${esc(LEVEL[e.level] || e.level)}</span>`);
  if (e.eligibility) t.push(`<span class="tag">${esc(ELIG[e.eligibility] || e.eligibility)}</span>`);
  if (e.format !== 'online' && !isMa(e)) t.push(`<span class="tag">${e.visa === 'none' ? 'Sans visa' : e.visa === 'required' ? 'Visa requis' : 'Visa à vérifier'}</span>`);
  if (e.format !== 'online' && !isMa(e) && TRAVEL[e.travel_covered]) t.push(`<span class="tag">${TRAVEL[e.travel_covered]}</span>`);
  if (e.team) t.push(`<span class="tag">Équipe ${esc(e.team)}</span>`);
  return t.join('');
}

// Lien « Ajouter à Google Agenda » pour une période (journées entières, fin exclusive).
function gcal(title, start, end, e) {
  const d = s => s.replace(/-/g, '');
  const f = parse(end || start); f.setDate(f.getDate() + 1);
  const endX = `${f.getFullYear()}${String(f.getMonth() + 1).padStart(2, '0')}${String(f.getDate()).padStart(2, '0')}`;
  const p = new URLSearchParams({action: 'TEMPLATE', text: title, dates: `${d(start)}/${endX}`,
    location: e.format === 'online' ? 'Online' : [e.city, e.country].filter(Boolean).join(', '),
    details: [e.url, e.confirmed ? '' : 'Date estimée, à vérifier.'].filter(Boolean).join('\n')});
  return `https://calendar.google.com/calendar/render?${p}`;
}

function calLinks(e) {
  if (e._st.key === 'done') return '';
  const l = [];
  if (e.quals_start && parse(e.quals_end || e.quals_start) >= today) l.push(['Quals', gcal(`Quals online : ${e.name}`, e.quals_start, e.quals_end, e)]);
  l.push(e.final_tbd ? ['Quals', gcal(`Quals online : ${e.name}`, e.start, e.end, e)]
    : [e.quals_start ? 'Finale' : 'CTF', gcal(e.quals_start ? `Finale : ${e.name}` : e.name, e.start, e.end, e)]);
  if (e.reg_deadline && parse(e.reg_deadline) >= today) l.push(['Date limite', gcal(`Inscription : ${e.name}`, e.reg_deadline, e.reg_deadline, e)]);
  return `<p class="cal">Google Agenda : ${l.map(([t, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">+ ${esc(t)}</a>`).join(' ')} · <a href="ics/${encodeURIComponent(e.id)}.ics" download>Apple ou Outlook (.ics)</a> · <a href="${esc(share(e))}" target="_blank" rel="noopener">Partager sur WhatsApp</a></p>`;
}

// Message prêt à envoyer dans le groupe du club.
function share(e) {
  const page = new URL('#' + e.id, location.href).href;
  const when = e.quals_start && parse(e.quals_end || e.quals_start) >= today
    ? `quals online le ${fmt(e.quals_start)}, finale le ${fmt(e.start)}` : `le ${fmt(e.start)}`;
  const place = e.format === 'online' ? 'online' : `à ${e.city}`;
  return 'https://wa.me/?text=' + encodeURIComponent(`${e.name} : ${when}, ${place}.\n${page}`);
}

function where(e) {
  if (e.format === 'online') return 'Online';
  return [...new Set([e.venue && e.venue !== e.city ? e.venue : '', e.city, e.country].filter(Boolean))].map(esc).join(' · ');
}

function render() {
  const list = filtered();
  $('count').textContent = `${list.length} CTF`;
  let html = '', month = '';
  for (const e of list) {
    const s = parse(e.start), f = parse(e.end) || s;
    const m = `${MONTHS[s.getMonth()]} ${s.getFullYear()}`;
    if (m !== month) { html += `<h2 class="month">${esc(m[0].toUpperCase() + m.slice(1))}</h2>`; month = m; }
    const span = f > s ? `au ${f.getDate()} ${MONTHS[f.getMonth()].slice(0, 4)}.` : '';
    const url = /^https:\/\//.test(e.url || '') ? e.url : null;
    html += `<article class="ev" id="${esc(e.id)}"><div class="day">${s.getDate()}<small>${esc(span)}</small></div><div>
      <h3>${url ? `<a href="${esc(url)}" rel="noopener">${esc(e.name)}</a>` : esc(e.name)} <a class="anchor" href="#${esc(e.id)}" title="Lien vers ce CTF" aria-label="Lien vers ce CTF">#</a>
        <button type="button" class="star" data-fav="${esc(e.id)}" aria-pressed="${favs.has(e.id)}" title="Ajouter à mes CTF">${favs.has(e.id) ? '★ Suivi' : '☆ Suivre'}</button></h3>
      <p class="meta">${where(e)}${e.organizer ? ' · ' + esc(e.organizer) : ''}</p>
      ${e.final_tbd ? `<p class="meta">Date ci-dessus : quals online. Finale sur place à ${esc(e.city)} : date pas encore annoncée.</p>` : ''}
      ${e.quals_start ? `<p class="meta">Quals online : ${esc(fmt(e.quals_start))}${e.quals_end && e.quals_end !== e.quals_start ? ' au ' + esc(fmt(e.quals_end)) : ''}</p>` : ''}
      ${ctftimeHint(e)}
      ${(w => w && w.to >= today ? `<p class="meta">${esc(w.text)}</p>` : '')(schengenWindow(e))}
      <div class="tags">${tags(e)}</div>
      ${e.notes ? `<p class="note">${esc(e.notes)}</p>` : ''}
      ${e.checked ? `<p class="checked">Infos vérifiées le ${esc(fmt(e.checked))}${/^https:\/\//.test(e.source || '') ? ` · <a href="${esc(e.source)}" rel="noopener">source</a>` : ''}</p>` : ''}
      ${calLinks(e)}</div></article>`;
  }
  $('list').innerHTML = html || ($('f-fav').checked && !favs.size
    ? '<p class="muted">Tu ne suis aucun CTF. Clique sur « ☆ Suivre » sur un CTF pour le garder ici.</p>'
    : '<p class="muted">Aucun CTF pour ces filtres.</p>');
}

function renderNext() {
  const up = all.filter(e => e.format !== 'online' && !e.final_tbd && e._st.key !== 'done' && vetted(e));
  const e = up[0];
  if (!e) { $('next').innerHTML = '<p>Aucun CTF sur place annoncé.</p>'; return; }
  const n = Math.max(0, days(today, parse(e.start)));
  const url = /^https:\/\//.test(e.url || '') ? e.url : null;
  const ma = isMa(e) ? null : up.find(isMa);
  const later = up.slice(1, 4).filter(x => x !== ma).map(x => `${esc(x.name)} (${esc(x.city)})`).join(', ');
  $('next').innerHTML = `
    <p class="kicker">Prochain CTF sur place</p>
    <h2>${esc(e.name)}</h2>
    <p class="where">${where(e)}</p>
    <div class="count-big"><div><b>${n}</b><span>jours</span></div><div><b>${parse(e.start).getDate()}</b><span>${esc(MONTHS[parse(e.start).getMonth()])}</span></div></div>
    <dl class="facts">
      <div><dt>Format</dt><dd>${esc(FORMAT[e.format])}</dd></div>
      ${e.quals_start ? `<div><dt>Quals online</dt><dd>${esc(fmt(e.quals_start))}</dd></div>` : ''}
      <div><dt>Qui</dt><dd>${esc(ELIG[e.eligibility] || 'À vérifier')}</dd></div>
      <div><dt>Visa</dt><dd>${isMa(e) || e.visa === 'none' ? 'Pas besoin' : e.visa === 'required' ? 'Requis' : 'À vérifier'}</dd></div>
    </dl>
    ${url ? `<a class="btn" href="${esc(url)}" rel="noopener">Voir le CTF</a>` : ''}
    ${ma ? `<p style="margin:14px 0 0;font-size:15px"><b>Au Maroc :</b> <a href="#${esc(ma.id)}">${esc(ma.name)}</a>, ${esc(ma.city)}, ${esc(fmt(ma.quals_start && parse(ma.quals_start) >= today ? ma.quals_start : ma.start))}${ma.quals_start && parse(ma.quals_start) >= today ? ' (quals online)' : ''}${ma.confirmed ? '' : ' (date estimée)'}</p>` : ''}
    ${later ? `<p class="muted" style="margin:10px 0 0;font-size:14px">Ensuite : ${later}</p>` : ''}`;
}

function renderCities() {
  $('summary').textContent = summaryLine(all);
  const counts = {};
  for (const e of all) if (e.format !== 'online' && e._st.key !== 'done' && e.city && e.city !== 'À confirmer') counts[e.city] = (counts[e.city] || 0) + 1;
  const cities = Object.keys(counts).sort((a, b) => a.localeCompare(b, 'fr'));
  $('cities').innerHTML = cities.map(c => `<button type="button" data-city="${esc(c)}" aria-pressed="false">${esc(c)} · ${counts[c]}</button>`).join('');
  $('f-city').insertAdjacentHTML('beforeend', cities.map(c => `<option>${esc(c)}</option>`).join(''));
  $('cities').addEventListener('click', ev => {
    const b = ev.target.closest('button'); if (!b) return;
    cityPick = cityPick === b.dataset.city ? '' : b.dataset.city;
    $('f-city').value = cityPick;
    for (const x of $('cities').children) x.setAttribute('aria-pressed', String(x.dataset.city === cityPick));
    render(); writeUrlFilters();
    $('liste').scrollIntoView({behavior: 'smooth'});
  });
}

// Les dates limites d'inscription à venir, la plus proche d'abord : pour ne rater aucune inscription.
function deadlines(list) {
  return list.filter(e => e.reg_deadline && parse(e.reg_deadline) >= today)
    .sort((a, b) => parse(a.reg_deadline) - parse(b.reg_deadline));
}

function renderWatch(list) {
  if (!Array.isArray(list) || !list.length) return;
  $('watch-in').innerHTML = list.map(w => `<li><b>${esc(w.name)}</b> : ${esc(w.what)}${w.checked ? ` <span class="muted">(vérifié le ${esc(fmt(w.checked))})</span>` : ''}</li>`).join('');
  $('watch').hidden = false;
}

function renderAlerts() {
  const soon = all.filter(e => e._st.key === 'deadline'), visa = visaSoon(all), quals = qualsSoon(all), regs = deadlines(all);
  if (!soon.length && !visa.length && !quals.length && !regs.length) return;
  $('alerts-in').innerHTML = soon.map(e => `<p><b>${esc(e.name)}</b> : ${esc(e._st.label)}${e.confirmed ? '' : ' (date estimée)'}${/^https:\/\//.test(e.reg_url || '') ? ` · <a href="${esc(e.reg_url)}" rel="noopener">s'inscrire</a>` : ''}</p>`).join('')
    + quals.map(e => { const n = days(today, parse(e.quals_start)); return `<p><b>Quals</b> : ${esc(e.name)} ${n === 0 ? "aujourd'hui" : n === 1 ? 'demain' : `dans ${n} jours`} (${esc(fmt(e.quals_start))}${e.confirmed ? '' : ', date estimée'}), online. Les meilleures équipes vont en finale à ${esc(e.city)}.</p>`; }).join('')
    + visa.map(e => `<p><b>Visa</b> : ${esc(e.name)} à ${esc(e.city)} le ${esc(fmt(e.start))}${e.quals_start || e.eligibility === 'qualified' ? ', si ton équipe se qualifie' : ''}${e.confirmed ? '' : ' (date estimée)'}. Demande le visa maintenant : les rendez-vous peuvent prendre plusieurs semaines.</p>`).join('')
    + (regs.length ? `<details class="regs"><summary>Toutes les dates limites d'inscription (${regs.length})</summary><ul>${regs.map(e => `<li><b>${esc(fmt(e.reg_deadline))}</b> : ${esc(e.name)}${e.format === 'online' ? ' (online)' : ` (${esc(e.city)})`}${e.confirmed ? '' : ', date estimée'}${/^https:\/\//.test(e.reg_url || '') ? ` · <a href="${esc(e.reg_url)}" rel="noopener">s'inscrire</a>` : ''}</li>`).join('')}</ul></details>` : '');
  $('alerts').hidden = false;
}

// Lien absolu du flux .ics, à coller dans Google Agenda.
(() => {
  const pick = () => document.querySelector('input[name=feed]:checked')?.value || 'calendar.ics';
  const set = () => { $('feed').value = new URL(pick(), location.href).href; $('copy').textContent = 'Copier'; };
  set();
  for (const r of document.querySelectorAll('input[name=feed]')) r.addEventListener('change', set);
  $('copy').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('feed').value); $('copy').textContent = 'Copié'; }
    catch { $('feed').select(); $('copy').textContent = 'Sélectionné'; }
  });
})();

// Les filtres sont gardés dans l'adresse (?type=onsite&ou=maroc...), pour partager une recherche avec ton club.
const URL_FILTERS = {q: 'f-q', type: 'f-type', ou: 'f-where', ville: 'f-city', annee: 'f-year', niveau: 'f-level', sansvisa: 'f-novisa', voyage: 'f-travel', gratuit: 'f-free', passes: 'f-past'};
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
  try { history.replaceState(null, '', (qs ? '?' + qs : location.pathname) + location.hash); } catch { /* aperçu sans history */ }
}

// Données structurées schema.org (Event) pour que les moteurs de recherche affichent les CTF à venir.
const MODE = {onsite: 'Offline', hybrid: 'Mixed', online: 'Online'};
function eventsLd(list) {
  const graph = list.filter(e => e._st.key !== 'done' && !(e.format !== 'online' && /confirmer/i.test(e.city || ''))).slice(0, 60).map(e => ({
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

fetch('events.json').then(r => r.json()).then(d => {
  all = (d.events || []).filter(e => e.start).map(e => ({...e, _st: status(e)}));
  if (d.built_at) $('built').textContent = `Données mises à jour le ${new Date(d.built_at).toLocaleDateString('fr-FR')}.`;
  renderNext(); renderCities(); renderAlerts(); renderWatch(d.watch);
  try { const ld = document.createElement('script'); ld.type = 'application/ld+json'; ld.textContent = JSON.stringify(eventsLd(all)); document.head.append(ld); } catch { /* sans effet sur la page */ }
  readUrlFilters();
  for (const x of $('cities').children) x.setAttribute('aria-pressed', String(!!$('f-city').value && x.dataset.city === $('f-city').value));
  // Un lien #id vers un CTF terminé ou en ligne doit quand même l'afficher.
  const hash = decodeURIComponent(location.hash.slice(1)), target = all.find(e => e.id === hash);
  if (target) { $('f-type').value = 'all'; if (target._st.key === 'done') $('f-past').checked = true; }
  render(); renderFavIcs();
  $('fav-ics').addEventListener('click', () => downloadFavIcs().catch(() => {}));
  if (target) document.getElementById(hash)?.scrollIntoView();
  for (const id of ['f-type','f-where','f-city','f-year','f-level','f-novisa','f-travel','f-free','f-past','f-fav']) $(id).addEventListener('change', () => { if (id === 'f-city') { cityPick = ''; for (const x of $('cities').children) x.setAttribute('aria-pressed', 'false'); } render(); writeUrlFilters(); });
  $('f-q').addEventListener('input', () => { render(); writeUrlFilters(); });
  $('list').addEventListener('click', ev => {
    const b = ev.target.closest('[data-fav]'); if (!b) return;
    toggleFav(b.dataset.fav);
    renderFavIcs();
    if ($('f-fav').checked) return render();
    const on = favs.has(b.dataset.fav);
    b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '★ Suivi' : '☆ Suivre';
  });
  addEventListener('claude:export', ev => ev.detail?.setRows?.('#list', filtered().map(e => ({CTF: e.name, Début: e.start, Fin: e.end, Lieu: e.format === 'online' ? 'Online' : `${e.city}, ${e.country}`, Format: FORMAT[e.format], Statut: e._st.label, Lien: e.url || ''}))));
}).catch(() => { $('next').innerHTML = '<p>Impossible de charger les CTF.</p>'; });

// Hors ligne : garde la dernière version vue (pas dans un aperçu intégré dans une autre page).
if ('serviceWorker' in navigator && location.protocol === 'https:' && self === top) navigator.serviceWorker.register('sw.js').catch(() => {});
}
