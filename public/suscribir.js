/* CINE GRATIS · invitación a la carta de los jueves
   Una franja que sube desde abajo (en compu, una tarjeta abajo a la derecha)
   cuando la persona ya vio unas cuantas páginas del sitio.

   Cuándo aparece:
   - en la tercera página vista (después de unos segundos), o
   - en la segunda, si se quedó leyendo 20 segundos.
   Cuándo no aparece:
   - si ya se suscribió desde este navegador (acá o en el recuadro de la portada);
   - si la cerró en los últimos 30 días;
   - si llegó desde la newsletter (links con utm_medium=email o utm_source=brevo);
   - si el recuadro de suscripción de la portada está a la vista;
   - si está apagada desde el panel (Secciones → "Invitación a suscribirse").
   Las páginas se cuentan en el navegador de cada visitante (localStorage), sin cookies.
*/
(function () {
  'use strict';
  var BREVO = 'https://c1a74b14.sibforms.com/serve/MUIFADYSBNu0MZ0tgSG4dI0rDqScPvK3yTKwLsilNwqH2RHDL8lVmjcBFbC04U87Fq1mJae1CaBvXzdgVI0ZyK5svlvJhpURsUAUdk_jSfK824SU0dUnReYuJRpss3pr-lGnsk2mG0RVJo53UZ1WdtPYK62NIgj4itXnNIuUCi9iDC5Qr2I_x7zbPkFVsvcRyx6O3zWysm5o3-mg';
  var DIA = 864e5, PAUSA = 30 * DIA;
  var DEF = {
    kicker: 'LA CARTA DE LOS JUEVES',
    titulo: 'Que no se te pase la próxima.',
    texto: 'Cada jueves, lo gratis de la semana en tu correo. Una carta corta, gratis como todo acá.',
    boton: 'Mandámela',
    cerrar: 'Ahora no',
    exito: 'Listo. El jueves te llega la primera.'
  };

  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function sget(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function sset(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }

  // Llegó desde la newsletter: no molestar en esta visita.
  if (/[?&](utm_medium=email|utm_source=brevo)/i.test(location.search)) sset('cg_desde_carta', '1');

  function bloqueado() {
    if (get('cg_suscripto')) return true;
    if (sget('cg_desde_carta')) return true;
    if (sget('cg_popup_visto')) return true;            // una vez por visita, como mucho
    var c = +get('cg_popup_cerrado') || 0;
    return Date.now() - c < PAUSA;
  }
  if (bloqueado()) return;

  // Contar páginas: cada carga, y cada cambio de sección dentro de la portada (#sede-…, #f-…).
  var vistas = +get('cg_vistas') || 0, timer = null, ultimo = location.pathname + location.hash;
  function vista() {
    vistas += 1; set('cg_vistas', String(vistas));
    clearTimeout(timer);
    if (vistas >= 3) timer = setTimeout(intentar, 4000);
    else if (vistas === 2) timer = setTimeout(intentar, 20000);
  }
  addEventListener('hashchange', function () {
    var ahora = location.pathname + location.hash;
    if (ahora === ultimo) return;
    ultimo = ahora; vista();
  });
  vista();

  var sitio = null;
  function textos() {
    if (sitio) return Promise.resolve(sitio);
    return fetch('/data/sitio.json', { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : {}; })
      .catch(function () { return {}; })
      .then(function (s) { sitio = s || {}; return sitio; });
  }

  function recuadroVisible() {
    var tk = document.getElementById('tk');
    if (!tk) return false;
    var r = tk.getBoundingClientRect();
    return r.bottom > 0 && r.top < innerHeight;
  }

  function intentar() {
    if (bloqueado() || document.getElementById('cg-sus')) return;
    textos().then(function (s) {
      var m = s.mostrar || {};
      if (m.popup === false) return;
      if (recuadroVisible()) { timer = setTimeout(intentar, 8000); return; }
      var t = {}, k;
      for (k in DEF) t[k] = DEF[k];
      var p = s.popup || {};
      for (k in p) if (p[k]) t[k] = p[k];
      mostrar(t);
    });
  }

  function esc(x) { return String(x).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  var CSS =
    '#cg-sus{position:fixed;z-index:60;left:0;right:0;bottom:0;padding:0 10px calc(10px + env(safe-area-inset-bottom));pointer-events:none;' +
      'transform:translateY(110%);transition:transform .45s cubic-bezier(.2,.8,.2,1)}' +
    '#cg-sus.in{transform:none}' +
    '#cg-sus .c{pointer-events:auto;position:relative;max-width:440px;margin:0 auto;background:var(--card,#fffdf9);color:var(--ink,#1b1a18);' +
      'border:1px solid var(--line,#e1dbce);border-radius:12px;padding:18px 18px 16px;box-shadow:0 12px 40px rgba(0,0,0,.22);' +
      'font:15px/1.5 "Space Grotesk",system-ui,sans-serif}' +
    '#cg-sus .k{margin:0 34px 6px 0;font:500 11px/1.2 "Space Grotesk",system-ui,sans-serif;letter-spacing:.12em;color:var(--luz,#a4560a)}' +
    '#cg-sus h2{margin:0 34px 6px 0;padding:0;border:0;font:400 22px/1.15 Fraunces,Georgia,serif}' +
    '#cg-sus p.t{margin:0 0 12px;color:var(--mute,#655f54)}' +
    '#cg-sus form{display:flex;gap:8px}' +
    '#cg-sus input[type=email]{flex:1;min-width:0;height:44px;border:1px solid var(--line,#e1dbce);border-radius:6px;padding:0 12px;' +
      'background:var(--bg,#f6f2ea);color:inherit;font:16px "Space Grotesk",system-ui,sans-serif}' +
    '#cg-sus button.s{height:44px;padding:0 16px;border:0;border-radius:6px;background:var(--ink,#1b1a18);color:var(--bg,#f6f2ea);' +
      'font:500 15px "Space Grotesk",system-ui,sans-serif;cursor:pointer;white-space:nowrap}' +
    '#cg-sus button.s:disabled{opacity:.6}' +
    '#cg-sus .x{position:absolute;top:8px;right:8px;width:36px;height:36px;border:0;background:none;color:var(--mute,#655f54);font-size:22px;line-height:1;cursor:pointer;border-radius:50%}' +
    '#cg-sus .no{display:inline-block;margin-top:10px;border:0;background:none;padding:0;color:var(--mute,#655f54);font:13px "Space Grotesk",system-ui,sans-serif;text-decoration:underline;cursor:pointer}' +
    '#cg-sus .err{margin:8px 0 0;color:#b3261e;font-size:13px}#cg-sus .err:empty{display:none}' +
    '#cg-sus .ok{margin:4px 0 0;font:400 19px/1.35 Fraunces,Georgia,serif}' +
    '#cg-sus .hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}' +
    '#cg-sus .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}' +
    '@media (min-width:760px){#cg-sus{left:auto;right:20px;bottom:20px;padding:0;width:400px}}' +
    '@media (prefers-reduced-motion:reduce){#cg-sus{transition:none}}';

  function mostrar(t) {
    sset('cg_popup_visto', '1');
    var st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    var d = document.createElement('div');
    d.id = 'cg-sus';
    d.setAttribute('role', 'dialog');
    d.setAttribute('aria-labelledby', 'cg-sus-t');
    d.innerHTML =
      '<div class="c">' +
        '<button class="x" type="button" aria-label="Cerrar">×</button>' +
        '<p class="k">' + esc(t.kicker) + '</p>' +
        '<h2 id="cg-sus-t">' + esc(t.titulo) + '</h2>' +
        '<p class="t">' + esc(t.texto) + '</p>' +
        '<form novalidate>' +
          '<input class="hp" name="bot-field" tabindex="-1" autocomplete="off" aria-hidden="true">' +
          '<label class="sr" for="cg-sus-m">Tu correo</label>' +
          '<input id="cg-sus-m" type="email" autocomplete="email" inputmode="email" placeholder="nombre@correo.com">' +
          '<button class="s">' + esc(t.boton) + '</button>' +
        '</form>' +
        '<p class="err" aria-live="polite"></p>' +
        '<button class="no" type="button">' + esc(t.cerrar) + '</button>' +
      '</div>';
    document.body.appendChild(d);
    requestAnimationFrame(function () { requestAnimationFrame(function () { d.classList.add('in'); }); });

    function cerrar(recordar) {
      if (recordar) set('cg_popup_cerrado', String(Date.now()));
      d.classList.remove('in');
      removeEventListener('keydown', tecla);
      setTimeout(function () { d.remove(); st.remove(); }, 500);
    }
    function tecla(e) { if (e.key === 'Escape') cerrar(true); }
    addEventListener('keydown', tecla);
    d.querySelector('.x').onclick = function () { cerrar(true); };
    d.querySelector('.no').onclick = function () { cerrar(true); };

    var f = d.querySelector('form'), er = d.querySelector('.err'), btn = d.querySelector('button.s');
    f.onsubmit = function (e) {
      e.preventDefault();
      var v = d.querySelector('#cg-sus-m').value.trim();
      er.textContent = '';
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) { er.textContent = 'Revisá el correo.'; return; }
      if (f.querySelector('[name=bot-field]').value) { cerrar(false); return; }
      btn.disabled = true; btn.textContent = 'Enviando…';
      fetch(BREVO, {
        method: 'POST', mode: 'no-cors',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ EMAIL: v, ORIGEN: 'popup', email_address_check: '', locale: 'es' }).toString()
      }).then(function () {
        set('cg_suscripto', '1');
        f.remove(); d.querySelector('.no').remove(); d.querySelector('.t').remove();
        var ok = document.createElement('p'); ok.className = 'ok'; ok.textContent = t.exito;
        d.querySelector('.c').appendChild(ok);
        setTimeout(function () { cerrar(false); }, 4500);
      }).catch(function () {
        btn.disabled = false; btn.textContent = t.boton;
        er.textContent = 'No se pudo enviar. Probá de nuevo en un rato.';
      });
    };
  }
})();
