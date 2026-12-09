"""Genera los calendarios .ics a partir de public/data/funciones.json.
Lo corre Cloudflare Pages en cada publicación (ver README)."""
import json, datetime, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
F = json.load(open(os.path.join(PUB, 'data', 'funciones.json'), encoding='utf-8'))
S = json.load(open(os.path.join(PUB, 'data', 'sedes.json'), encoding='utf-8'))
if isinstance(S, list):  # el panel guarda las sedes como lista
    S = {x['id']: x for x in S if x.get('id')}

def _slug(t):
    import re, unicodedata
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:40] or 'funcion'

for _f in F:  # funciones cargadas a mano desde el panel pueden venir sin id
    if not _f.get('id'):
        _f['id'] = _slug(_f.get('titulo')) + '-' + (_f.get('fecha') or '')[5:].replace('-', '')
S = {k: v for k, v in S.items() if not v.get('oculta')}
F = [f for f in F if not f.get('oculta') and f.get('fecha') and f.get('titulo') and f.get('sede') in S]
ENT = {'libre': 'Entrada libre', 'reserva': 'Con reserva', 'retiro': 'Retirar entrada', 'gorra': 'A la gorra'}
STAMP = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')

def esc(s):
    s = str(s).replace('\\', '\\\\')
    for a, b in ((';', '\\;'), (',', '\\,'), ('\n', '\\n')):
        s = s.replace(a, b)
    return s

def fold(line):
    b = line.encode('utf-8')
    if len(b) <= 74:
        return line
    out, cur = [], ''
    for ch in line:
        if len((cur + ch).encode('utf-8')) > 73:
            out.append(cur); cur = ' ' + ch
        else:
            cur += ch
    out.append(cur)
    return '\r\n'.join(out)

def event(f):
    s = S.get(f['sede'], {})
    d = f['fecha'].replace('-', '')
    lines = ['BEGIN:VEVENT', 'UID:' + f['id'] + '@cinegratis.com.ar', 'DTSTAMP:' + STAMP]
    if f.get('hora'):
        h, m = map(int, f['hora'].split(':'))
        start = datetime.datetime.strptime(d, '%Y%m%d').replace(hour=h, minute=m)
        end = start + datetime.timedelta(hours=2)
        lines += ['DTSTART;TZID=America/Argentina/Buenos_Aires:' + start.strftime('%Y%m%dT%H%M%S'),
                  'DTEND;TZID=America/Argentina/Buenos_Aires:' + end.strftime('%Y%m%dT%H%M%S')]
    else:
        nxt = (datetime.datetime.strptime(d, '%Y%m%d') + datetime.timedelta(days=1)).strftime('%Y%m%d')
        lines += ['DTSTART;VALUE=DATE:' + d, 'DTEND;VALUE=DATE:' + nxt]
    desc = ' · '.join(x for x in [f.get('director'), f.get('extra'), f.get('ciclo')] if x)
    desc = (desc + '\n' if desc else '') + ENT.get(f['entrada'], '') + '. ' + s.get('e', '') + '\nhttps://cinegratis.com.ar/#f-' + f['id']
    if f.get('suspendida'):
        lines.append('STATUS:CANCELLED')
    lines += ['SUMMARY:' + esc(('SUSPENDIDA · ' if f.get('suspendida') else '') + f['titulo'] + ' · CINE GRATIS'),
              'LOCATION:' + esc(s.get('n', '') + ', ' + s.get('d', '')),
              'DESCRIPTION:' + esc(desc),
              'URL:https://cinegratis.com.ar/#f-' + f['id'], 'END:VEVENT']
    return [fold(l) for l in lines]

def cal(name, items):
    head = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//CINE GRATIS//cinegratis.com.ar//ES', 'CALSCALE:GREGORIAN',
            'METHOD:PUBLISH', fold('X-WR-CALNAME:' + esc(name)), 'X-WR-TIMEZONE:America/Argentina/Buenos_Aires',
            'BEGIN:VTIMEZONE', 'TZID:America/Argentina/Buenos_Aires', 'BEGIN:STANDARD', 'DTSTART:19700101T000000',
            'TZOFFSETFROM:-0300', 'TZOFFSETTO:-0300', 'TZNAME:-03', 'END:STANDARD', 'END:VTIMEZONE']
    body = [l for f in items for l in event(f)]
    return '\r\n'.join(head + body + ['END:VCALENDAR']) + '\r\n'

def write(fname, name, items):
    with open(os.path.join(PUB, fname), 'w', encoding='utf-8', newline='') as fh:
        fh.write(cal(name, items))

write('calendario.ics', 'CINE GRATIS', F)
write('calendario-caba.ics', 'CINE GRATIS · CABA', [f for f in F if S.get(f['sede'], {}).get('z') == 'CABA'])
write('calendario-conurbano.ics', 'CINE GRATIS · Conurbano', [f for f in F if S.get(f['sede'], {}).get('z') == 'Conurbano'])
print('Calendarios generados:', len(F), 'funciones')


# Páginas para compartir: cinegratis.com.ar/f/CÓDIGO/ muestra la vista previa
# de la película (título, fecha, foto) en WhatsApp y redes, y lleva a la ficha.
import html, shutil
SH = os.path.join(PUB, 'f')
shutil.rmtree(SH, ignore_errors=True)
DN = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MN = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime('%Y-%m-%d')
n = 0
for f in F:
    if f['fecha'] < hoy:
        continue
    s = S.get(f['sede'], {})
    d = datetime.datetime.strptime(f['fecha'], '%Y-%m-%d')
    cuando = DN[d.weekday()].capitalize() + ' ' + str(d.day) + ' de ' + MN[d.month - 1] + (', ' + f['hora'] if f.get('hora') else '')
    desc = ('Suspendida. ' if f.get('suspendida') else '') + cuando + ' en ' + s.get('n', '') + '. ' + ENT.get(f['entrada'], 'Gratis') + '.'
    foto = str(f.get('foto') or '')
    foto = foto if foto.startswith('https://') else ('https://cinegratis.com.ar' + foto) if foto.startswith('/img/') else 'https://cinegratis.com.ar/og.png'
    url = 'https://cinegratis.com.ar/f/' + f['id'] + '/'
    dest = '/#f-' + f['id']
    e = lambda x: html.escape(str(x), quote=True)
    page = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            '<title>' + e(f['titulo']) + ' · CINE GRATIS</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta property="og:site_name" content="CINE GRATIS">'
            '<meta property="og:title" content="' + e(f['titulo'] + ' · CINE GRATIS') + '">'
            '<meta property="og:description" content="' + e(desc) + '">'
            '<meta property="og:image" content="' + e(foto) + '">'
            '<meta property="og:url" content="' + e(url) + '">'
            '<meta property="og:type" content="website">'
            '<meta name="twitter:card" content="summary_large_image">'
            '<link rel="canonical" href="' + e(url) + '">'
            '<meta http-equiv="refresh" content="0;url=' + e(dest) + '">'
            '<script>location.replace(' + json.dumps(dest) + ')</script>'
            '</head><body><a href="' + e(dest) + '">Ver la función en CINE GRATIS</a></body></html>\n')
    os.makedirs(os.path.join(SH, f['id']), exist_ok=True)
    with open(os.path.join(SH, f['id'], 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(page)
    n += 1
print('Páginas para compartir:', n)


# ---------------------------------------------------------------------------
# Páginas para buscadores: portada con la cartelera escrita en el HTML,
# una página por sede, el archivo de funciones pasadas y el sitemap.
# La portada solo se reescribe en Cloudflare (variable CF_PAGES) o con
# --prerender, para no ensuciar public/index.html en el repositorio.
import sys
BASE = 'https://cinegratis.com.ar'
E = lambda x: html.escape(str(x or ''), quote=True)
TODAS = [x for x in json.load(open(os.path.join(PUB, 'data', 'funciones.json'), encoding='utf-8'))
         if not x.get('oculta') and x.get('fecha') and x.get('titulo') and x.get('sede') in S]
for _f in TODAS:
    if not _f.get('id'):
        _f['id'] = _slug(_f.get('titulo')) + '-' + (_f.get('fecha') or '')[5:].replace('-', '')
TODAS.sort(key=lambda x: (x['fecha'], x.get('hora') or '99'))
PROX = [x for x in TODAS if x['fecha'] >= hoy]
PAS = [x for x in TODAS if x['fecha'] < hoy][::-1]


def cuando(f, con_dia=True):
    d = datetime.datetime.strptime(f['fecha'], '%Y-%m-%d')
    t = (DN[d.weekday()].capitalize() + ' ' if con_dia else '') + str(d.day) + ' de ' + MN[d.month - 1]
    return t + (' · ' + f['hora'] if f.get('hora') else '')


def item(f, sede_tambien=True):
    s = S.get(f['sede'], {})
    sub = ' · '.join(x for x in [f.get('director'), (s.get('n') if sede_tambien else ''), ENT.get(f['entrada'], '')] if x)
    return ('<li><a href="/#f-' + E(f['id']) + '">' + E(f['titulo']) + '</a><br><small>' + E(cuando(f)) +
            (' · ' + E(sub) if sub else '') + '</small></li>')


CSS = ('body{margin:0;background:#f6f2ea;color:#1b1a18;font:16px/1.55 "Space Grotesk",system-ui,sans-serif}'
       'main{max-width:720px;margin:0 auto;padding:24px 20px 60px}a{color:inherit}'
       'h1{font:300 clamp(34px,8vw,52px)/1.05 Fraunces,serif;margin:28px 0 8px}'
       'h2{font:400 22px/1.2 Fraunces,serif;margin:32px 0 8px;padding-top:12px;border-top:1px solid #e1dbce}'
       'ul{list-style:none;padding:0;margin:0}li{padding:10px 0;border-bottom:1px solid #e1dbce}'
       'li a{font:400 19px/1.25 Fraunces,serif;text-decoration:none}small,.n{color:#655f54}'
       '.logo{font:22px/1 Fraunces,serif;text-decoration:none}.aviso{border:1px solid currentColor;padding:12px 14px;margin:16px 0}')


def pagina(ruta, titulo, desc, cuerpo):
    url = BASE + ruta
    doc = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
           '<title>' + E(titulo) + '</title><meta name="description" content="' + E(desc) + '">'
           '<link rel="canonical" href="' + E(url) + '"><meta property="og:title" content="' + E(titulo) + '">'
           '<meta property="og:description" content="' + E(desc) + '"><meta property="og:image" content="' + BASE + '/og.png">'
           '<meta property="og:url" content="' + E(url) + '"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
           '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
           '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,400;1,9..144,400&family=Space+Grotesk:wght@400;500&display=swap" rel="stylesheet">'
           '<style>' + CSS + '</style></head><body><main><a class="logo" href="/"><i>cine</i> <b>gratis</b></a>' + cuerpo +
           '<p class="n" style="margin-top:40px"><a href="/">Ver la agenda de hoy</a> · <a href="/sedes/">Sedes</a> · <a href="/archivo/">Archivo</a></p>'
           '</main></body></html>\n')
    carpeta = os.path.join(PUB, ruta.strip('/'))
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(doc)
    return url


for carpeta in ('sedes', 'archivo'):
    shutil.rmtree(os.path.join(PUB, carpeta), ignore_errors=True)
urls = [BASE + '/']

# Una página por sede
ks = sorted(S, key=lambda k: S[k].get('n', ''))
for k in ks:
    s = S[k]
    prox = [f for f in PROX if f['sede'] == k]
    pas = [f for f in PAS if f['sede'] == k]
    lugar = ', '.join(x for x in [s.get('d'), s.get('b')] if x)
    cuerpo = ('<h1>' + E(s.get('n')) + '</h1><p class="n">' + E(lugar) + (' · Conurbano' if s.get('z') == 'Conurbano' else '') + '</p>'
              '<p>' + E(s.get('e')) + '</p>' + ('<p><a href="' + E(s['u']) + '" rel="noopener">Web de la sede</a></p>' if str(s.get('u') or '').startswith('https://') else ''))
    if not prox and s.get('temporada'):
        cuerpo += '<p class="aviso">' + E(s['temporada']) + '</p>'
    cuerpo += '<h2>Próximas funciones gratis</h2>' + ('<ul>' + ''.join(item(f, False) for f in prox) + '</ul>' if prox else '<p class="n">Sin funciones anunciadas por ahora.</p>')
    if pas:
        cuerpo += '<h2>Ya pasaron por acá</h2><ul>' + ''.join(item(f, False) for f in pas[:60]) + '</ul>'
    desc = ('Cine gratis en ' + s.get('n', '') + ': ' + (str(len(prox)) + ' funciones anunciadas' if prox else 'programación') +
            ', horarios y cómo es la entrada.')
    urls.append(pagina('/sedes/' + k + '/', s.get('n', '') + ' · Cine gratis · CINE GRATIS', desc, cuerpo))

lista = ''.join('<li><a href="/sedes/' + E(k) + '/">' + E(S[k].get('n')) + '</a><br><small>' +
                E(', '.join(x for x in [S[k].get('d'), S[k].get('b')] if x)) + ' · ' +
                (str(sum(1 for f in PROX if f['sede'] == k)) + ' funciones anunciadas' if any(f['sede'] == k for f in PROX) else (S[k].get('temporada') or 'sin funciones anunciadas por ahora')) +
                '</small></li>' for k in ks)
urls.append(pagina('/sedes/', 'Sedes con cine gratis en Buenos Aires · CINE GRATIS',
                   'Las salas, centros culturales, museos y bibliotecas con funciones de cine gratis en CABA y el conurbano.',
                   '<h1>Las salas</h1><p class="n">Dónde hay cine gratis en Buenos Aires y el conurbano.</p><ul>' + lista + '</ul>'))

# Archivo de funciones pasadas, por mes
meses, cuerpo = [], ''
for f in PAS:
    m = f['fecha'][:7]
    if m not in meses:
        meses.append(m)
for m in meses:
    y, mm = m.split('-')
    cuerpo += '<h2>' + MN[int(mm) - 1].capitalize() + ' de ' + y + '</h2><ul>' + ''.join(item(f) for f in PAS if f['fecha'][:7] == m) + '</ul>'
urls.append(pagina('/archivo/', 'Archivo de cine gratis en Buenos Aires · CINE GRATIS',
                   'Todas las funciones de cine gratis que pasaron por la agenda: películas, directores, salas y fechas.',
                   '<h1>Archivo</h1><p class="n">' + str(len(PAS)) + ' funciones gratis que ya pasaron por la agenda.</p>' + (cuerpo or '<p class="n">Todavía no hay funciones pasadas.</p>')))

with open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8') as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
             ''.join('  <url><loc>' + E(u) + '</loc><lastmod>' + hoy + '</lastmod></url>\n' for u in urls) + '</urlset>\n')
print('Páginas para buscadores:', len(urls))

# Portada: la cartelera de los próximos días escrita en el HTML, y los
# eventos en formato de datos estructurados (schema.org) para Google.
if os.environ.get('CF_PAGES') or '--prerender' in sys.argv:
    ip = os.path.join(PUB, 'index.html')
    doc = open(ip, encoding='utf-8').read()
    dias = []
    for f in PROX:
        if f['fecha'] not in dias:
            dias.append(f['fecha'])
    dias = dias[:7]
    pre = ('<main class="wrap col"><section class="hero"><h1 class="count">Cine gratis en Buenos Aires</h1>'
           '<p class="sub">Las próximas funciones gratis de CABA y el conurbano, día por día.</p></section>')
    for d in dias:
        dd = datetime.datetime.strptime(d, '%Y-%m-%d')
        pre += ('<h2 class="rollo">' + E((DN[dd.weekday()] + ' ' + str(dd.day) + ' de ' + MN[dd.month - 1]).capitalize()) + '</h2><ul>' +
                ''.join(item(f) for f in PROX if f['fecha'] == d) + '</ul>').replace('<ul>', '<ul style="list-style:none;padding:0">')
    pre += '<p><a href="/sedes/">Sedes</a> · <a href="/archivo/">Archivo</a> · <a href="/#calendario">Calendario</a></p></main>'
    eventos = []
    for f in PROX[:60]:
        s = S.get(f['sede'], {})
        ev = {'@type': 'ScreeningEvent', 'name': f['titulo'],
              'startDate': f['fecha'] + ('T' + f['hora'] + ':00-03:00' if f.get('hora') else ''),
              'eventStatus': 'https://schema.org/EventCancelled' if f.get('suspendida') else 'https://schema.org/EventScheduled',
              'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
              'isAccessibleForFree': True, 'url': BASE + '/f/' + f['id'] + '/',
              'location': {'@type': 'Place', 'name': s.get('n', ''),
                           'address': {'@type': 'PostalAddress', 'streetAddress': s.get('d', ''),
                                       'addressLocality': 'Ciudad Autónoma de Buenos Aires' if s.get('z') == 'CABA' else (s.get('b') or ''),
                                       'addressRegion': 'Ciudad Autónoma de Buenos Aires' if s.get('z') == 'CABA' else 'Provincia de Buenos Aires',
                                       'addressCountry': 'AR'}},
              'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'ARS', 'availability': 'https://schema.org/InStock',
                         'url': BASE + '/f/' + f['id'] + '/'},
              'organizer': {'@type': 'Organization', 'name': s.get('n', ''), 'url': s.get('u') or BASE}}
        if f.get('sinopsis'):
            ev['description'] = f['sinopsis']
        foto = str(f.get('foto') or '')
        if foto.startswith('https://') or foto.startswith('/img/'):
            ev['image'] = foto if foto.startswith('https://') else BASE + foto
        if f.get('director'):
            ev['workPresented'] = {'@type': 'Movie', 'name': f['titulo'], 'director': {'@type': 'Person', 'name': f['director']}}
        eventos.append(ev)
    ld = '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@graph': eventos}, ensure_ascii=False).replace('</', '<\\/') + '</script>'
    import re as _re
    doc = _re.sub(r'<!--PRE-->.*?<!--/PRE-->', lambda m: '<!--PRE-->' + pre + '<!--/PRE-->', doc, count=1, flags=_re.S)
    doc = doc.replace('<!--LD-->', ld, 1)
    with open(ip, 'w', encoding='utf-8') as fh:
        fh.write(doc)
    print('Portada armada con', sum(1 for f in PROX if f['fecha'] in dias), 'funciones de', len(dias), 'días')

# El Impuntual: la cola de tuits de los próximos días para /impuntual/.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import impuntual
    impuntual.escribir_cola()
except Exception as e:   # el bot nunca frena la publicación del sitio
    print('El Impuntual: no se pudo armar la cola:', e)
