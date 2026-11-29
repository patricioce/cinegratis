// Suscribe un correo a la lista CINE GRATIS de Brevo y le dice al sitio si salió bien.
// (Desde el navegador no se puede leer la respuesta de Brevo; desde acá, sí.)
//
// Dos caminos:
// 1. Si en Netlify está la variable BREVO_API_KEY: usa la API de Brevo (lo más confiable).
//    Lista: BREVO_LIST_ID, o la 25 ("CINE GRATIS") si no se define.
// 2. Si no: manda el mismo formulario de Brevo que usaba la web y lee lo que contesta.
const FORM = process.env.BREVO_FORM_URL || 'https://c1a74b14.sibforms.com/serve/MUIFADYSBNu0MZ0tgSG4dI0rDqScPvK3yTKwLsilNwqH2RHDL8lVmjcBFbC04U87Fq1mJae1CaBvXzdgVI0ZyK5svlvJhpURsUAUdk_jSfK824SU0dUnReYuJRpss3pr-lGnsk2mG0RVJo53UZ1WdtPYK62NIgj4itXnNIuUCi9iDC5Qr2I_x7zbPkFVsvcRyx6O3zWysm5o3-mg';
const KEY = process.env.BREVO_API_KEY || '';
const LIST = Number(process.env.BREVO_LIST_ID || 25);
const FALLO = 'No pudimos anotarte en este momento. Probá de nuevo en un rato o escribinos a hola@cinegratis.com.ar.';

const json = (status, obj) => new Response(JSON.stringify(obj), {status, headers: {'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store'}});

export default async (req) => {
  if (req.method !== 'POST') return json(405, {ok: false, msg: 'Método no permitido.'});
  let email = '';
  try { email = String((await req.json()).email || '').trim(); } catch (e) { /* cuerpo vacío o roto */ }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 254) return json(400, {ok: false, msg: 'Escribí un correo válido.'});

  try {
    if (KEY) {
      const r = await fetch('https://api.brevo.com/v3/contacts', {
        method: 'POST',
        headers: {'api-key': KEY, 'Content-Type': 'application/json', Accept: 'application/json'},
        body: JSON.stringify({email, listIds: [LIST], updateEnabled: true}),
      });
      if (r.ok || r.status === 204) return json(200, {ok: true});
      const t = await r.text();
      console.log('Brevo API', r.status, t.slice(0, 300));
      if (r.status === 400 && /invalid/i.test(t)) return json(400, {ok: false, msg: 'Brevo dice que ese correo no es válido. Revisalo.'});
      return json(502, {ok: false, msg: FALLO});
    }
    const r = await fetch(FORM, {
      method: 'POST',
      headers: {'Content-Type': 'application/x-www-form-urlencoded', Accept: 'application/json'},
      body: new URLSearchParams({EMAIL: email, email_address_check: '', locale: 'es'}).toString(),
    });
    const t = await r.text();
    let j = null; try { j = JSON.parse(t); } catch (e) { /* Brevo a veces contesta HTML */ }
    if (r.ok && (!j || j.success !== false)) return json(200, {ok: true});
    console.log('Brevo formulario', r.status, t.slice(0, 300));
    return json(502, {ok: false, msg: FALLO});
  } catch (e) {
    console.log('Brevo sin respuesta', e && e.message);
    return json(502, {ok: false, msg: FALLO});
  }
};
