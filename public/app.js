/* CINE GRATIS · app.js
   Una sola lógica para dos usos:
   - en el navegador, arma la agenda y maneja filtros y formularios;
   - al publicar, scripts/prerender.js la usa para escribir las páginas ya armadas
     (inicio, una por función, una por sede), así Google, WhatsApp y quien no tenga
     JavaScript ven la cartelera de verdad. */
(function (G) {
'use strict';
const SITE = 'https://cinegratis.com.ar';
const CONTACTO = 'hola@cinegratis.com.ar', IG = 'cinegratisok';
const BREVO = 'https://c1a74b14.sibforms.com/serve/MUIFADYSBNu0MZ0tgSG4dI0rDqScPvK3yTKwLsilNwqH2RHDL8lVmjcBFbC04U87Fq1mJae1CaBvXzdgVI0ZyK5svlvJhpURsUAUdk_jSfK824SU0dUnReYuJRpss3pr-lGnsk2mG0RVJo53UZ1WdtPYK62NIgj4itXnNIuUCi9iDC5Qr2I_x7zbPkFVsvcRyx6O3zWysm5o3-mg';
const ENT = {libre: 'Entrada libre', reserva: 'Con reserva', retiro: 'Retirar entrada', gorra: 'A la gorra'};
const DN = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const MN = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const NUM = ['ninguna', 'una', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez', 'once', 'doce', 'trece', 'catorce', 'quince'];

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const okUrl = u => /^https:\/\/[^\s]+$/.test(u || '');
const host = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };
const dt = d => { const [y, m, da] = d.split('-').map(Number); return new Date(y, m - 1, da); };
const iso = x => x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0');
const addDays = (d, n) => { const x = dt(d); x.setDate(x.getDate() + n); return iso(x); };
const cap = s => s.replace(/^./, c => c.toUpperCase());
const dLong = d => { const x = dt(d); return DN[x.getDay()] + ' ' + x.getDate() + ' de ' + MN[x.getMonth()]; };
const dShort = d => DN[dt(d).getDay()].slice(0, 3);
const numero = (n, uno, varios) => n === 1 ? 'una ' + uno : (NUM[n] || n) + ' ' + varios;
const pad = n => String(n).padStart(2, '0');
const hoyBA = () => { try { return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Argentina/Buenos_Aires'}).format(new Date()); } catch (e) { return iso(new Date()); } };
const corto = (s, n) => { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…'; };

let HOY = hoyBA(), DAYS = [], F = [], SEDES = {}, PICK = {};
const st = {view: 'hoy', day: HOY, zona: 'todas', ent: 'todas', sede: 'todas', geo: null};

function setup(d) {
  F = Array.isArray(d.funciones) ? d.funciones : [];
  SEDES = d.sedes && typeof d.sedes === 'object' ? d.sedes : {};
  PICK = d.elegidas && typeof d.elegidas === 'object' ? d.elegidas : {};
  if (d.hoy) HOY = d.hoy;
  st.day = HOY;
  DAYS = [0, 1, 2, 3, 4, 5, 6].map(i => addDays(HOY, i));
  if (st.sede !== 'todas' && !SEDES[st.sede]) st.sede = 'todas';
  if (!['todas', 'libre', 'reserva', 'gorra'].includes(st.ent)) st.ent = 'todas';
  if (!['todas', 'CABA', 'Conurbano'].includes(st.zona)) st.zona = 'todas';
}

/* ---------- datos y filtros ---------- */
const url = {f: id => '/f/' + encodeURIComponent(id) + '/', sede: k => '/sede/' + encodeURIComponent(k) + '/'};
const sedeOf = f => SEDES[f.sede] || {n: f.sede, b: '', z: '', d: '', e: ''};
const dirB = s => (s.d || '') + (s.b && !(s.d || '').includes(s.b) ? ' · ' + s.b : '');
const off = f => f.estado === 'suspendida';
const entOk = f => st.ent === 'todas' || (st.ent === 'reserva' ? (f.entrada === 'reserva' || f.entrada === 'retiro') : f.entrada === st.ent);
const pass = f => (st.zona === 'todas' || sedeOf(f).z === st.zona) && entOk(f) && (st.sede === 'todas' || f.sede === st.sede);
const filtrando = () => st.zona !== 'todas' || st.ent !== 'todas' || st.sede !== 'todas';
const km = f => {
  const s = sedeOf(f);
  if (!st.geo || typeof s.lat !== 'number' || typeof s.lng !== 'number') return null;
  const R = 6371, r = x => x * Math.PI / 180, dLa = r(s.lat - st.geo.lat), dLo = r(s.lng - st.geo.lng);
  const a = Math.sin(dLa / 2) ** 2 + Math.cos(r(st.geo.lat)) * Math.cos(r(s.lat)) * Math.sin(dLo / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
};
const fmtKm = k => k < 1 ? (Math.max(1, Math.round(k * 10)) * 100) + ' m' : (k < 10 ? k.toFixed(1).replace('.', ',') : Math.round(k)) + ' km';
const sortF = (a, b) => {
  if (a.fecha !== b.fecha) return a.fecha < b.fecha ? -1 : 1;
  if (st.geo) {
    const ka = km(a), kb = km(b);
    if (ka !== kb) { if (ka == null) return 1; if (kb == null) return -1; return ka - kb; }
  }
  return (a.hora || '99').localeCompare(b.hora || '99');
};
const byDay = d => F.filter(f => f.fecha === d && pass(f)).sort(sortF);
const vivas = l => l.filter(f => !off(f)).length;

/* ---------- calendario ---------- */
const fin = f => { const [h, m] = f.hora.split(':').map(Number); const eh = h + 2; return eh < 24 ? [f.fecha, pad(eh) + pad(m)] : [addDays(f.fecha, 1), pad(eh - 24) + pad(m)]; };
const gcal = f => {
  const base = f.fecha.replace(/-/g, ''); let dates;
  if (f.hora) { const [h, m] = f.hora.split(':'); const [fd, ft] = fin(f); dates = base + 'T' + pad(h) + pad(m) + '00/' + fd.replace(/-/g, '') + 'T' + ft + '00'; }
  else dates = base + '/' + addDays(f.fecha, 1).replace(/-/g, '');
  const s = sedeOf(f);
  return 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(f.titulo + ' · CINE GRATIS') + '&dates=' + dates + '&ctz=America/Argentina/Buenos_Aires&location=' + encodeURIComponent(s.n + ', ' + s.d) + '&details=' + encodeURIComponent((s.e || '') + ' ' + SITE + url.f(f.id));
};
const maps = s => 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(s.n + ' ' + s.d + ' Buenos Aires');
const ytId = u => { const m = String(u || '').match(/(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([\w-]{11})/); return m ? m[1] : ''; };
const vimeoId = u => { const m = String(u || '').match(/vimeo\.com\/(\d+)/); return m ? m[1] : ''; };

/* ---------- piezas ---------- */
const hr = f => f.hora ? '<div class="hr">' + esc(f.hora.slice(0, 2)) + '<small>:' + esc(f.hora.slice(3)) + '</small></div>' : '<div class="hr na">Varios horarios</div>';
const sub = f => [f.director, f.extra, f.ciclo].filter(Boolean).join(' · ');
const badge = f => '<span class="badge b-' + esc(f.entrada) + '">' + esc(ENT[f.entrada] || f.entrada) + '</span>';
const aviso = f => f.estado === 'suspendida' ? '<p class="aviso">Suspendida' + (f.nota ? ': ' + esc(f.nota) : '') + '</p>' : (f.estado === 'cambio' ? '<p class="aviso">Cambió' + (f.nota ? ': ' + esc(f.nota) : '') + '</p>' : '');
const row = f => {
  const s = sedeOf(f), k = km(f), u = url.f(f.id);
  const th = okUrl(f.foto) ? '<a class="th" href="' + u + '" tabindex="-1" aria-hidden="true"><img src="' + esc(f.foto.replace('/w780/', '/w300/')) + '" alt="" loading="lazy" onerror="this.parentNode.remove()"></a>' : '';
  return '<div class="row' + (th ? ' ph' : '') + (off(f) ? ' off' : '') + '">' + hr(f) + '<div><h3><a href="' + u + '">' + esc(f.titulo) + '</a></h3>' +
    (sub(f) ? '<p>' + esc(sub(f)) + '</p>' : '') +
    '<p class="where"><a href="' + url.sede(f.sede) + '">' + esc(s.n) + '</a>' + (s.b ? ' · ' + esc(s.b) : '') + (k != null ? ' · <span class="dist">a ' + fmtKm(k) + '</span>' : '') + '</p>' + aviso(f) +
    '<div class="meta">' + badge(f) + (off(f) ? '' : '<a class="cal" href="' + esc(gcal(f)) + '" target="_blank" rel="noopener">+ calendario<span class="sr"> para ' + esc(f.titulo) + '</span></a>') + '</div></div>' + th + '</div>';
};
const porDia = list => [...new Set(list.map(f => f.fecha))].map(x => '<h2 class="day-h">' + esc(cap(dLong(x))) + '</h2>' + list.filter(f => f.fecha === x).map(row).join('')).join('');
const beam = '<svg class="beam" viewBox="0 0 400 240" preserveAspectRatio="none" aria-hidden="true"><path class="cone" d="M18 120 L400 0 L400 240 Z" fill="#ffffff" fill-opacity=".07"/><path d="M18 116 L400 -4 M18 124 L400 244" stroke="#f5f1e8" stroke-opacity=".45" stroke-width="1" vector-effect="non-scaling-stroke"/><circle cx="14" cy="120" r="8" fill="#e5573f"/></svg>';
const foto = f => okUrl(f.foto) ? '<img src="' + esc(f.foto) + '" alt="Fotograma de ' + esc(f.titulo) + '" loading="lazy">' : '';
const back = '<a class="back" href="/">← Volver a la agenda</a>';
const hp = '<input class="hp" name="bot-field" tabindex="-1" autocomplete="off" aria-hidden="true">';
const formName = n => '<input type="hidden" name="form-name" value="' + n + '">';
const footer = () => '<footer>cinegratis.com.ar · Todo el cine gratis de Buenos Aires y el conurbano. Antes de ir, confirmá con cada sede: los horarios pueden cambiar.' +
  '<div class="small"><a href="/como-funciona/">Cómo funciona lo gratis</a> · <a href="/sedes/">Sedes</a> · <a href="/calendario/">Calendario</a> · <a href="/sumar/">Sumá tu función</a></div>' +
  '<div class="small">Escribinos a <a href="mailto:' + CONTACTO + '">' + CONTACTO + '</a> · <a href="https://instagram.com/' + IG + '" target="_blank" rel="noopener">@' + IG + '</a> en Instagram</div>' +
  '<div class="small">Afiches y fotogramas: de las sedes, de las distribuidoras y de The Movie Database (TMDB). Este sitio usa la API de TMDB, pero no está avalado ni certificado por TMDB.</div></footer>';
const sedeOpts = () => '<option value="todas">Todas las sedes</option>' + Object.keys(SEDES).sort((a, b) => SEDES[a].n.localeCompare(SEDES[b].n)).map(k => '<option value="' + esc(k) + '"' + (st.sede === k ? ' selected' : '') + '>' + esc(SEDES[k].n) + '</option>').join('');
const opt = (v, l, cur) => '<option value="' + v + '"' + (cur === v ? ' selected' : '') + '>' + l + '</option>';

const newsletter = () => '<section class="box"><h2>Lo gratis de la semana, en tu correo</h2><p>Una carta corta con las funciones que vienen y la elegida de cada día.</p>' +
  '<form id="nl" name="newsletter" method="POST" action="/" novalidate>' + formName('newsletter') + hp +
  '<label for="mail">Tu correo</label><input id="mail" name="email" type="email" autocomplete="email" placeholder="nombre@correo.com" required>' +
  '<p class="err" id="nl-err" role="alert" style="color:inherit"></p><button>Suscribirme</button></form><p id="nl-ok" role="status" hidden></p></section>';

/* ---------- páginas ---------- */
function agenda(o) {
  o = o || {};
  const est = !!o.estatico, view = est ? 'todo' : st.view;
  const d = view === 'manana' ? addDays(HOY, 1) : (view === 'dia' ? st.day : HOY);
  let list, title, kicker;
  if (est) {
    list = F.filter(f => f.fecha >= HOY && f.fecha <= addDays(HOY, 20)).sort(sortF);
    kicker = 'Cartelera al ' + dLong(HOY);
    title = vivas(list) ? 'Hay ' + numero(vivas(list), 'función gratis', 'funciones gratis') + ' por delante' : 'Todavía no hay funciones anunciadas';
  } else if (view === 'semana') {
    list = DAYS.flatMap(byDay); kicker = 'Del ' + dLong(DAYS[0]) + ' al ' + dLong(DAYS[6]);
    title = vivas(list) ? 'Esta semana hay ' + numero(vivas(list), 'función gratis', 'funciones gratis') : 'No hay funciones con esos filtros esta semana';
  } else if (view === 'todo') {
    list = F.filter(f => f.fecha >= HOY && pass(f)).sort(sortF); kicker = 'Todo lo que ya está anunciado';
    title = vivas(list) ? 'Hay ' + numero(vivas(list), 'función gratis', 'funciones gratis') + ' por delante' : 'No hay funciones con esos filtros';
  } else {
    list = byDay(d); kicker = cap(dLong(d));
    const q = d === HOY ? 'Hoy' : (d === addDays(HOY, 1) ? 'Mañana' : cap(dLong(d)));
    title = vivas(list) ? q + ' hay ' + numero(vivas(list), 'función gratis', 'funciones gratis') : q + ' no hay funciones con esos filtros';
  }
  const multi = view === 'semana' || view === 'todo';
  let h = '<div style="padding-top:24px"><p class="kicker">' + esc(kicker) + '</p><h1>' + esc(title) + '</h1><p class="lede">En la ciudad y el conurbano, de la siesta a la noche.</p>';
  if (!est) {
    h += '<div class="tabs" role="group" aria-label="Período">' + [['hoy', 'Hoy'], ['manana', 'Mañana'], ['semana', 'Semana'], ['todo', 'Todo']].map(([k, l]) => '<button data-v="' + k + '" aria-pressed="' + (view === k) + '">' + l + '</button>').join('') + '</div>';
    h += '<div class="filters"><span role="group" aria-label="Zona" class="chips">' + [['todas', 'CABA y conurbano'], ['CABA', 'CABA'], ['Conurbano', 'Conurbano']].map(([k, l]) => '<button class="chip" data-z="' + k + '" aria-pressed="' + (st.zona === k) + '">' + l + '</button>').join('') +
      '<button class="chip" data-geo aria-pressed="' + !!st.geo + '">' + (st.geo ? 'Cerca mío ✓' : 'Cerca mío') + '</button></span>' +
      '<label class="sr" for="fe">Entrada</label><select id="fe">' + opt('todas', 'Cualquier entrada', st.ent) + opt('libre', 'Solo entrada libre', st.ent) + opt('reserva', 'Con reserva o retiro', st.ent) + opt('gorra', 'A la gorra', st.ent) + '</select>' +
      '<label class="sr" for="fs">Sede</label><select id="fs">' + sedeOpts() + '</select></div><p class="note" id="geo-msg" role="status">' + (st.geo ? 'Ordenadas por cercanía dentro de cada día.' : '') + '</p>';
    h += '<div class="days" role="group" aria-label="Próximos siete días">' + DAYS.map(x => { const n = vivas(byDay(x)); return '<button data-d="' + x + '" aria-current="' + (!multi && x === d) + '" aria-label="' + esc(cap(dLong(x))) + ': ' + numero(n, 'función', 'funciones') + '">' + dShort(x) + '<b>' + dt(x).getDate() + '</b><span aria-hidden="true">' + n + '</span></button>'; }).join('') + '</div><p class="note">El número es la cantidad de funciones de cada día, con tus filtros.</p>';
  }
  h += '</div>';
  const p = PICK[d], pf = !multi && p && F.find(f => f.id === p[0]);
  if (pf && pass(pf) && !off(pf)) { const s = sedeOf(pf); h += '<section class="pick"><p class="kicker">LA ELEGIDA</p><a class="poster" href="' + url.f(pf.id) + '">' + foto(pf) + beam + '<p class="pt">' + esc(pf.titulo) + '</p><p class="pm">' + esc([pf.hora, s.n].filter(Boolean).join(' · ')) + '</p></a><p class="why">' + esc(p[1]) + '</p></section>'; }
  h += '<section class="list">';
  if (!list.length) h += '<div class="empty">' + (est ? 'Volvé el jueves: es el día en que cargamos las novedades.' : 'Nada con esos filtros. ' + (filtrando() ? '<button class="lnk" data-reset>Borrar los filtros</button> o mirá la semana.' : 'Probá con la semana o con «Todo».')) + '</div>';
  else if (multi) h += porDia(list);
  else h += list.map(row).join('');
  h += '</section>' + newsletter();
  h += '<section class="links" style="margin-top:20px"><a href="/calendario/"><span>Todo esto en tu calendario</span><span aria-hidden="true">→</span></a><a href="/sumar/"><span>¿Tenés un cineclub? Sumá tu función</span><span aria-hidden="true">→</span></a><a href="/sedes/"><span>Las sedes, en el mapa</span><span aria-hidden="true">→</span></a><a href="/como-funciona/"><span>Libre, reserva, retiro, a la gorra: cómo funciona</span><span aria-hidden="true">→</span></a></section>' + footer();
  return h;
}

function detalle(f) {
  const s = sedeOf(f), p = PICK[f.fecha] && PICK[f.fecha][0] === f.id ? PICK[f.fecha][1] : '';
  const otras = F.filter(x => x.fecha === f.fecha && x.id !== f.id && x.titulo !== f.titulo && !off(x)).sort(sortF).slice(0, 4);
  const yt = ytId(f.trailer), vm = vimeoId(f.trailer), tr = yt || vm || okUrl(f.trailer);
  let h = back + '<div class="poster" style="min-height:250px;margin-top:4px">' + foto(f) + beam + '<p class="pt">' + esc(f.titulo) + '</p>' + (f.ciclo ? '<p class="pm">' + esc(f.ciclo) + '</p>' : '') + '</div>';
  if (f.credito_foto) h += '<p class="note">Imagen: ' + esc(f.credito_foto) + '</p>';
  h += '<h1 style="font-size:clamp(30px,7vw,42px);margin-top:20px">' + esc(f.titulo) + '</h1>' + ([f.director, f.extra].filter(Boolean).length ? '<p class="note" style="font-size:14px;color:var(--ink)">' + esc([f.director, f.extra].filter(Boolean).join(' · ')) + '</p>' : '') + aviso(f);
  h += '<div class="facts"><div><p class="kicker">CUÁNDO</p><p class="big">' + esc(cap(dLong(f.fecha))) + '<br>' + esc(f.hora || 'Varios horarios') + '</p></div><div><p class="kicker">ENTRADA</p><p style="margin:8px 0 0">' + badge(f) + '</p><p class="note">' + esc(s.e) + '</p></div></div>';
  h += '<div class="btns">' + (tr ? '<a class="btn solid" href="#trailer" id="go-tr">▶ Ver tráiler</a>' : '') +
    (off(f) ? '' : '<a class="btn' + (tr ? '' : ' solid') + '" href="' + esc(gcal(f)) + '" target="_blank" rel="noopener">Agregar a Google Calendar</a><a class="btn" href="' + url.f(f.id) + 'funcion.ics" download="cinegratis-' + esc(f.id) + '.ics">Descargar para otro calendario (.ics)</a>') +
    (typeof s.lat === 'number' ? '<a class="btn" href="' + esc(maps(s)) + '" target="_blank" rel="noopener">Cómo llegar</a>' : '') + '</div>';
  h += '<section class="sec"><p class="kicker">DE QUÉ VA</p><p class="txt">' + esc(f.sinopsis) + '</p>' + (p ? '<p class="txt" style="font-style:italic;color:var(--mute)">' + esc(p) + '</p>' : '') + '</section>';
  if (yt || vm) h += '<section class="sec" id="trailer"><p class="kicker">TRÁILER</p><div class="video"><iframe src="' + (yt ? 'https://www.youtube-nocookie.com/embed/' + yt : 'https://player.vimeo.com/video/' + vm) + '" title="Tráiler de ' + esc(f.titulo) + '" loading="lazy" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe></div></section>';
  else if (okUrl(f.trailer)) h += '<section class="sec" id="trailer"><p class="kicker">TRÁILER</p><p class="txt"><a href="' + esc(f.trailer) + '" target="_blank" rel="noopener">Ver el tráiler oficial</a></p></section>';
  h += '<section class="sec"><p class="kicker">DÓNDE</p><p class="txt" style="font-size:20px"><a href="' + url.sede(f.sede) + '">' + esc(s.n) + '</a></p><p class="note">' + esc(dirB(s)) + (s.z === 'Conurbano' ? ' · Conurbano' : '') + '</p></section>';
  if (otras.length) h += '<section class="sec"><p class="kicker">TAMBIÉN GRATIS ESE DÍA</p>' + otras.map(row).join('') + '</section>';
  h += '<section class="sec"><p class="kicker">¿ALGO CAMBIÓ?</p><form class="f" id="av" name="aviso-cambio" method="POST" action="/" novalidate style="margin-top:10px">' + formName('aviso-cambio') + hp +
    '<input type="hidden" name="funcion" value="' + esc(f.id + ' · ' + f.titulo + ' · ' + f.fecha) + '">' +
    '<label>Contanos qué cambió (horario, sala, cancelación)<textarea id="av-m" name="mensaje" required></textarea></label><label>Tu contacto, si querés que te respondamos<input id="av-c" name="contacto"></label><p class="err" id="av-e" role="alert"></p><button class="btn">Avisar</button></form><div id="av-ok" role="status"></div></section>';
  const hn = okUrl(f.fuente) ? host(f.fuente) : '';
  h += '<p class="note" style="margin-top:24px">' + (hn ? 'Fuente: <a href="' + esc(f.fuente) + '" target="_blank" rel="noopener">' + esc(hn) + '</a>' : '') + '</p>' + footer();
  return h;
}

function sedes() {
  const keys = Object.keys(SEDES).sort((a, b) => SEDES[a].n.localeCompare(SEDES[b].n));
  return back + '<h1>Las sedes</h1><p class="lede">Los lugares con funciones anunciadas.</p><div id="mapa" class="mapa" role="region" aria-label="Mapa de las sedes" hidden></div><div style="margin-top:20px">' + keys.map(k => {
    const s = SEDES[k], c = F.filter(f => f.sede === k && f.fecha >= HOY && !off(f)).length;
    return '<div class="sede"><h3><a href="' + url.sede(k) + '">' + esc(s.n) + '</a></h3><p>' + esc(dirB(s)) + (s.z === 'Conurbano' ? ' · Conurbano' : '') + '</p><p>' + esc(s.e) + '</p><p>' + c + ' ' + (c === 1 ? 'función anunciada' : 'funciones anunciadas') + (c ? ' · <a href="' + url.sede(k) + '">ver</a>' : '') + '</p></div>';
  }).join('') + '</div>' + footer();
}

function sede(k) {
  const s = SEDES[k], list = F.filter(f => f.sede === k && f.fecha >= HOY).sort(sortF);
  let h = '<a class="back" href="/sedes/">← Todas las sedes</a><p class="kicker" style="margin-top:12px">' + esc([s.b, s.z === 'Conurbano' ? 'Conurbano' : 'CABA'].filter(Boolean).join(' · ')) + '</p><h1>' + esc(s.n) + '</h1><p class="lede">Cine gratis en ' + esc(s.n) + '.</p>';
  h += '<div class="facts"><div><p class="kicker">DÓNDE</p><p class="big" style="font-size:19px">' + esc(s.d) + '</p></div><div><p class="kicker">CÓMO SE ENTRA</p><p class="note" style="color:var(--ink);font-size:14px">' + esc(s.e) + '</p></div></div>';
  h += '<div class="btns">' + (typeof s.lat === 'number' ? '<a class="btn solid" href="' + esc(maps(s)) + '" target="_blank" rel="noopener">Cómo llegar</a>' : '') + (okUrl(s.u) ? '<a class="btn" href="' + esc(s.u) + '" target="_blank" rel="noopener">' + esc(s.ul || 'Web de la sede') + '</a>' : '') + '</div>';
  h += '<section class="list"><h2 class="day-h" style="margin-top:30px">' + (vivas(list) ? 'Próximas funciones: ' + vivas(list) : 'Por ahora no hay funciones anunciadas') + '</h2>' + porDia(list) + '</section>' + footer();
  return h;
}

function calendario() {
  const base = 'cinegratis.com.ar';
  return back + '<h1>Todo esto en tu calendario</h1><p class="lede">Suscribite una vez y las funciones aparecen solas en tu calendario, y se actualizan cada semana.</p>' +
    '<section class="sec"><p class="kicker">ELEGÍ UN CALENDARIO</p><div class="feeds" style="margin-top:8px">' + [['calendario.ics', 'Todo'], ['calendario-caba.ics', 'Solo CABA'], ['calendario-conurbano.ics', 'Solo conurbano']].map(([f, l]) => '<a href="webcal://' + base + '/' + f + '"><span>' + l + '</span><span aria-hidden="true">Suscribirme →</span></a>').join('') + '</div></section>' +
    '<section class="sec"><p class="kicker">EN GOOGLE CALENDAR</p><p class="txt">En la compu: Google Calendar → "Otros calendarios" → "+" → "Desde URL", y pegá esta dirección:</p><p class="note" style="font-size:15px;color:var(--ink);overflow-wrap:anywhere">https://' + base + '/calendario.ics</p><button class="btn" id="cp" style="margin-top:10px">Copiar dirección</button><p class="note" id="cp-ok" role="status"></p></section>' +
    '<section class="sec"><p class="kicker">DE A UNA</p><p class="txt">Cada función tiene su botón "+ calendario" para agregarla sola.</p></section>' + footer();
}

function sumar() {
  const sel = '<option value="">Elegí una</option>' + Object.keys(ENT).map(k => '<option value="' + k + '">' + ENT[k] + '</option>').join('');
  return back + '<h1>Sumá tu función</h1><p class="lede">Para cineclubes, centros culturales y quien proyecte gratis o a la gorra.</p><form class="f" id="sf" name="sumar-funcion" method="POST" action="/" novalidate>' + formName('sumar-funcion') + hp +
    '<label>Nombre del espacio *<input id="s-espacio" name="espacio" autocomplete="organization" required></label>' +
    '<label>Contacto (correo o Instagram) *<input id="s-contacto" name="contacto" required></label>' +
    '<label>Película *<input id="s-pelicula" name="pelicula" required></label>' +
    '<label>Dirección de la película<input id="s-direccion_pelicula" name="direccion_pelicula"></label>' +
    '<div class="two"><label>Fecha *<input id="s-fecha" name="fecha" type="date" min="' + HOY + '" required></label><label>Hora *<input id="s-hora" name="hora" type="time" required></label></div>' +
    '<label>Dónde se proyecta *<input id="s-lugar" name="lugar" autocomplete="street-address" placeholder="Calle, número y barrio" required></label>' +
    '<label>Entrada *<select id="s-entrada" name="entrada" required>' + sel + '</select></label>' +
    '<label>Link para más info<input id="s-link" name="link" type="url" placeholder="https://"></label>' +
    '<label>Algo más<textarea id="s-notas" name="notas" placeholder="Si hay charla, invitados o algo que conviene saber"></textarea></label>' +
    '<p class="err" id="s-err" role="alert"></p><button class="btn solid">Enviar función</button></form><div id="s-ok" role="status"></div>' + footer();
}

function como() {
  const t = (k, titulo, txt) => '<section class="sec"><p class="kicker">' + k + '</p><h2 class="day-h" style="margin-top:6px">' + titulo + '</h2><p class="txt">' + txt + '</p></section>';
  return back + '<h1>Cómo funciona lo gratis</h1><p class="lede">Cuatro maneras de entrar al cine sin pagar, y qué hacer en cada una.</p>' +
    t('<span class="badge b-libre">Entrada libre</span>', 'Llegás y entrás', 'No hay que sacar nada antes: se entra por orden de llegada hasta que se llena la sala. Para clásicos muy pedidos, estrenos o funciones con invitados, conviene llegar un rato antes.') +
    t('<span class="badge b-reserva">Con reserva</span>', 'Gratis, pero reservado', 'La entrada no cuesta nada, pero hay que reservarla antes, casi siempre en la web de la sede o en su sistema de entradas. Los lugares suelen volar: reservá apenas sepas que vas.') +
    t('<span class="badge b-retiro">Retirar entrada</span>', 'Pasás por la boletería', 'La entrada se retira en persona, en general el mismo día o un rato antes de la función, hasta agotar. Cada sede tiene su regla; en la ficha de cada función está la de ese lugar.') +
    t('<span class="badge b-gorra">A la gorra</span>', 'Entrás y, al final, dejás lo que puedas', 'No se paga para entrar. Al terminar pasa la gorra (a veces literal) y cada quien deja lo que quiere o puede. Es la manera en que muchos cineclubes siguen existiendo.') +
    t('DE DÓNDE SALE LA AGENDA', 'Una revisión cada jueves', 'Leemos las programaciones de las sedes, de los organismos culturales y de las agendas de cine. El primer jueves de cada mes repasamos el mes entero; los demás jueves sumamos novedades y cambios. Igual, antes de ir, confirmá con la sede: las salas cambian horarios.') +
    t('¿PROYECTÁS GRATIS?', 'Sumá tu función', 'Si tenés un cineclub, un centro cultural o una sala que proyecta gratis o a la gorra, <a href="/sumar/">mandanos la función</a> y la revisamos para la agenda.') + footer();
}

function noEncontrada() {
  return '<div style="padding:40px 0"><p class="kicker">ERROR 404</p><h1>Esta función ya no está en cartel</h1><p class="lede">O la dirección cambió. La agenda sigue en pie.</p><div class="btns"><a class="btn solid" href="/">Ver la agenda de hoy</a></div></div>' + footer();
}

/* ---------- metadatos (para el navegador y para el armado previo) ---------- */
const lugar = s => ({'@type': 'Place', name: s.n, address: {'@type': 'PostalAddress', streetAddress: s.d, addressLocality: s.z === 'Conurbano' ? s.b : 'Ciudad Autónoma de Buenos Aires', addressRegion: s.z === 'Conurbano' ? 'Buenos Aires' : 'CABA', addressCountry: 'AR'}, ...(typeof s.lat === 'number' ? {geo: {'@type': 'GeoCoordinates', latitude: s.lat, longitude: s.lng}} : {})});
function evento(f, img) {
  if (f.sorpresa) return null;
  const s = sedeOf(f), u = SITE + url.f(f.id);
  const e = {'@context': 'https://schema.org', '@type': 'ScreeningEvent', name: f.titulo, url: u,
    startDate: f.hora ? f.fecha + 'T' + f.hora + ':00-03:00' : f.fecha,
    eventStatus: off(f) ? 'https://schema.org/EventCancelled' : 'https://schema.org/EventScheduled',
    eventAttendanceMode: 'https://schema.org/OfflineEventAttendanceMode',
    location: lugar(s), isAccessibleForFree: true, description: f.sinopsis,
    offers: {'@type': 'Offer', price: '0', priceCurrency: 'ARS', availability: 'https://schema.org/InStock', url: u},
    organizer: {'@type': 'Organization', name: s.n, ...(okUrl(s.u) ? {url: s.u} : {})},
    workPresented: {'@type': 'Movie', name: f.titulo, ...(f.director && f.director !== 'Varios' ? {director: {'@type': 'Person', name: f.director}} : {})}};
  if (f.hora) { const [fd, ft] = fin(f); e.endDate = fd + 'T' + ft.slice(0, 2) + ':' + ft.slice(2) + ':00-03:00'; }
  if (img || okUrl(f.foto)) e.image = [img || f.foto];
  return e;
}
function meta(r) {
  const base = {title: 'CINE GRATIS · Cine gratis en Buenos Aires', desc: 'Todas las funciones de cine gratis de Buenos Aires y el conurbano, día por día: entrada libre, con reserva o a la gorra.', path: '/', ld: [{'@context': 'https://schema.org', '@type': 'WebSite', name: 'CINE GRATIS', url: SITE + '/', inLanguage: 'es-AR'}]};
  if (r.r === 'f') {
    const f = F.find(x => x.id === r.id); if (!f) return base;
    const s = sedeOf(f);
    return {title: f.titulo + ' · ' + cap(dLong(f.fecha)) + (f.hora ? ', ' + f.hora : '') + ' · ' + s.n + ' | CINE GRATIS',
      desc: corto('Gratis: ' + dLong(f.fecha) + (f.hora ? ' a las ' + f.hora : '') + ' en ' + s.n + (s.b ? ' (' + s.b + ')' : '') + '. ' + (ENT[f.entrada] || '') + '. ' + (f.sorpresa ? '' : f.sinopsis), 158),
      path: url.f(f.id), f, ld: [evento(f)].filter(Boolean)};
  }
  if (r.r === 'sede' && SEDES[r.k]) {
    const s = SEDES[r.k], n = F.filter(f => f.sede === r.k && f.fecha >= HOY && !off(f)).length;
    return {title: 'Cine gratis en ' + s.n + ' | CINE GRATIS', desc: corto(s.n + (s.b ? ', ' + s.b : '') + ': ' + (n ? n + ' funciones gratis anunciadas. ' : '') + s.e, 158), path: url.sede(r.k),
      ld: F.filter(f => f.sede === r.k && f.fecha >= HOY).map(f => evento(f)).filter(Boolean)};
  }
  const fijas = {sedes: ['Las sedes | CINE GRATIS', 'Los lugares de Buenos Aires y el conurbano con funciones de cine gratis, en el mapa.'],
    calendario: ['Todo el cine gratis en tu calendario | CINE GRATIS', 'Suscribite al calendario de CINE GRATIS y las funciones aparecen solas en tu Google Calendar o tu celular.'],
    sumar: ['Sumá tu función | CINE GRATIS', 'Para cineclubes, centros culturales y quien proyecte gratis o a la gorra en Buenos Aires y el conurbano.'],
    'como-funciona': ['Cómo funciona lo gratis | CINE GRATIS', 'Entrada libre, con reserva, retiro de entrada y a la gorra: qué significa cada una y qué hacer para no quedarte afuera.']};
  if (fijas[r.r]) return {title: fijas[r.r][0], desc: fijas[r.r][1], path: '/' + r.r + '/', ld: []};
  return base;
}

/* ---------- navegador ---------- */
function boot() {
  const app = document.getElementById('app');
  const pre = app.hasAttribute('data-pre');
  // Direcciones viejas con # (links compartidos y calendarios anteriores)
  const h = location.hash;
  if (/^#f-/.test(h)) { location.replace(url.f(decodeURIComponent(h.slice(3)))); return; }
  if (['#sedes', '#calendario', '#sumar'].includes(h) && location.pathname === '/') { location.replace('/' + h.slice(1) + '/'); return; }

  addEventListener('hashchange', () => { if (/^#f-/.test(location.hash)) location.replace(url.f(decodeURIComponent(location.hash.slice(3)))); });
  const p = location.pathname; let m, R = {r: 'agenda'};
  if ((m = p.match(/^\/f\/([^/]+)\/?$/))) R = {r: 'f', id: decodeURIComponent(m[1])};
  else if ((m = p.match(/^\/sede\/([^/]+)\/?$/))) R = {r: 'sede', k: decodeURIComponent(m[1])};
  else { const s = p.replace(/^\/|\/$/g, ''); if (['sedes', 'calendario', 'sumar', 'como-funciona'].includes(s)) R = {r: s}; else if (s && s !== 'index.html') R = {r: '404'}; }
  if (R.r === '404') return;

  try { const s = JSON.parse(localStorage.getItem('cg-f') || '{}'); ['zona', 'ent', 'sede'].forEach(k => { if (s[k]) st[k] = s[k]; }); } catch (e) {}
  const save = () => { try { localStorage.setItem('cg-f', JSON.stringify({zona: st.zona, ent: st.ent, sede: st.sede})); } catch (e) {} };

  const get = n => fetch('/data/' + n + '.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(n); return r.json(); });
  Promise.allSettled(['funciones', 'sedes', 'elegidas'].map(get)).then(([f, s, e]) => {
    const ok = f.status === 'fulfilled';
    setup({funciones: ok ? f.value : [], sedes: s.status === 'fulfilled' ? s.value : {}, elegidas: e.status === 'fulfilled' ? e.value : {}});
    if (!ok) {
      if (!pre) app.innerHTML = '<p class="lede" style="padding:40px 0">No se pudo cargar la cartelera. <a href="">Recargá la página</a> en un rato.</p>';
      else app.insertAdjacentHTML('afterbegin', '<p class="note" role="status" style="margin-top:12px">No pudimos traer la cartelera al día: estás viendo la última versión publicada.</p>');
      bindTodo(); return;
    }
    if (R.r === 'agenda') { pintarAgenda(); return; }
    if (R.r === 'f') { const fx = F.find(x => x.id === R.id); if (!fx) { if (!pre) location.replace('/'); return; } if (!pre) app.innerHTML = detalle(fx); }
    else if (R.r === 'sede') { if (!SEDES[R.k]) { if (!pre) location.replace('/sedes/'); return; } if (!pre) app.innerHTML = sede(R.k); }
    else if (!pre) app.innerHTML = {sedes, calendario, sumar, 'como-funciona': como}[R.r]();
    if (!pre) { document.title = meta(R).title; window.scrollTo(0, 0); }
    bindTodo();
  });

  function focusKey(el) {
    if (!el || !app.contains(el)) return null;
    if (el.id) return '#' + el.id;
    for (const a of ['data-v', 'data-z', 'data-d', 'data-geo', 'data-reset']) if (el.hasAttribute(a)) return '[' + a + (el.getAttribute(a) ? '="' + el.getAttribute(a) + '"' : '') + ']';
    return null;
  }
  function pintarAgenda() {
    const k = focusKey(document.activeElement);
    app.innerHTML = agenda();
    const titulos = {hoy: 'Hoy', manana: 'Mañana', semana: 'Esta semana', todo: 'Todo lo que viene', dia: cap(dLong(st.day))};
    document.title = (titulos[st.view] || 'Hoy') + ' · CINE GRATIS · Cine gratis en Buenos Aires';
    if (k) { const el = app.querySelector(k) || (k.startsWith('[data-reset') ? app.querySelector('h1') : null); if (el) { if (el.tagName === 'H1') el.tabIndex = -1; el.focus({preventScroll: true}); } }
    app.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { st.view = b.dataset.v; pintarAgenda(); });
    app.querySelectorAll('[data-d]').forEach(b => b.onclick = () => { st.day = b.dataset.d; st.view = b.dataset.d === HOY ? 'hoy' : 'dia'; pintarAgenda(); });
    app.querySelectorAll('[data-z]').forEach(b => b.onclick = () => { st.zona = b.dataset.z; save(); pintarAgenda(); });
    app.querySelector('#fe').onchange = e => { st.ent = e.target.value; save(); pintarAgenda(); };
    app.querySelector('#fs').onchange = e => { st.sede = e.target.value; save(); pintarAgenda(); };
    const rs = app.querySelector('[data-reset]'); if (rs) rs.onclick = () => { st.zona = st.ent = st.sede = 'todas'; save(); pintarAgenda(); };
    const gb = app.querySelector('[data-geo]'), gm = app.querySelector('#geo-msg');
    gb.onclick = () => {
      if (st.geo) { st.geo = null; pintarAgenda(); return; }
      if (!navigator.geolocation) { gm.textContent = 'Tu navegador no comparte la ubicación.'; return; }
      gm.textContent = 'Buscando dónde estás…';
      navigator.geolocation.getCurrentPosition(pos => { st.geo = {lat: pos.coords.latitude, lng: pos.coords.longitude}; pintarAgenda(); },
        () => { gm.textContent = 'No pudimos saber dónde estás. Revisá el permiso de ubicación del navegador.'; }, {maximumAge: 600000, timeout: 10000});
    };
    bindTodo();
  }
  function bindTodo() {
    bindNewsletter(); bindAviso(); bindSumar();
    const tr = app.querySelector('#go-tr'); if (tr) tr.onclick = e => { e.preventDefault(); const t = document.getElementById('trailer'); if (t) t.scrollIntoView({behavior: 'smooth'}); };
    const cp = app.querySelector('#cp'); if (cp) cp.onclick = async () => { const o = app.querySelector('#cp-ok'); try { await navigator.clipboard.writeText('https://cinegratis.com.ar/calendario.ics'); o.textContent = 'Dirección copiada.'; } catch (e) { o.textContent = 'No se pudo copiar: seleccioná la dirección y copiala a mano.'; } };
    if (app.querySelector('#mapa')) mapa();
  }
  async function enviarForm(name, form) {
    const body = new URLSearchParams(new FormData(form)); body.set('form-name', name);
    const r = await fetch('/', {method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: body.toString()});
    if (!r.ok) throw new Error(r.status);
  }
  const bot = form => { const b = form.querySelector('[name=bot-field]'); return b && b.value; };
  function bindNewsletter() {
    const nl = app.querySelector('#nl'); if (!nl) return;
    const er = app.querySelector('#nl-err'), mail = nl.querySelector('#mail');
    mail.oninput = () => { er.textContent = ''; };
    nl.onsubmit = async e => {
      e.preventDefault();
      const v = mail.value.trim(), ok = app.querySelector('#nl-ok');
      const listo = t => { nl.hidden = true; ok.hidden = false; ok.textContent = t || 'Listo. Cada jueves te llega lo gratis de la semana.'; };
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) { er.textContent = 'Escribí un correo válido.'; mail.focus(); return; }
      if (bot(nl)) { listo(); return; } // un robot llenó el campo trampa: no se manda nada
      const btn = nl.querySelector('button'); btn.disabled = true; btn.textContent = 'Enviando…';
      let res;
      try {
        const r = await fetch('/.netlify/functions/suscribir', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({email: v})});
        const j = await r.json().catch(() => null);
        if (!j) throw new Error('sin función');
        res = j;
      } catch (x) {
        // Sin la función de Netlify (por ejemplo, en una copia local): camino directo a Brevo.
        try { await fetch(BREVO, {method: 'POST', mode: 'no-cors', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: new URLSearchParams({EMAIL: v, email_address_check: '', locale: 'es'}).toString()}); res = {ok: true}; }
        catch (y) { res = {ok: false, msg: 'No se pudo enviar. Probá de nuevo en un rato.'}; }
      }
      enviarForm('newsletter', nl).catch(() => {});
      if (res.ok) listo(res.msg);
      else { btn.disabled = false; btn.textContent = 'Suscribirme'; er.textContent = res.msg || 'No se pudo enviar. Probá de nuevo en un rato.'; }
    };
  }
  function bindAviso() {
    const av = app.querySelector('#av'); if (!av) return;
    av.onsubmit = async e => {
      e.preventDefault();
      const m = app.querySelector('#av-m'), er = app.querySelector('#av-e'), ok = app.querySelector('#av-ok');
      const listo = () => { av.hidden = true; ok.className = 'ok-msg'; ok.textContent = 'Gracias. Lo revisamos y corregimos la agenda.'; };
      if (!m.value.trim()) { er.textContent = 'Escribí qué cambió.'; m.focus(); return; }
      if (bot(av)) { listo(); return; }
      try { await enviarForm('aviso-cambio', av); listo(); } catch (x) { er.textContent = 'No se pudo enviar. Probá de nuevo o escribinos a ' + CONTACTO + '.'; }
    };
  }
  function bindSumar() {
    const fm = app.querySelector('#sf'); if (!fm) return;
    const er = app.querySelector('#s-err'), g = i => app.querySelector('#s-' + i).value.trim();
    fm.oninput = () => { er.textContent = ''; };
    fm.onsubmit = async e => {
      e.preventDefault();
      const ok = app.querySelector('#s-ok');
      const listo = () => { fm.hidden = true; ok.className = 'ok-msg'; ok.textContent = 'Recibido. La revisamos y, si está todo bien, aparece en la agenda en unos días.'; };
      const req = {espacio: 'el nombre del espacio', contacto: 'un contacto', pelicula: 'la película', fecha: 'la fecha', hora: 'la hora', lugar: 'dónde se proyecta', entrada: 'el tipo de entrada'};
      const miss = Object.keys(req).filter(k => !g(k));
      if (miss.length) { er.textContent = 'Falta ' + req[miss[0]] + '.'; app.querySelector('#s-' + miss[0]).focus(); return; }
      const u = g('link'); if (u && !/^https?:\/\/\S+\.\S+/.test(u)) { er.textContent = 'El link tiene que empezar con https://'; app.querySelector('#s-link').focus(); return; }
      if (bot(fm)) { listo(); return; }
      const btn = fm.querySelector('button.btn'); btn.disabled = true; btn.textContent = 'Enviando…';
      try { await enviarForm('sumar-funcion', fm); listo(); }
      catch (x) { btn.disabled = false; btn.textContent = 'Enviar función'; er.textContent = 'No se pudo enviar. Probá de nuevo o escribinos a ' + CONTACTO + '.'; }
    };
  }
  function mapa() {
    const el = app.querySelector('#mapa'), pts = Object.keys(SEDES).filter(k => typeof SEDES[k].lat === 'number');
    if (!pts.length) return;
    const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'; document.head.appendChild(css);
    const js = document.createElement('script'); js.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
    js.onload = () => {
      const L = G.L; el.hidden = false;
      const m = L.map(el, {scrollWheelZoom: false});
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 18, attribution: '© OpenStreetMap'}).addTo(m);
      const b = [];
      pts.forEach(k => { const s = SEDES[k]; b.push([s.lat, s.lng]); L.circleMarker([s.lat, s.lng], {radius: 8, color: '#c8361f', fillColor: '#e5573f', fillOpacity: .9, weight: 2}).addTo(m).bindPopup('<a href="' + url.sede(k) + '">' + esc(s.n) + '</a><br>' + esc(s.d)); });
      m.fitBounds(b, {padding: [24, 24]});
    };
    document.head.appendChild(js);
  }
}

G.CG = {setup, agenda, detalle, sedes, sede, calendario, sumar, como, noEncontrada, meta, evento, url, SITE,
  get F() { return F; }, get SEDES() { return SEDES; }, get HOY() { return HOY; }};
if (G.document && !G.CG_PRERENDER) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot(); }
})(typeof window !== 'undefined' ? window : globalThis);
