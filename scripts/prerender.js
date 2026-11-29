/* Arma las páginas con la cartelera ya escrita, usando la misma lógica que el navegador
   (public/app.js). Lo llama scripts/build.py. Escribe en public/:
   index.html, f/<id>/index.html, sede/<clave>/index.html, sedes/, calendario/, sumar/,
   como-funciona/, 404.html y sitemap.xml. */
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..'), PUB = path.join(ROOT, 'public');
globalThis.CG_PRERENDER = true;
require(path.join(PUB, 'app.js'));
const CG = globalThis.CG;

const read = n => JSON.parse(fs.readFileSync(path.join(PUB, 'data', n + '.json'), 'utf8'));
const hoy = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Argentina/Buenos_Aires'}).format(new Date());
CG.setup({funciones: read('funciones'), sedes: read('sedes'), elegidas: read('elegidas'), hoy});
const tpl = fs.readFileSync(path.join(ROOT, 'plantilla', 'index.html'), 'utf8');
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const SITE = CG.SITE;
const ogDe = id => fs.existsSync(path.join(PUB, 'og', id + '.png')) ? SITE + '/og/' + id + '.png' : SITE + '/og.png';

function head(m, img) {
  const u = SITE + m.path;
  const ld = (m.ld || []).filter(Boolean);
  return '<title>' + esc(m.title) + '</title>\n' +
    '<meta name="description" content="' + esc(m.desc) + '">\n' +
    '<link rel="canonical" href="' + u + '">\n' +
    '<meta property="og:title" content="' + esc(m.ogTitle || m.title.replace(/ \| CINE GRATIS$/, '')) + '">\n' +
    '<meta property="og:description" content="' + esc(m.desc) + '">\n' +
    '<meta property="og:url" content="' + u + '">\n' +
    '<meta property="og:type" content="' + (m.f ? 'article' : 'website') + '">\n' +
    '<meta property="og:image" content="' + img + '">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n' +
    '<meta property="og:image:alt" content="' + esc(m.ogTitle || m.title) + '">\n' +
    (ld.length ? '<script type="application/ld+json">' + JSON.stringify(ld.length === 1 ? ld[0] : ld).replace(/</g, '\\u003c') + '</script>\n' : '');
}
const escribir = (rel, html) => { const p = path.join(PUB, rel); fs.mkdirSync(path.dirname(p), {recursive: true}); fs.writeFileSync(p, html); };
function pagina(rel, m, img, body, pre = true) {
  let h = tpl.replace(/<!--HEAD-->[\s\S]*?<!--\/HEAD-->/, () => '<!--HEAD-->' + head(m, img) + '<!--/HEAD-->')
    .replace(/<!--APP-->[\s\S]*?<!--\/APP-->/, () => '<!--APP-->' + body + '<!--/APP-->');
  if (pre) h = h.replace('<main class="wrap" id="app">', '<main class="wrap" id="app" data-pre="1">');
  escribir(rel, h);
}

const urls = [];
// Inicio: cartelera de las próximas tres semanas, con fechas explícitas (no depende del día en que se lee).
const mi = CG.meta({r: 'agenda'});
pagina('index.html', mi, SITE + '/og.png', CG.agenda({estatico: true}));
urls.push(['/', 'daily', '1.0']);
// Una página por función
for (const f of CG.F) {
  const m = CG.meta({r: 'f', id: f.id}), img = ogDe(f.id);
  m.ld = [CG.evento(f, img)].filter(Boolean);
  m.ogTitle = f.titulo + ' · CINE GRATIS';
  pagina(path.join('f', f.id, 'index.html'), m, img, CG.detalle(f));
  if (f.fecha >= hoy) urls.push([CG.url.f(f.id), 'weekly', '0.7']);
}
// Una página por sede
for (const k of Object.keys(CG.SEDES)) {
  pagina(path.join('sede', k, 'index.html'), CG.meta({r: 'sede', k}), SITE + '/og.png', CG.sede(k));
  urls.push([CG.url.sede(k), 'weekly', '0.6']);
}
for (const [r, fn] of [['sedes', CG.sedes], ['calendario', CG.calendario], ['sumar', CG.sumar], ['como-funciona', CG.como]]) {
  pagina(path.join(r, 'index.html'), CG.meta({r}), SITE + '/og.png', fn());
  urls.push(['/' + r + '/', 'monthly', '0.4']);
}
pagina('404.html', {title: 'No encontrada | CINE GRATIS', desc: 'Esa página no existe. La agenda de cine gratis sigue en pie.', path: '/404', ld: []}, SITE + '/og.png', CG.noEncontrada());

escribir('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
  urls.map(([u, c, p]) => '<url><loc>' + SITE + u + '</loc><lastmod>' + hoy + '</lastmod><changefreq>' + c + '</changefreq><priority>' + p + '</priority></url>').join('\n') + '\n</urlset>\n');
console.log('Páginas armadas:', urls.length, '(+ 404)');
