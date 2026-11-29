"""Revisa los datos de public/data/ antes de publicar.

- ERRORES (frenan la publicación; Netlify deja online la versión anterior):
  JSON inválido, ids repetidos, fecha u hora mal escritas, sede inexistente,
  tipo de entrada desconocido, elegida que apunta a una función que no existe.
- AVISOS (no frenan, pero hay que mirarlos el jueves):
  sin hora, sin foto, sin director, sinopsis de relleno, sede sin coordenadas,
  días sin ninguna función, links que no son https.

Uso: python3 scripts/check.py      (sale con código 1 si hay errores)
"""
import json, os, re, sys, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'public', 'data')
ENTRADAS = {'libre', 'reserva', 'retiro', 'gorra'}
ESTADOS = {'', 'suspendida', 'cambio'}
RELLENO = re.compile(r'(se anuncia en|a confirmar|por confirmar|sin datos|función del día)', re.I)


def cargar(n):
    with open(os.path.join(DATA, n + '.json'), encoding='utf-8') as fh:
        return json.load(fh)


def revisar():
    err, av = [], []
    try:
        F, S, E = cargar('funciones'), cargar('sedes'), cargar('elegidas')
    except Exception as x:  # noqa: BLE001
        return ['No se pudo leer un JSON: %s' % x], []
    if not isinstance(F, list):
        return ['funciones.json tiene que ser una lista'], []
    hoy = datetime.date.today().isoformat()
    ids = collections.Counter(f.get('id') for f in F)
    for i, n in ids.items():
        if n > 1:
            err.append('id repetido: %s (%d veces)' % (i, n))
    for k, s in S.items():
        for c in ('n', 'z', 'd', 'e'):
            if not s.get(c):
                err.append('sede %s: falta "%s"' % (k, c))
        if s.get('z') not in ('CABA', 'Conurbano'):
            err.append('sede %s: la zona tiene que ser CABA o Conurbano' % k)
        if not isinstance(s.get('lat'), (int, float)):
            av.append('sede %s: sin coordenadas (no aparece en el mapa ni en «Cerca mío»)' % k)
        if s.get('u') and not str(s['u']).startswith('https://'):
            av.append('sede %s: el link no es https' % k)
    for f in F:
        i = f.get('id') or '(sin id)'
        if not re.fullmatch(r'[a-z0-9-]+', str(f.get('id', ''))):
            err.append('%s: el id solo puede tener minúsculas, números y guiones' % i)
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(f.get('fecha', ''))):
            err.append('%s: fecha mal escrita (%r)' % (i, f.get('fecha')))
        else:
            try:
                datetime.date.fromisoformat(f['fecha'])
            except ValueError:
                err.append('%s: fecha imposible (%s)' % (i, f['fecha']))
        if f.get('hora') and not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', f['hora']):
            err.append('%s: hora mal escrita (%r)' % (i, f['hora']))
        if f.get('sede') not in S:
            err.append('%s: la sede "%s" no está en sedes.json' % (i, f.get('sede')))
        if f.get('entrada') not in ENTRADAS:
            err.append('%s: entrada "%s" no es libre, reserva, retiro ni gorra' % (i, f.get('entrada')))
        if f.get('estado', '') not in ESTADOS:
            err.append('%s: estado "%s" no es suspendida ni cambio' % (i, f.get('estado')))
        if not f.get('titulo'):
            err.append('%s: sin título' % i)
        if f.get('fecha', '') < hoy:
            continue  # lo pasado no se revisa más
        if not f.get('hora'):
            av.append('%s: sin hora' % i)
        if not f.get('sinopsis') or (RELLENO.search(f.get('sinopsis', '')) and not f.get('sorpresa')):
            av.append('%s: sinopsis vacía o de relleno' % i)
        if not f.get('foto') and not f.get('sorpresa'):
            av.append('%s: sin foto' % i)
        if not f.get('director') and not f.get('sorpresa'):
            av.append('%s: sin director' % i)
        for c in ('fuente', 'foto', 'trailer'):
            if f.get(c) and not str(f[c]).startswith('https://'):
                av.append('%s: %s no empieza con https://' % (i, c))
    for d, v in E.items():
        if not (isinstance(v, list) and len(v) == 2 and v[0] in ids):
            err.append('elegida del %s apunta a una función que no existe' % d)
    futuras = sorted({f['fecha'] for f in F if f.get('fecha', '') >= hoy})
    if futuras:
        d = datetime.date.fromisoformat(futuras[0])
        fin = datetime.date.fromisoformat(futuras[-1])
        vacios = []
        while d <= fin:
            if d.isoformat() not in futuras:
                vacios.append(d.isoformat())
            d += datetime.timedelta(days=1)
        if vacios:
            av.append('días sin ninguna función: ' + ', '.join(vacios))
    return err, av


if __name__ == '__main__':
    err, av = revisar()
    for a in av:
        print('AVISO  ', a)
    for e in err:
        print('ERROR  ', e)
    print('Revisión de datos: %d errores, %d avisos' % (len(err), len(av)))
    sys.exit(1 if err else 0)
