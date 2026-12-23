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


# Cada película tiene su página: /pelicula/SLUG/. El slug sale del título; si
# dos películas distintas comparten título, se le suma el director.
def _slugl(t):
    import re, unicodedata
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70].strip('-') or 'pelicula'


_DIRS = {}
for _f in F:
    _DIRS.setdefault(_slugl(_f['titulo']), set()).add(_slugl(_f.get('director')) if _f.get('director') else '')


def pslug(f):
    k = _slugl(f['titulo'])
    if len(_DIRS.get(k, ())) > 1 and f.get('director'):
        k += '-' + _slugl(f['director'])[:30]
    return k


def purl(f):
    return 'https://cinegratis.com.ar/pelicula/' + pslug(f) + '/'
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
import html, shutil, urllib.parse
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
            '<link rel="canonical" href="' + e(purl(f)) + '">'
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
    return ('<li><a href="/pelicula/' + E(pslug(f)) + '/">' + E(f['titulo']) + '</a><br><small>' + E(cuando(f)) +
            (' · ' + E(sub) if sub else '') + '</small></li>')


CSS = ('body{margin:0;background:#f6f2ea;color:#1b1a18;font:16px/1.55 "Space Grotesk",system-ui,sans-serif}'
       'main{max-width:720px;margin:0 auto;padding:24px 20px 60px}a{color:inherit}'
       'h1{font:300 clamp(34px,8vw,52px)/1.05 Fraunces,serif;margin:28px 0 8px}'
       'h2{font:400 22px/1.2 Fraunces,serif;margin:32px 0 8px;padding-top:12px;border-top:1px solid #e1dbce}'
       'ul{list-style:none;padding:0;margin:0}li{padding:10px 0;border-bottom:1px solid #e1dbce}'
       'li a{font:400 19px/1.25 Fraunces,serif;text-decoration:none}small,.n{color:#655f54}'
       '.logo{font:22px/1 Fraunces,serif;text-decoration:none}.aviso{border:1px solid currentColor;padding:12px 14px;margin:16px 0}'
       '.kicker{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#655f54;margin:28px 0 0}.kicker+h1{margin-top:6px}'
       'figure{margin:20px 0}figure img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;background:#ebe5d8}'
       'figcaption{font-size:12px;color:#655f54;margin-top:4px}.sinopsis{font:italic 18px/1.5 Fraunces,serif}'
       'li small a{font:inherit;text-decoration:underline}.ciclo,.ciclo a{font:400 19px/1.25 Fraunces,serif}li b{font-weight:500}.fin{opacity:.55}.boton{display:inline-block;border:1px solid currentColor;padding:8px 14px;text-decoration:none;margin:12px 8px 0 0}')


def foto_abs(f):
    foto = str(f.get('foto') or '')
    return foto if foto.startswith('https://') else (BASE + foto) if foto.startswith('/img/') else ''


def ld_json(obj):
    return ('<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>')


def place_ld(s):
    return {'@type': 'Place', 'name': s.get('n', ''),
            'address': {'@type': 'PostalAddress', 'streetAddress': s.get('d', ''),
                        'addressLocality': 'Ciudad Autónoma de Buenos Aires' if s.get('z') == 'CABA' else (s.get('b') or ''),
                        'addressRegion': 'Ciudad Autónoma de Buenos Aires' if s.get('z') == 'CABA' else 'Provincia de Buenos Aires',
                        'addressCountry': 'AR'}}


def evento(f, url):
    s = S.get(f['sede'], {})
    ev = {'@type': 'ScreeningEvent', 'name': f['titulo'],
          'startDate': f['fecha'] + ('T' + f['hora'] + ':00-03:00' if f.get('hora') else ''),
          'eventStatus': 'https://schema.org/EventCancelled' if f.get('suspendida') else 'https://schema.org/EventScheduled',
          'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'isAccessibleForFree': True, 'url': url, 'location': place_ld(s),
          'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'ARS', 'availability': 'https://schema.org/InStock', 'url': url},
          'organizer': {'@type': 'Organization', 'name': s.get('n', ''), 'url': s.get('u') or BASE}}
    if f.get('hora') and f.get('duracion'):
        try:
            h, m = map(int, f['hora'].split(':'))
            fin = datetime.datetime.strptime(f['fecha'], '%Y-%m-%d').replace(hour=h, minute=m) + datetime.timedelta(minutes=int(f['duracion']))
            ev['endDate'] = fin.strftime('%Y-%m-%dT%H:%M:00-03:00')
        except (ValueError, TypeError):
            pass
    if f.get('sinopsis'):
        ev['description'] = f['sinopsis']
    if foto_abs(f):
        ev['image'] = foto_abs(f)
    if f.get('director'):
        ev['workPresented'] = {'@type': 'Movie', 'name': f['titulo'], 'director': {'@type': 'Person', 'name': f['director']}}
    return ev


# Medición de visitas (Cloudflare Web Analytics), la misma que usa la portada
BEACON = ('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
          'data-cf-beacon=\'{"token": "50fcdabb482b44cfa82e944b955fbfc1"}\'></script>')


def pagina(ruta, titulo, desc, cuerpo, img=None, head=''):
    url = BASE + ruta
    doc = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
           '<title>' + E(titulo) + '</title><meta name="description" content="' + E(desc) + '">'
           '<link rel="canonical" href="' + E(url) + '"><meta property="og:title" content="' + E(titulo) + '">'
           '<meta property="og:description" content="' + E(desc) + '"><meta property="og:image" content="' + E(img or BASE + '/og.png') + '">'
           '<meta property="og:url" content="' + E(url) + '"><meta property="og:site_name" content="CINE GRATIS"><meta property="og:locale" content="es_AR">'
           '<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#f6f2ea">'
           '<link rel="icon" href="/favicon.svg" type="image/svg+xml">' + head +
           '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
           '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,400;1,9..144,400&family=Space+Grotesk:wght@400;500&display=swap" rel="stylesheet">'
           '<style>' + CSS + '</style></head><body><main><a class="logo" href="/"><i>cine</i> <b>gratis</b></a>' + cuerpo +
           '<p class="n" style="margin-top:40px"><a href="/">Ver la agenda de hoy</a> · <a href="/aire-libre/">Al aire libre</a> · <a href="/sedes/">Sedes</a> · <a href="/directores/">Directores</a> · <a href="/archivo/">Archivo</a></p>'
           '</main><script src="/suscribir.js" defer></script>' + BEACON + '</body></html>\n')
    carpeta = os.path.join(PUB, ruta.strip('/'))
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(doc)
    return url


for carpeta in ('sedes', 'archivo', 'pelicula', 'aire-libre', 'director', 'directores'):
    shutil.rmtree(os.path.join(PUB, carpeta), ignore_errors=True)
urls = [BASE + '/']

def titulo_sede(s):
    """Título para buscadores: como se busca la sala + cartelera, en ~65 caracteres."""
    nm = s.get('seo') or ('Cine gratis en ' + s.get('n', ''))
    op = [nm + ': cartelera y entradas gratis · CINE GRATIS', nm + ': cartelera gratis · CINE GRATIS',
          nm + ': cartelera y entradas gratis', nm + ': cartelera gratis']
    return next((x for x in op if len(x) <= 65), op[-1])


# Una página por sede
ks = sorted(S, key=lambda k: S[k].get('n', ''))
for k in ks:
    s = S[k]
    prox = [f for f in PROX if f['sede'] == k]
    pas = [f for f in PAS if f['sede'] == k]
    lugar = ', '.join(x for x in [s.get('d'), s.get('b')] if x)
    mapa = 'https://www.google.com/maps/search/?api=1&query=' + urllib.parse.quote(s.get('n', '') + ', ' + s.get('d', '') + ', Buenos Aires')
    cuerpo = ('<p class="kicker">Cine gratis en Buenos Aires</p><h1>' + E(s.get('n')) + '</h1><p class="n">' + E(lugar) + (' · Conurbano' if s.get('z') == 'Conurbano' else '') +
              ' · <a href="' + E(mapa) + '" rel="noopener">Cómo llegar</a></p>' +
              ('<p class="sinopsis">' + E(s['texto']) + '</p>' if s.get('texto') else '') +
              '<p><b>Cómo se entra:</b> ' + E(s.get('e')) + '</p>' + ('<p><a href="' + E(s['u']) + '" rel="noopener">Web de la sede</a></p>' if str(s.get('u') or '').startswith('https://') else ''))
    if not prox and s.get('temporada'):
        cuerpo += '<p class="aviso">' + E(s['temporada']) + '</p>'
    cuerpo += '<h2>Próximas funciones gratis</h2>' + ('<ul>' + ''.join(item(f, False) for f in prox) + '</ul>' if prox else '<p class="n">Sin funciones anunciadas por ahora.</p>')
    if pas:
        cuerpo += '<h2>Ya pasaron por acá</h2><ul>' + ''.join(item(f, False) for f in pas[:60]) + '</ul>'
    desc = ('Cartelera de cine gratis en ' + s.get('n', '') + ': ' + (str(len(prox)) + ' funciones anunciadas' if prox else 'programación') +
            ', horarios y cómo es la entrada.')
    sitio = dict(place_ld(s), **{'@context': 'https://schema.org', 'url': BASE + '/sedes/' + k + '/', 'hasMap': mapa})
    if str(s.get('u') or '').startswith('https://'):
        sitio['sameAs'] = s['u']
    urls.append(pagina('/sedes/' + k + '/', titulo_sede(s), desc, cuerpo,
                       head=ld_json(sitio)))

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

# Directores: cada nombre de "director" (separando "A y B", "A, B") con al
# menos dos películas distintas en la agenda tiene su página /director/SLUG/.
import re as _re2


def nombres_dir(d):
    d = (d or '').strip()
    if not d or d.lower().startswith('varios'):
        return []
    return [x.strip() for x in _re2.split(r'\s*(?:,|\s+y\s+|\s+e\s+|/|&)\s*', d) if x.strip()]


_pd = {}
for f in TODAS:
    for nm in nombres_dir(f.get('director')):
        _pd.setdefault(nm, set()).add(pslug(f))
DIRS = {nm: _slugl(nm) for nm, ps in _pd.items() if len(ps) >= 2}


def dir_html(d):
    """Nombres de dirección con enlace a su página, si la tienen."""
    t = E(d)
    for nm in sorted(DIRS, key=len, reverse=True):
        if nm in (d or ''):
            t = t.replace(E(nm), '<a href="/director/' + DIRS[nm] + '/">' + E(nm) + '</a>', 1)
    return t


# Una página por película: todas sus funciones gratis, sinopsis, foto y datos
# estructurados. Quedan publicadas aunque ya hayan pasado (archivo).
PELIS = {}
for f in TODAS:
    PELIS.setdefault(pslug(f), []).append(f)

# Las funciones que ya pasaron se tachan en el navegador, porque el sitio
# solo se vuelve a armar cuando cambia la cartelera.
JS_PASADAS = ('<script>(function(){var d=new Date(Date.now()-108e5).toISOString().slice(0,10),q=document.querySelectorAll("[data-fecha]"),v=0;'
              'q.forEach(function(e){if(e.dataset.fecha<d){e.classList.add("fin");e.querySelector("b").insertAdjacentText("afterbegin","Ya pasó · ")}else v++});'
              'var x=document.getElementById("sinprox");if(x&&q.length&&!v)x.hidden=false})()</script>')


def linea_funcion(f, extra_peli):
    s = S.get(f['sede'], {})
    partes = ['<a href="/sedes/' + E(f['sede']) + '/">' + E(s.get('n')) + '</a>', E(s.get('d')), E(ENT.get(f['entrada'], 'Gratis'))]
    if f.get('extra') and f['extra'] != extra_peli:
        partes.append(E(f['extra']))
    if f.get('ciclo'):
        partes.append('Ciclo ' + E(f['ciclo']))
    return (('<b>Suspendida · </b>' if f.get('suspendida') else '') + '<b>' + E(cuando(f)) + '</b><br><small>' + ' · '.join(p for p in partes if p) + '</small>')



def corto(t, director, cola):
    """Título para buscadores: la versión más completa que entre en ~65 caracteres."""
    op = [t + ', de ' + director + ' · ' + cola + ' · CINE GRATIS', t + ' · ' + cola + ' · CINE GRATIS',
          t + ', de ' + director + ' · ' + cola, t + ' · ' + cola, t + ' · CINE GRATIS'] if director else \
         [t + ' · ' + cola + ' · CINE GRATIS', t + ' · ' + cola, t + ' · CINE GRATIS']
    return next((x for x in op if len(x) <= 65), op[-1])


for k, fs in PELIS.items():
    prox = [f for f in fs if f['fecha'] >= hoy]
    pas = [f for f in fs if f['fecha'] < hoy][::-1]
    base = (prox or fs)[0]
    con_foto = next((f for f in prox + pas if foto_abs(f)), None)
    sinopsis = next((f['sinopsis'] for f in prox + pas if f.get('sinopsis')), '')
    trailer = next((f['trailer'] for f in prox + pas if str(f.get('trailer') or '').startswith('https://')), '')
    extra = base.get('extra') or ''
    director = base.get('director') or ''
    sedes_p = []
    for f in prox or fs:
        if f['sede'] not in sedes_p:
            sedes_p.append(f['sede'])
    donde = S.get(sedes_p[0], {}).get('n', '') if len(sedes_p) == 1 else 'Buenos Aires'

    cuerpo = ('<p class="kicker">Cine gratis · ' + E(donde) + '</p><h1>' + E(base['titulo']) + '</h1>' +
              '<p class="n">' + ' · '.join(x for x in [director and 'de ' + dir_html(director), E(extra)] if x) + '</p>')
    if con_foto:
        cuerpo += ('<figure><img src="' + E(foto_abs(con_foto)) + '" alt="' + E(base['titulo'] + (', de ' + director if director else '')) +
                   '" loading="eager" width="1200" height="675">' +
                   ('<figcaption>Imagen: ' + E(con_foto['credito_foto']) + '</figcaption>' if con_foto.get('credito_foto') else '') + '</figure>')
    if sinopsis:
        cuerpo += '<p class="sinopsis">' + E(sinopsis) + '</p>'
    if trailer:
        cuerpo += '<p><a href="' + E(trailer) + '" rel="noopener">Ver el tráiler</a></p>'

    if prox:
        cuerpo += ('<h2>Funciones gratis</h2><ul>' + ''.join('<li data-fecha="' + E(f['fecha']) + '">' + linea_funcion(f, extra) + '</li>' for f in prox) + '</ul>'
                   '<p id="sinprox" class="aviso" hidden>Por ahora no hay más funciones gratis anunciadas. Mirá <a href="/">la agenda de hoy</a>.</p>')
        cuerpo += ''.join('<p><b>Cómo se entra a ' + E(S[k2].get('n')) + ':</b> ' + E(S[k2].get('e')) + '</p>' for k2 in sedes_p if S.get(k2, {}).get('e'))
        cuerpo += ('<p><a class="boton" href="/#f-' + E(prox[0]['id']) + '">Agendar, compartir o avisarme</a></p>'
                   '<p class="n">Antes de ir, confirmá con la sede: los horarios pueden cambiar.</p>')
    else:
        cuerpo += ('<p class="aviso">Por ahora no tiene funciones gratis anunciadas. Si vuelve a pasar, aparece en '
                   '<a href="/">la agenda</a>.</p>')
    if pas:
        cuerpo += '<h2>Ya pasó por CINE GRATIS</h2><ul>' + ''.join('<li>' + linea_funcion(f, extra) + '</li>' for f in pas[:30]) + '</ul>'

    # Más cine gratis en las mismas salas, para seguir recorriendo
    otras, vistas = [], {k}
    for f in PROX:
        if f['sede'] in sedes_p and pslug(f) not in vistas:
            vistas.add(pslug(f))
            otras.append(f)
    if otras:
        cuerpo += ('<h2>Más cine gratis en ' + E(donde if len(sedes_p) == 1 else 'estas salas') + '</h2><ul>' +
                   ''.join(item(f, len(sedes_p) > 1) for f in otras[:6]) + '</ul>')
    if prox:
        cuerpo += JS_PASADAS

    url = BASE + '/pelicula/' + k + '/'
    grafo = [evento(f, url) for f in prox[:30]]
    peli = {'@type': 'Movie', 'name': base['titulo'], 'url': url}
    if director:
        peli['director'] = {'@type': 'Person', 'name': director}
    if sinopsis:
        peli['description'] = sinopsis
    if con_foto:
        peli['image'] = foto_abs(con_foto)
    grafo.insert(0, peli)

    if prox:
        p0 = prox[0]
        titulo = corto(base['titulo'], director, 'gratis en ' + donde)
        desc = ('Función gratis de ' + base['titulo'] + (' (' + director + ')' if director else '') + ' el ' + (lambda c: c[0].lower() + c[1:])(cuando(p0).replace(' · ', ' a las ')) +
                ' en ' + S.get(p0['sede'], {}).get('n', '') + '. ' + ENT.get(p0['entrada'], 'Gratis') + '.' +
                (' Y ' + str(len(prox) - 1) + (' función más.' if len(prox) == 2 else ' funciones más.') if len(prox) > 1 else '') +
                ' Horarios, cómo entrar y sinopsis.')
    else:
        titulo = corto(base['titulo'], director, 'cine gratis en Buenos Aires')
        desc = (base['titulo'] + (' (' + director + ')' if director else '') + ' pasó por la agenda de CINE GRATIS en ' + donde +
                '. Mirá las funciones de cine gratis de hoy en Buenos Aires.')
    urls.append(pagina('/pelicula/' + k + '/', titulo, desc, cuerpo, img=foto_abs(con_foto) if con_foto else None,
                       head=ld_json({'@context': 'https://schema.org', '@graph': grafo})))
print('Páginas de películas:', len(PELIS))

# Páginas de directores y su índice
for nm, sl in sorted(DIRS.items()):
    fs = [f for f in TODAS if nm in nombres_dir(f.get('director'))]
    prox = [f for f in fs if f['fecha'] >= hoy]
    pelis, vistas = [], set()
    for f in sorted(fs, key=lambda x: x['fecha'], reverse=True):
        if pslug(f) not in vistas:
            vistas.add(pslug(f))
            pelis.append(f)
    con_foto = next((f for f in prox + pelis if foto_abs(f)), None)
    titulos = [f['titulo'] for f in pelis]
    cuerpo = ('<p class="kicker">Cine gratis en Buenos Aires · dirección</p><h1>' + E(nm) + '</h1>'
              '<p class="sinopsis">' + E(str(len(pelis)) + ' películas de ' + nm + (' pasaron o van a pasar' if prox else ' ya pasaron') + ' gratis por las salas de Buenos Aires.') + '</p>')
    if con_foto:
        cuerpo += ('<figure><img src="' + E(foto_abs(con_foto)) + '" alt="' + E(con_foto['titulo'] + ', de ' + nm) +
                   '" width="1200" height="675">' + ('<figcaption>' + E(con_foto['titulo']) + (' · Imagen: ' + E(con_foto['credito_foto']) if con_foto.get('credito_foto') else '') +
                   '</figcaption>' if True else '') + '</figure>')
    cuerpo += '<h2>Próximas funciones gratis</h2>'
    if prox:
        cuerpo += '<ul>' + ''.join(item(f).replace('<li>', '<li data-fecha="' + E(f['fecha']) + '">', 1).replace('<small>', '<b></b><small>', 1) for f in prox) + '</ul>'
    else:
        cuerpo += '<p class="aviso">Por ahora no hay funciones anunciadas.</p>'
    cuerpo += ('<p><a class="boton" href="/#avisos">Avisame cuando vuelva ' + E(nm) + '</a></p>'
               '<h2>Sus películas en CINE GRATIS</h2><ul>' +
               ''.join('<li><a href="/pelicula/' + E(pslug(f)) + '/">' + E(f['titulo']) + '</a><br><small>' +
                       E(' · '.join(x for x in [f.get('extra'), S.get(f['sede'], {}).get('n')] if x)) + '</small></li>' for f in pelis) + '</ul>')
    if prox:
        cuerpo += JS_PASADAS.replace('e.querySelector("b")', '(e.querySelector("b")||e)')
    url = BASE + '/director/' + sl + '/'
    ld = {'@context': 'https://schema.org', '@type': 'Person', 'name': nm, 'url': url,
          'subjectOf': [{'@type': 'Movie', 'name': f['titulo'], 'url': purl(f)} for f in pelis]}
    titulo = nm + ': películas gratis en Buenos Aires · CINE GRATIS'
    if len(titulo) > 65:
        titulo = nm + ': cine gratis en Buenos Aires'
    desc = ('Funciones gratis de películas de ' + nm + ' en Buenos Aires: ' + ', '.join(titulos[:4]) + ('… ' if len(titulos) > 4 else '. ') +
            'Fechas, salas y cómo entrar.')
    urls.append(pagina('/director/' + sl + '/', titulo, desc, cuerpo, img=foto_abs(con_foto) if con_foto else None, head=ld_json(ld)))

if DIRS:
    lista = ''
    for nm, sl in sorted(DIRS.items(), key=lambda x: x[0].split()[-1]):
        n_p = len(_pd[nm])
        n_x = len({pslug(f) for f in PROX if nm in nombres_dir(f.get('director'))})
        lista += ('<li><a href="/director/' + sl + '/">' + E(nm) + '</a><br><small>' + str(n_p) + ' películas' +
                  (' · ' + str(n_x) + ' con funciones anunciadas' if n_x else '') + '</small></li>')
    urls.append(pagina('/directores/', 'Directores con cine gratis en Buenos Aires · CINE GRATIS',
                       'Los directores y directoras con más películas en la agenda de cine gratis de Buenos Aires: Herzog, Bergman, Solanas y más.'.replace('Herzog, Bergman, Solanas', ', '.join(list(DIRS)[:3])),
                       '<h1>Directores</h1><p class="n">Quienes ya tuvieron dos o más películas gratis en la agenda.</p><ul>' + lista + '</ul>'))
print('Páginas de directores:', len(DIRS))

# Cine al aire libre: las funciones marcadas "aire_libre" y las de sedes al
# aire libre, más la lista de ciclos de la temporada (public/data/aire-libre.json).
try:
    AL = json.load(open(os.path.join(PUB, 'data', 'aire-libre.json'), encoding='utf-8'))
except (OSError, ValueError):
    AL = {}


def es_aire(f):
    return bool(f.get('aire_libre') or S.get(f['sede'], {}).get('aire_libre'))


_m, _y = int(hoy[5:7]), int(hoy[:4])
temporada = ('verano ' + str(_y + 1)) if _m >= 10 else ('verano ' + str(_y)) if _m <= 3 else ''
al_prox = [f for f in PROX if es_aire(f)]
al_pas = [f for f in PAS if es_aire(f)]
cuerpo = ('<p class="kicker">Cine gratis en Buenos Aires' + (' · ' + E(temporada) if temporada else '') + '</p>'
          '<h1>Cine al aire libre gratis</h1>' + ('<p class="sinopsis">' + E(AL['intro']) + '</p>' if AL.get('intro') else ''))
cuerpo += '<h2>Próximas funciones al aire libre</h2>'
if al_prox:
    cuerpo += '<ul>' + ''.join(item(f).replace('<li>', '<li data-fecha="' + E(f['fecha']) + '">', 1).replace('<small>', '<b></b><small>', 1) for f in al_prox) + '</ul>'
else:
    cuerpo += ('<p class="aviso">Por ahora no hay funciones al aire libre anunciadas. Los ciclos de verano suelen anunciarse '
               'en enero: los sumamos apenas salen. Mientras tanto, mirá <a href="/">la agenda de hoy</a>.</p>')
ciclos = [c for c in AL.get('ciclos', []) if c.get('nombre') and c.get('estado') != 'terminado']
if ciclos:
    cuerpo += '<h2>Los ciclos de la temporada</h2><ul>'
    for c in ciclos:
        nombre = E(c['nombre'])
        if c.get('sede') in S:
            nombre = '<a href="/sedes/' + E(c['sede']) + '/">' + nombre + '</a>'
        partes = [E(c.get('lugar')), E(c.get('cuando'))]
        if str(c.get('link') or '').startswith('https://'):
            partes.append('<a href="' + E(c['link']) + '" rel="noopener">Fuente</a>')
        cuerpo += ('<li><b class="ciclo">' + nombre + '</b>' + (' · <i>' + E(c['estado']) + '</i>' if c.get('estado') else '') +
                   '<br><small>' + ' · '.join(x for x in partes if x) + '</small></li>')
    cuerpo += '</ul>'
if AL.get('consejos'):
    cuerpo += '<h2>Antes de ir</h2><p>' + E(AL['consejos']) + '</p>'
if al_pas:
    cuerpo += '<h2>Ya pasaron al aire libre</h2><ul>' + ''.join(item(f) for f in al_pas[:30]) + '</ul>'
cuerpo += ('<p class="n">¿Organizás funciones gratis al aire libre? <a href="/#sumar">Sumá tu función</a>.</p>' + (JS_PASADAS.replace('e.querySelector("b")', '(e.querySelector("b")||e)') if al_prox else ''))
grafo = [evento(f, purl(f)) for f in al_prox[:40]]
urls.append(pagina('/aire-libre/', 'Cine al aire libre gratis en Buenos Aires' + (' · ' + temporada if temporada else '') + ' · CINE GRATIS',
                   'Todas las funciones de cine gratis al aire libre en CABA y el conurbano: patios, plazas y parques, '
                   'con día, hora y cómo se entra. Los ciclos de ' + (temporada or 'cada temporada') + ', apenas se anuncian.',
                   cuerpo, head=ld_json({'@context': 'https://schema.org', '@graph': grafo}) if grafo else ''))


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
    pre += '<p><a href="/aire-libre/">Cine al aire libre</a> · <a href="/sedes/">Sedes</a> · <a href="/archivo/">Archivo</a> · <a href="/#calendario">Calendario</a></p></main>'
    eventos = [evento(f, purl(f)) for f in PROX[:60]]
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
