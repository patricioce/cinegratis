"""Completa foto y tráiler de cada función con datos de TMDB.

Lo corre Cloudflare Pages antes de build.py. Necesita la variable de entorno
TMDB_TOKEN (el "token de lectura de la API" de themoviedb.org) o TMDB_API_KEY.
Sin esa variable, o si TMDB no responde, no hace nada y la publicación sigue.

Reglas:
- Nunca pisa una foto o un tráiler cargados a mano.
- Si la función tiene director, solo acepta una película de TMDB con ese
  director. Si no tiene, solo acepta una coincidencia exacta de título
  (y de año, si el año figura en "extra"). Ante la duda, deja sin imagen.
"""
import json, os, re, sys, unicodedata, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'public', 'data', 'funciones.json')
TOKEN = os.environ.get('TMDB_TOKEN', '').strip()
KEY = os.environ.get('TMDB_API_KEY', '').strip()
IMG = 'https://image.tmdb.org/t/p/'


def get(path, **params):
    if KEY:
        params['api_key'] = KEY
    url = 'https://api.themoviedb.org/3' + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'accept': 'application/json'})
    if TOKEN:
        req.add_header('Authorization', 'Bearer ' + TOKEN)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def year_of(f):
    m = re.search(r'\b(19|20)\d{2}\b', f.get('extra') or '')
    return m.group(0) if m else ''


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


def match(f):
    title, year, dirs = f['titulo'], year_of(f), {norm(d) for d in re.split(r',| y ', f.get('director') or '') if d.strip()}
    res = get('/search/movie', query=title, language='es-AR', include_adult='false').get('results', [])
    if year:
        res.sort(key=lambda r: (r.get('release_date', '')[:4] != year))
    for r in res[:5]:
        if dirs:
            if dirs & directors(r['id']):
                return r
        else:
            same = norm(title) in (norm(r.get('title')), norm(r.get('original_title')))
            if same and (not year or r.get('release_date', '')[:4] == year):
                return r
    return None


def main():
    if not (TOKEN or KEY):
        print('fotos.py: sin TMDB_TOKEN, no busco imágenes.')
        return
    try:
        sitio = json.load(open(os.path.join(ROOT, 'public', 'data', 'sitio.json'), encoding='utf-8'))
        if not sitio.get('automatico', {}).get('fotos_tmdb', True):
            print('fotos.py: las fotos automáticas están apagadas en el panel.')
            return
    except (OSError, ValueError):
        pass
    F = json.load(open(PATH, encoding='utf-8'))
    cache, n_foto, n_tr = {}, 0, 0
    for f in F:
        if f.get('foto') and f.get('trailer'):
            continue
        k = (f['titulo'], f.get('director') or '', year_of(f))
        if k not in cache:
            try:
                r = match(f)
                cache[k] = None if not r else {
                    'foto': (IMG + 'w780' + r['backdrop_path']) if r.get('backdrop_path')
                            else (IMG + 'w500' + r['poster_path']) if r.get('poster_path') else '',
                    'trailer': trailer(r['id']),
                }
            except Exception as e:  # TMDB caído o sin red: seguimos sin imagen
                print('fotos.py: error con', f['titulo'], '-', e)
                cache[k] = None
        m = cache[k]
        if not m:
            continue
        if not f.get('foto') and m['foto']:
            f['foto'], f['credito_foto'] = m['foto'], 'TMDB'
            n_foto += 1
        if not f.get('trailer') and m['trailer']:
            f['trailer'] = m['trailer']
            n_tr += 1
    json.dump(F, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('fotos.py: %d fotos y %d tráileres agregados.' % (n_foto, n_tr))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('fotos.py: no se pudo completar (%s). Sigo sin imágenes.' % e)
    sys.exit(0)
