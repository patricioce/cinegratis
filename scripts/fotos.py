"""Completa foto y tráiler de cada función.

Lo corren dos lugares:
- Cloudflare Pages, antes de build.py, en cada publicación.
- La acción de GitHub "Fotos" (.github/workflows/fotos.yml), que además
  guarda en el repositorio lo que encontró (con --guardar). Así cada
  publicación solo busca las funciones nuevas y el build no se alarga.

Necesita la variable TMDB_TOKEN (el "token de lectura de la API" de
themoviedb.org) o TMDB_API_KEY. Sin ella igual usa la memoria de fotos y
las imágenes de las páginas de las sedes.

Orden de búsqueda para cada función sin foto:
0. Las fotos cargadas a mano en el panel, sección "Fotos pendientes"
   (public/data/fotos-pendientes.json): subidas a public/img o con link.
1. La memoria de fotos (scripts/fotos-cache.json): lo que ya se encontró antes.
2. TMDB, con reglas estrictas para no poner la foto de otra película.
3. La imagen que publicó la propia página del evento (og:image), solo si esa
   página es de esa función y no un listado general.
Nunca pisa una foto o un tráiler cargados a mano. Si no encuentra nada, la
función queda sin foto y aparece en la lista de pendientes.
"""
import datetime, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'public', 'data', 'funciones.json')
CACHE = os.path.join(ROOT, 'scripts', 'fotos-cache.json')
PEND = os.path.join(ROOT, 'public', 'data', 'fotos-pendientes.json')
SEDES = os.path.join(ROOT, 'public', 'data', 'sedes.json')
TOKEN = os.environ.get('TMDB_TOKEN', '').strip()
KEY = os.environ.get('TMDB_API_KEY', '').strip()
IMG = 'https://image.tmdb.org/t/p/'
GUARDAR = '--guardar' in sys.argv
PRESUPUESTO = 8 * 60          # segundos máximos buscando, para no trabar el build
REINTENTO_DIAS = 14           # cada cuánto se vuelve a buscar lo que no se encontró
HOY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()
NO_PELICULA = re.compile(r'^(programa de cortos|cortos|funci[oó]n del d[ií]a|festivalito|sesi[oó]n|muestra de)', re.I)
UA = 'Mozilla/5.0 (compatible; cinegratis.com.ar; +https://cinegratis.com.ar)'
T0 = time.time()


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def year_of(f):
    m = re.search(r'\b(19|20)\d{2}\b', f.get('extra') or '')
    return m.group(0) if m else ''


def clave(f):
    return '|'.join((norm(f['titulo']), norm(f.get('director')), year_of(f)))


def tiempo():
    return time.time() - T0 < PRESUPUESTO


# --- TMDB -------------------------------------------------------------------

def get(path, **params):
    if KEY:
        params['api_key'] = KEY
    url = 'https://api.themoviedb.org/3' + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'accept': 'application/json'})
    if TOKEN:
        req.add_header('Authorization', 'Bearer ' + TOKEN)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def directors(mid):
    c = get('/movie/%d/credits' % mid)
    return {norm(p['name']) for p in c.get('crew', []) if p.get('job') == 'Director'}


def trailer(mid):
    for lang in ('es-AR', 'es-ES', 'es', 'en-US'):
        v = get('/movie/%d/videos' % mid, language=lang).get('results', [])
        v = [x for x in v if x.get('site') == 'YouTube' and x.get('type') == 'Trailer']
        v.sort(key=lambda x: (not x.get('official'), x.get('published_at', '')))
        if v:
            return 'https://www.youtube.com/watch?v=' + v[0]['key']
    return ''


def titulos_posibles(t):
    """El título tal cual y, si tiene subtítulo, solo la primera parte."""
    out = [t]
    corto = re.split(r'\s*[:–—]\s*|\s+-\s+', t)[0].strip()
    if corto and corto != t and len(corto) > 3:
        out.append(corto)
    return out


def match_tmdb(f):
    if not (TOKEN or KEY) or NO_PELICULA.search(f['titulo']):
        return None
    year = year_of(f)
    dirs = {norm(d) for d in re.split(r',| y | e |&', f.get('director') or '') if d.strip()} - {'varios', 'varias'}
    vistos = set()
    for titulo in titulos_posibles(f['titulo']):
        for lang in ('es-AR', 'en-US'):
            params = dict(query=titulo, language=lang, include_adult='false')
            res = get('/search/movie', **params).get('results', [])
            if year:
                res.sort(key=lambda r: (r.get('release_date', '')[:4] != year))
            exactos = []
            for r in res[:6]:
                if r['id'] in vistos:
                    continue
                vistos.add(r['id'])
                if dirs and dirs & directors(r['id']):
                    return r
                same = norm(titulo) in (norm(r.get('title')), norm(r.get('original_title')))
                if same and (not year or r.get('release_date', '')[:4] == year):
                    exactos.append(r)
            # Sin director conocido: solo si hay una única coincidencia exacta.
            if not dirs and len(exactos) == 1:
                return exactos[0]
    return None


def desde_tmdb(f):
    r = match_tmdb(f)
    if not r:
        return None
    foto = (IMG + 'w780' + r['backdrop_path']) if r.get('backdrop_path') else \
           (IMG + 'w500' + r['poster_path']) if r.get('poster_path') else ''
    return {'foto': foto, 'credito': 'TMDB' if foto else '', 'trailer': trailer(r['id'])}


# --- Imagen de la página del evento -----------------------------------------

OG = re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\'][^>]*>', re.I)
CONTENT = re.compile(r'content=["\']([^"\']+)["\']', re.I)


def og_image(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=12) as r:
        page = r.read(400_000).decode('utf-8', 'ignore')
    for tag in OG.findall(page):
        m = CONTENT.search(tag)
        if m:
            img = urllib.parse.urljoin(url, html.unescape(m.group(1)).strip())
            if img.startswith('https://') and not re.search(r'logo|favicon|default|placeholder|\.svg(\?|$)', img, re.I):
                return img
    return ''


def desde_fuente(f, fuentes_compartidas, imagenes_vistas):
    url = (f.get('fuente') or '').strip()
    if not url.startswith('http') or url in fuentes_compartidas:
        return None  # una página que lista varias películas no tiene la foto de esta
    img = og_image(url)
    if not img or imagenes_vistas.get(img, f['titulo']) != f['titulo']:
        return None  # la misma imagen para películas distintas: es genérica
    imagenes_vistas[img] = f['titulo']
    return {'foto': img, 'credito': urllib.parse.urlparse(url).netloc.replace('www.', ''), 'trailer': ''}


# --- Principal --------------------------------------------------------------

def main():
    try:
        sitio = json.load(open(os.path.join(ROOT, 'public', 'data', 'sitio.json'), encoding='utf-8'))
        if not sitio.get('automatico', {}).get('fotos_tmdb', True):
            print('fotos.py: las fotos automáticas están apagadas en el panel.')
            return
    except (OSError, ValueError):
        pass
    F = json.load(open(PATH, encoding='utf-8'))
    try:
        cache = json.load(open(CACHE, encoding='utf-8'))
    except (OSError, ValueError):
        cache = {}

    # Páginas que sirven de fuente a películas distintas: son listados.
    por_fuente = {}
    for f in F:
        por_fuente.setdefault((f.get('fuente') or '').strip(), set()).add(norm(f['titulo']))
    compartidas = {u for u, t in por_fuente.items() if len(t) > 1}
    imagenes = {}
    for f in F:  # una foto ya usada por otra película no sirve para esta
        if f.get('foto'):
            imagenes.setdefault(f['foto'], f['titulo'])

    # 0. Fotos cargadas a mano en "Fotos pendientes".
    try:
        pend_in = json.load(open(PEND, encoding='utf-8'))
    except (OSError, ValueError):
        pend_in = []
    por_id = {f.get('id'): f for f in F}
    n_manual = 0
    for p in pend_in if isinstance(pend_in, list) else []:
        img = (p.get('foto') or '').strip() or (p.get('link') or '').strip()
        f = por_id.get(p.get('id'))
        if f and img and not f.get('foto') and (img.startswith('https://') or img.startswith('/img/')):
            f['foto'], f['credito_foto'] = img, (p.get('credito_foto') or '').strip()
            n_manual += 1

    desde = (HOY - datetime.timedelta(days=1)).isoformat()
    n_foto = n_tr = n_busq = 0
    for f in F:
        if f.get('foto') and f.get('trailer'):
            continue
        if f.get('fecha', '') < desde:
            continue  # las funciones pasadas no se buscan
        k = clave(f)
        m = cache.get(k)
        vieja = m and not m.get('foto') and m.get('fecha', '') < (HOY - datetime.timedelta(days=REINTENTO_DIAS)).isoformat()
        if (m is None or vieja) and tiempo():
            n_busq += 1
            m, fallo = None, not (TOKEN or KEY)  # sin token, TMDB no se probó
            try:
                m = desde_tmdb(f)
            except Exception as e:  # TMDB caído o sin red: seguimos
                print('fotos.py: TMDB no respondió para', f['titulo'], '-', e)
                fallo = True
            if not (m and m.get('foto')) and not f.get('foto'):
                try:
                    m2 = desde_fuente(f, compartidas, imagenes)
                    if m2:
                        m = dict(m or {}, foto=m2['foto'], credito=m2['credito'])
                except Exception as e:
                    print('fotos.py: no pude leer la fuente de', f['titulo'], '-', e)
                    fallo = True
            m = dict(m or {'foto': '', 'credito': '', 'trailer': ''}, fecha=HOY.isoformat())
            # Un "no encontré" solo se recuerda si las búsquedas respondieron;
            # si hubo un error de red, se vuelve a intentar la próxima vez.
            if m.get('foto') or not fallo:
                cache[k] = m
        if not m:
            continue
        if not f.get('foto') and m.get('foto'):
            f['foto'], f['credito_foto'] = m['foto'], m.get('credito') or f.get('credito_foto', '')
            n_foto += 1
        if not f.get('trailer') and m.get('trailer'):
            f['trailer'] = m['trailer']
            n_tr += 1

    with open(PATH, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(F, ensure_ascii=False, indent=2) + '\n')
    pend = [f for f in F if not f.get('foto') and not f.get('oculta') and f.get('fecha', '') >= HOY.isoformat()]
    if GUARDAR:
        with open(CACHE, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=1) + '\n')
        try:
            S = json.load(open(SEDES, encoding='utf-8'))
            nombres = {x.get('id'): x.get('n', '') for x in S} if isinstance(S, list) else {k: v.get('n', '') for k, v in S.items()}
        except (OSError, ValueError):
            nombres = {}
        lista = [{'id': f['id'], 'titulo': f['titulo'], 'fecha': f['fecha'], 'sede': nombres.get(f.get('sede'), f.get('sede', '')),
                  'foto': '', 'link': '', 'credito_foto': ''} for f in sorted(pend, key=lambda x: (x['fecha'], x.get('hora') or ''))]
        with open(PEND, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(lista, ensure_ascii=False, indent=2) + '\n')
    print('fotos.py: %d fotos cargadas a mano, %d búsquedas, %d fotos y %d tráileres agregados, %d funciones próximas sin foto (%.0f s).'
          % (n_manual, n_busq, n_foto, n_tr, len(pend), time.time() - T0))
    resumen = os.environ.get('GITHUB_STEP_SUMMARY')
    if resumen:
        with open(resumen, 'a', encoding='utf-8') as fh:
            fh.write('## Fotos\n\n%d fotos y %d tráileres nuevos.\n\n' % (n_foto, n_tr))
            if pend:
                fh.write('### Funciones próximas sin foto (%d)\n\n' % len(pend))
                for f in sorted(pend, key=lambda x: x['fecha']):
                    fh.write('- %s · %s · %s\n' % (f['fecha'], f['titulo'], f.get('sede', '')))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('fotos.py: no se pudo completar (%s). Sigo sin imágenes.' % e)
    sys.exit(0)
