// Recibe los formularios del sitio (Sumá tu función y Aviso de cambio)
// y los manda por correo a hola@cinegratis.com.ar con la API de Brevo.
// Necesita la variable BREVO_API_KEY en Cloudflare Pages → Settings → Variables and Secrets.
const DESTINO = 'hola@cinegratis.com.ar';
const FORMS = {
  'sumar-funcion': {
    asunto: d => 'Nueva función: ' + (d.pelicula || '') + ' · ' + (d.espacio || ''),
    campos: ['espacio','contacto','pelicula','direccion_pelicula','fecha','hora','lugar','entrada','link','notas'],
  },
  'aviso-cambio': {
    asunto: d => 'Aviso de cambio: ' + (d.funcion || ''),
    campos: ['funcion','mensaje','contacto'],
  },
};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

export async function onRequestPost({ request, env }) {
  let d;
  try { d = Object.fromEntries((await request.formData()).entries()); }
  catch (e) { return new Response('Formulario inválido', { status: 400 }); }
  const f = FORMS[d['form-name']];
  if (!f) return new Response('Formulario desconocido', { status: 400 });
  if (d['bot-field']) return new Response('ok');           // trampa para bots
  if (!env.BREVO_API_KEY) return new Response('Falta BREVO_API_KEY', { status: 500 });
  const filas = f.campos.map(k => '<tr><td style="padding:4px 12px 4px 0;color:#666">' + esc(k) + '</td><td style="padding:4px 0">' + esc(String(d[k] || '').slice(0, 4000)).replace(/\n/g, '<br>') + '</td></tr>').join('');
  const r = await fetch('https://api.brevo.com/v3/smtp/email', {
    method: 'POST',
    headers: { 'api-key': env.BREVO_API_KEY, 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify({
      sender: { name: 'CINE GRATIS', email: DESTINO },
      to: [{ email: DESTINO }],
      subject: f.asunto(d).slice(0, 180),
      htmlContent: '<table style="font:15px/1.4 sans-serif">' + filas + '</table>',
    }),
  });
  if (!r.ok) return new Response('No se pudo enviar', { status: 502 });
  return new Response('ok');
}
