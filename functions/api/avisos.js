// Avisame: seguir sedes, directores y ciclos, y recibir un mail los jueves
// cuando aparece una función nueva que coincide.
//
//   POST /api/avisos                     {email, sedes, directores, ciclos, carta}
//        → manda un mail para confirmar (nada queda guardado hasta el clic)
//   GET  /api/avisos?accion=confirmar&t=  → guarda en Brevo y lleva a "Mis avisos"
//   GET  /api/avisos?accion=estado&t=     → lo que sigue esa persona (link firmado)
//   POST /api/avisos?accion=guardar      {t, sedes, directores, ciclos}
//        → reemplaza lo que sigue; vacío = baja de los avisos
//
// Los datos viven en Brevo: lista "CINE GRATIS · Avisos" y los atributos
// SIGUE_SEDES, SIGUE_DIRECTORES y SIGUE_CICLOS (texto separado por "|").
// Los links se firman con una clave derivada de BREVO_API_KEY. El link a "Mis
// avisos" queda guardado en el atributo AVISOS_LINK, y scripts/avisos.py lo
// usa tal cual en los mails de los jueves.

const REMITENTE = { name: 'CINE GRATIS', email: 'hola@cinegratis.com.ar' };
const SITIO = 'https://cinegratis.com.ar';
const LISTA = 'CINE GRATIS · Avisos';
const LISTA_CARTA = 25;          // la lista de la carta de los jueves
const CARPETA = 24;              // carpeta CINE GRATIS en Brevo
const ATRIB = { sedes: 'SIGUE_SEDES', directores: 'SIGUE_DIRECTORES', ciclos: 'SIGUE_CICLOS' };
const ATRIB_LINK = 'AVISOS_LINK';   // link a "Mis avisos" que usa el envío de los jueves
const MAX = 20;                  // seguimientos por persona
const VIGENCIA_PEDIDO = 7 * 864e5;

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const okMail = e => /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,}$/.test(e);

// --- firma ------------------------------------------------------------------
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const deb64u = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));
async function clave(env) {
  const raw = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('avisos:' + env.BREVO_API_KEY));
  return crypto.subtle.importKey('raw', raw, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign', 'verify']);
}
async function firmar(env, obj) {
  const cuerpo = b64u(new TextEncoder().encode(JSON.stringify(obj)));
  const sig = await crypto.subtle.sign('HMAC', await clave(env), new TextEncoder().encode(cuerpo));
  return cuerpo + '.' + b64u(sig);
}
async function leer(env, t) {
  try {
    const [cuerpo, sig] = String(t || '').split('.');
    if (!cuerpo || !sig) return null;
    const ok = await crypto.subtle.verify('HMAC', await clave(env), deb64u(sig), new TextEncoder().encode(cuerpo));
    return ok ? JSON.parse(new TextDecoder().decode(deb64u(cuerpo))) : null;
  } catch (e) { return null; }
}

// --- Brevo -----------------------------------------------------------------
async function brevo(env, metodo, ruta, cuerpo) {
  const r = await fetch('https://api.brevo.com/v3' + ruta, {
    method: metodo,
    headers: { 'api-key': env.BREVO_API_KEY, accept: 'application/json', 'content-type': 'application/json' },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  });
  const txt = await r.text();
  let data = null; try { data = txt ? JSON.parse(txt) : null; } catch (e) { data = txt; }
  return { ok: r.ok, status: r.status, data };
}
let LISTA_ID = null, ATRIB_OK = false;
async function preparar(env) {
  if (!ATRIB_OK) {
    for (const a of [...Object.values(ATRIB), ATRIB_LINK]) await brevo(env, 'POST', '/contacts/attributes/normal/' + a, { type: 'text' }); // si ya existe, Brevo responde 400 y seguimos
    ATRIB_OK = true;
  }
  if (!LISTA_ID) {
    for (let off = 0; off < 500 && !LISTA_ID; off += 50) {
      const r = await brevo(env, 'GET', '/contacts/lists?limit=50&offset=' + off);
      const ls = (r.data && r.data.lists) || [];
      const l = ls.find(x => x.name === LISTA);
      if (l) LISTA_ID = l.id;
      if (ls.length < 50) break;
    }
    if (!LISTA_ID) {
      const r = await brevo(env, 'POST', '/contacts/lists', { name: LISTA, folderId: CARPETA });
      if (!r.ok) throw new Error('lista');
      LISTA_ID = r.data.id;
    }
  }
  return LISTA_ID;
}
const partir = s => String(s || '').split('|').map(x => x.trim()).filter(Boolean);
async function seguimientos(env, email) {
  const r = await brevo(env, 'GET', '/contacts/' + encodeURIComponent(email));
  if (!r.ok) return { existe: false, sedes: [], directores: [], ciclos: [], listas: [] };
  const a = r.data.attributes || {};
  return { existe: true, sedes: partir(a[ATRIB.sedes]), directores: partir(a[ATRIB.directores]), ciclos: partir(a[ATRIB.ciclos]), listas: r.data.listIds || [] };
}

// --- datos que llegan del sitio ---------------------------------------------
const limpiar = (arr, largo = 80) => [...new Set((Array.isArray(arr) ? arr : []).map(x => String(x || '').replace(/\|/g, ' ').replace(/\s+/g, ' ').trim().slice(0, largo)).filter(Boolean))];
function pedidoDe(d) {
  const p = { sedes: limpiar(d.sedes, 30), directores: limpiar(d.directores), ciclos: limpiar(d.ciclos) };
  let n = 0;
  for (const k of ['sedes', 'directores', 'ciclos']) { p[k] = p[k].slice(0, Math.max(0, MAX - n)); n += p[k].length; }
  return p;
}
const juntar = (a, b) => { const out = [...a]; for (const x of b) if (!out.some(y => y.toLowerCase() === x.toLowerCase())) out.push(x); return out; };

function listaHtml(p, nombres) {
  const fila = (t, xs) => xs.length ? '<p style="margin:0 0 6px"><b>' + t + ':</b> ' + xs.map(esc).join(', ') + '</p>' : '';
  return fila('Sedes', p.sedes.map(k => nombres[k] || k)) + fila('Directores', p.directores) + fila('Ciclos', p.ciclos);
}
const mailHtml = (titulo, cuerpo, boton, link) =>
  '<div style="background:#f6f2ea;padding:24px 0"><div style="max-width:520px;margin:0 auto;background:#fffdf9;border:1px solid #e1dbce;padding:28px;font:16px/1.5 Helvetica,Arial,sans-serif;color:#1b1a18">' +
  '<p style="font:italic 20px Georgia,serif;margin:0 0 18px"><i>cine</i> <b>gratis</b></p>' +
  '<h1 style="font:400 26px/1.2 Georgia,serif;margin:0 0 14px">' + titulo + '</h1>' + cuerpo +
  '<p style="margin:22px 0"><a href="' + link + '" style="background:#1b1a18;color:#f6f2ea;padding:12px 18px;text-decoration:none;display:inline-block">' + boton + '</a></p>' +
  '<p style="font-size:13px;color:#655f54;margin:18px 0 0">Si no pediste esto, ignorá este mail: no queda nada guardado.</p></div></div>';

export async function onRequest({ request, env }) {
  if (!env.BREVO_API_KEY) return json({ error: 'Falta BREVO_API_KEY' }, 500);
  const url = new URL(request.url);
  const accion = url.searchParams.get('accion') || (request.method === 'POST' ? 'pedir' : '');
  try {
    // 1. Pedir avisos: solo manda el mail de confirmación.
    if (accion === 'pedir' && request.method === 'POST') {
      const d = await request.json().catch(() => ({}));
      if (d.bot) return json({ ok: true });
      const email = String(d.email || '').trim().toLowerCase();
      if (!okMail(email)) return json({ error: 'Escribí un correo válido.' }, 400);
      const p = pedidoDe(d);
      if (!p.sedes.length && !p.directores.length && !p.ciclos.length) return json({ error: 'Elegí al menos una sede, un director o un ciclo.' }, 400);
      const nombres = d.nombres && typeof d.nombres === 'object' ? d.nombres : {};
      const t = await firmar(env, { e: email, ...p, c: !!d.carta, ts: Date.now() });
      const link = SITIO + '/api/avisos?accion=confirmar&t=' + encodeURIComponent(t);
      const r = await brevo(env, 'POST', '/smtp/email', {
        sender: REMITENTE, to: [{ email }], tags: ['avisame-confirmacion'],
        subject: 'Confirmá tus avisos de CINE GRATIS',
        htmlContent: mailHtml('Confirmá tus avisos',
          '<p style="margin:0 0 14px">Cuando aparezca una función gratis de lo que elegiste, te llega un mail los jueves a la tarde. Uno solo por semana, y solo si hay algo nuevo.</p>' +
          listaHtml(p, nombres) + (d.carta ? '<p style="margin:10px 0 0">También te sumamos a la carta de los jueves.</p>' : ''),
          'Confirmar avisos', link),
      });
      if (!r.ok) return json({ error: 'No se pudo mandar el mail. Probá de nuevo en un rato.' }, 502);
      return json({ ok: true });
    }

    // 2. Confirmar: guarda (sumando a lo que ya seguía) y lleva a "Mis avisos".
    if (accion === 'confirmar') {
      const tk = await leer(env, url.searchParams.get('t'));
      if (!tk || !tk.e || Date.now() - (tk.ts || 0) > VIGENCIA_PEDIDO) return Response.redirect(SITIO + '/#avisos?error=link', 303);
      const lista = await preparar(env);
      const antes = await seguimientos(env, tk.e);
      const nuevo = { sedes: juntar(antes.sedes, tk.sedes || []), directores: juntar(antes.directores, tk.directores || []), ciclos: juntar(antes.ciclos, tk.ciclos || []) };
      const m = await firmar(env, { e: tk.e, m: 1 });
      const attributes = { [ATRIB.sedes]: nuevo.sedes.join('|'), [ATRIB.directores]: nuevo.directores.join('|'), [ATRIB.ciclos]: nuevo.ciclos.join('|'),
                           [ATRIB_LINK]: SITIO + '/#avisos?t=' + encodeURIComponent(m) };
      const listIds = [lista].concat(tk.c ? [LISTA_CARTA] : []);
      const r = await brevo(env, 'POST', '/contacts', { email: tk.e, attributes, listIds, updateEnabled: true });
      if (!r.ok) return Response.redirect(SITIO + '/#avisos?error=guardar', 303);
      return Response.redirect(SITIO + '/#avisos?ok=1&t=' + encodeURIComponent(m), 303);
    }

    // 3. Ver lo que sigue (link firmado de "Mis avisos").
    if (accion === 'estado') {
      const tk = await leer(env, url.searchParams.get('t'));
      if (!tk || !tk.m || !tk.e) return json({ error: 'El link no es válido.' }, 403);
      const s = await seguimientos(env, tk.e);
      return json({ email: tk.e, sedes: s.sedes, directores: s.directores, ciclos: s.ciclos });
    }

    // 4. Guardar cambios desde "Mis avisos". Vacío = baja.
    if (accion === 'guardar' && request.method === 'POST') {
      const d = await request.json().catch(() => ({}));
      const tk = await leer(env, d.t);
      if (!tk || !tk.m || !tk.e) return json({ error: 'El link no es válido.' }, 403);
      const lista = await preparar(env);
      const p = pedidoDe(d);
      const vacio = !p.sedes.length && !p.directores.length && !p.ciclos.length;
      const cuerpo = { attributes: { [ATRIB.sedes]: p.sedes.join('|'), [ATRIB.directores]: p.directores.join('|'), [ATRIB.ciclos]: p.ciclos.join('|') } };
      if (vacio) cuerpo.unlinkListIds = [lista]; else cuerpo.listIds = [lista];
      const r = await brevo(env, 'PUT', '/contacts/' + encodeURIComponent(tk.e), cuerpo);
      if (!r.ok) return json({ error: 'No se pudo guardar. Probá de nuevo en un rato.' }, 502);
      return json({ ok: true, baja: vacio });
    }
    return json({ error: 'Acción desconocida' }, 400);
  } catch (e) {
    return json({ error: 'Algo falló. Probá de nuevo en un rato.' }, 500);
  }
}
