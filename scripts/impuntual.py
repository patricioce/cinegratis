"""El Impuntual: el bot de CINE GRATIS en X, Bluesky y Threads.

Arma la cola de tuits de los próximos días a partir de la cartelera:
- los tuits escritos a mano (o por la revisión de los jueves) en
  public/data/impuntual-tuits.json, y
- para cada momento que no tenga uno escrito, una versión automática con la
  elegida del día, su hora y un remate del banco de public/data/impuntual.json.

Momentos: mañana (la elegida de hoy), recordatorio (la elegida, un rato antes),
noche (la elegida de mañana), hilo (los jueves) y extra (cualquier otro, con
su hora). Todo sale en minúscula y sin signos con puntos (. : ; … ¿ ? ¡ !).

Usos:
    python3 scripts/impuntual.py                 # muestra la cola de los próximos 7 días
    python3 scripts/impuntual.py --cola          # escribe public/data/impuntual-cola.json (lo usa /impuntual/)
    python3 scripts/impuntual.py --publicar      # publica en Bluesky y Threads lo que ya es hora
    python3 scripts/impuntual.py --publicar --prueba   # igual, pero sin publicar nada

Para publicar necesita, como secretos de GitHub: BLUESKY_HANDLE y
BLUESKY_APP_PASSWORD, y THREADS_TOKEN. Si falta alguno, esa red se saltea.
X no se publica desde acá (su API es paga): se publica a mano desde
cinegratis.com.ar/impuntual/ con un toque.
"""
import datetime, hashlib, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'public', 'data')
ESTADO = os.path.join(ROOT, 'scripts', 'impuntual-estado.json')
BA = datetime.timezone(datetime.timedelta(hours=-3))
MOMENTOS = ['mañana', 'recordatorio', 'noche', 'hilo', 'extra']
VENTANA = datetime.timedelta(hours=3)   # si la acción se demora, publica igual hasta 3 h tarde
LIMITE = {'x': 280, 'bluesky': 300, 'threads': 500}


def clave(momento):
    """En los ajustes, las claves van sin eñe (manana), para el panel."""
    return momento.replace('ñ', 'n')


def cargar(nombre, defecto):
    try:
        return json.load(open(os.path.join(DATA, nombre), encoding='utf-8'))
    except (OSError, ValueError):
        return defecto


def sin_puntos(t):
    """Minúscula y sin ningún signo que lleve puntos. Respeta los saltos de línea."""
    t = str(t or '').lower()
    t = t.replace('…', ' ').replace(':', ' ').replace(';', ' ')
    t = re.sub(r'[.¿?¡!]', '', t)
    lineas = [re.sub(r'[ \t]+', ' ', l).strip() for l in t.split('\n')]
    t = '\n'.join(lineas)
    return re.sub(r'\n{3,}', '\n\n', t).strip()


def hora_en_palabras(h):
    """'20:30' → '20 y media', '18:00' → '18', '14:20' → '14 y 20'."""
    m = re.match(r'^(\d{1,2}):(\d{2})$', str(h or '').strip())
    if not m:
        return ''
    hh, mm = int(m.group(1)), int(m.group(2))
    return str(hh) + {0: '', 15: ' y cuarto', 30: ' y media', 45: ' y 45'}.get(mm, ' y %02d' % mm)


def dice_la_hora(texto, f):
    """Un tuit que nombra una función tiene que decir a qué hora es."""
    h = hora_en_palabras(f.get('hora'))
    if not h:
        return True
    return re.search(r'\b' + re.escape(h) + r'\b', sin_puntos(texto)) is not None


class Cartelera:
    def __init__(self):
        self.conf = cargar('impuntual.json', {})
        sedes = cargar('sedes.json', [])
        if isinstance(sedes, dict):
            sedes = [dict(id=k, **v) for k, v in sedes.items()]
        apagadas = {s['id'] for s in sedes if s.get('oculta')}
        self.sedes = {s['id']: s for s in sedes}
        self.cortos = {x.get('sede'): x.get('como') for x in self.conf.get('sedes', []) if x.get('sede') and x.get('como')}
        self.funciones = [f for f in cargar('funciones.json', [])
                          if not f.get('oculta') and not f.get('suspendida') and f.get('sede') not in apagadas]
        self.por_id = {f['id']: f for f in self.funciones if f.get('id')}
        self.elegidas = {e['fecha']: e.get('funcion') for e in cargar('elegidas.json', []) if e.get('fecha')}
        self.escritos = [t for t in cargar('impuntual-tuits.json', []) if t.get('fecha') and t.get('texto')]

    def sede(self, f):
        if f.get('sede') in self.cortos:
            return self.cortos[f['sede']]
        n = self.sedes.get(f.get('sede'), {}).get('n', '')
        return re.sub(r'\s*\(.*?\)', '', n).lower()

    def del_dia(self, fecha):
        return sorted([f for f in self.funciones if f.get('fecha') == fecha], key=lambda f: f.get('hora') or '99')

    def elegida(self, fecha):
        f = self.por_id.get(self.elegidas.get(fecha))
        if f and f.get('fecha') == fecha:
            return f
        dia = self.del_dia(fecha)
        tarde = [f for f in dia if (f.get('hora') or '') >= '17:00']
        return (tarde or dia or [None])[0]

    def remate(self, banco, semilla):
        r = self.conf.get('remates', {}).get(clave(banco)) or ['']
        return r[int(hashlib.md5(semilla.encode()).hexdigest(), 16) % len(r)]

    def automatico(self, fecha, momento):
        """La versión automática de un momento, o None si no corresponde."""
        if momento == 'mañana':
            f = self.elegida(fecha)
            if not f:
                return None if self.del_dia(fecha) else ('hoy no hay cine gratis\n' + self.remate('vacio', fecha), None)
            h = hora_en_palabras(f.get('hora'))
            cuando = ('hoy a las ' + h) if h else 'hoy'
            texto = cuando + ' ' + f['titulo'] + ' en ' + self.sede(f) + '\n' + self.remate('mañana', fecha + f['id'])
            if not h:
                texto += '\nel horario confirmalo con la sede'
            return texto, f
        if momento == 'recordatorio':
            f = self.elegida(fecha)
            if not f or not hora_en_palabras(f.get('hora')):
                return None
            return ('a las ' + hora_en_palabras(f['hora']) + ' ' + f['titulo'] + ' en ' + self.sede(f) + '\n' +
                    self.remate('recordatorio', fecha + f['id']), f)
        if momento == 'noche':
            manana = (datetime.date.fromisoformat(fecha) + datetime.timedelta(days=1)).isoformat()
            f = self.elegida(manana)
            if not f:
                return None
            h = hora_en_palabras(f.get('hora'))
            return (('mañana a las ' + h if h else 'mañana') + ' ' + f['titulo'] + ' en ' + self.sede(f) + '\n' +
                    self.remate('noche', fecha + f['id']), f)
        return None

    def hora_de(self, fecha, momento, f=None, escrita=''):
        hs = self.conf.get('horarios', {})
        if escrita and re.match(r'^\d{1,2}:\d{2}$', escrita):
            hhmm = escrita
        elif momento == 'recordatorio':
            if not f or not f.get('hora'):
                return None
            t = datetime.datetime.fromisoformat(fecha + 'T' + f['hora']) - datetime.timedelta(minutes=int(hs.get('recordatorio_min', 90)))
            if t.strftime('%H:%M') < hs.get('manana', '09:07'):
                return None
            hhmm = t.strftime('%H:%M')
        else:
            hhmm = hs.get(clave(momento)) or {'mañana': '09:07', 'noche': '22:31', 'hilo': '10:13'}.get(momento, '12:00')
        return datetime.datetime.fromisoformat(fecha + 'T' + hhmm).replace(tzinfo=BA)

    def cola(self, desde, dias=7):
        auto = self.conf.get('automatico', {})
        salida = []
        for i in range(dias):
            fecha = (desde + datetime.timedelta(days=i)).isoformat()
            escritos = [t for t in self.escritos if t['fecha'] == fecha]
            for momento in MOMENTOS:
                propios = [t for t in escritos if (t.get('momento') or 'extra') == momento]
                if propios:
                    for t in propios:
                        f = self.por_id.get(t.get('funcion'))
                        if momento in ('mañana', 'recordatorio') and not f:
                            f = self.elegida(fecha)
                        if momento == 'noche' and not f:
                            f = self.elegida((datetime.date.fromisoformat(fecha) + datetime.timedelta(days=1)).isoformat())
                        salida.append(self.item(fecha, momento, t['texto'], t.get('estado') or 'a revisar', f, 'escrito', t.get('hora', '')))
                elif momento in ('mañana', 'recordatorio', 'noche'):
                    a = self.automatico(fecha, momento)
                    if a:
                        estado = 'listo' if auto.get(clave(momento)) else 'a revisar'
                        salida.append(self.item(fecha, momento, a[0], estado, a[1], 'automático'))
        return sorted([x for x in salida if x], key=lambda x: x['cuando'])

    def item(self, fecha, momento, texto, estado, f, origen, hora=''):
        cuando = self.hora_de(fecha, momento, f, hora)
        if not cuando:
            return None
        partes = [sin_puntos(p) for p in re.split(r'\n\s*---\s*\n', str(texto)) if sin_puntos(p)]
        avisos = []
        if f and momento != 'hilo' and not dice_la_hora(texto, f):
            avisos.append('no dice la hora de la función (' + hora_en_palabras(f.get('hora')) + ')')
        for p in partes:
            for red, lim in LIMITE.items():
                if len(p) > lim:
                    avisos.append('pasa los %d caracteres de %s' % (lim, red))
        uid = fecha + '-' + momento + ('-' + hora.replace(':', '') if hora else '') + (
            '-' + hashlib.md5(str(texto).encode()).hexdigest()[:4] if momento in ('extra', 'hilo') else '')
        return {'id': uid, 'fecha': fecha, 'momento': momento, 'cuando': cuando.isoformat(),
                'hora': cuando.strftime('%H:%M'), 'partes': partes, 'estado': estado, 'origen': origen,
                'funcion': (f or {}).get('id', ''), 'pelicula': (f or {}).get('titulo', ''), 'avisos': avisos}


# --- redes -----------------------------------------------------------------
def pedir(url, datos=None, headers=None, form=False):
    h = dict(headers or {})
    cuerpo = None
    if datos is not None:
        if form:
            cuerpo = urllib.parse.urlencode(datos).encode()
            h['content-type'] = 'application/x-www-form-urlencoded'
        else:
            cuerpo = json.dumps(datos).encode()
            h['content-type'] = 'application/json'
    with urllib.request.urlopen(urllib.request.Request(url, data=cuerpo, headers=h), timeout=30) as r:
        return json.loads(r.read().decode() or '{}')


def bluesky(partes):
    handle, clave = os.environ.get('BLUESKY_HANDLE'), os.environ.get('BLUESKY_APP_PASSWORD')
    if not handle or not clave:
        return None
    s = pedir('https://bsky.social/xrpc/com.atproto.server.createSession', {'identifier': handle, 'password': clave})
    auth = {'Authorization': 'Bearer ' + s['accessJwt']}
    raiz = padre = None
    for p in partes:
        rec = {'$type': 'app.bsky.feed.post', 'text': p, 'langs': ['es'],
               'createdAt': datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')}
        if raiz:
            rec['reply'] = {'root': raiz, 'parent': padre}
        r = pedir('https://bsky.social/xrpc/com.atproto.repo.createRecord',
                  {'repo': s['did'], 'collection': 'app.bsky.feed.post', 'record': rec}, auth)
        padre = {'uri': r['uri'], 'cid': r['cid']}
        raiz = raiz or padre
    return raiz['uri']


def threads(partes):
    token = os.environ.get('THREADS_TOKEN')
    if not token:
        return None
    base = 'https://graph.threads.net/v1.0/me/'
    primero = anterior = None
    for p in partes:
        datos = {'media_type': 'TEXT', 'text': p, 'access_token': token}
        if anterior:
            datos['reply_to_id'] = anterior
        c = pedir(base + 'threads', datos, form=True)
        r = pedir(base + 'threads_publish', {'creation_id': c['id'], 'access_token': token}, form=True)
        anterior = r['id']
        primero = primero or anterior
    return primero


def publicar(prueba=False):
    c = Cartelera()
    if not c.conf.get('activo', True):
        print('El Impuntual está apagado en el panel.')
        return
    ahora = datetime.datetime.now(BA)
    estado = {}
    try:
        estado = json.load(open(ESTADO, encoding='utf-8'))
    except (OSError, ValueError):
        pass
    redes = [('bluesky', bluesky), ('threads', threads)]
    hechos = 0
    for t in c.cola(ahora.date() - datetime.timedelta(days=1), 2):
        cuando = datetime.datetime.fromisoformat(t['cuando'])
        if t['estado'] != 'listo' or not (cuando <= ahora <= cuando + VENTANA):
            continue
        reg = estado.setdefault(t['id'], {})
        for red, fn in redes:
            if reg.get(red):
                continue
            if prueba:
                print('[prueba] %s %s → %s:\n  %s' % (t['hora'], t['momento'], red, '\n  '.join(t['partes'])))
                continue
            try:
                r = fn(t['partes'])
                if r:
                    reg[red] = r
                    hechos += 1
                    print('Publicado en %s: %s %s' % (red, t['fecha'], t['momento']))
            except Exception as e:   # se reintenta en la próxima corrida, dentro de la ventana
                print('No se pudo publicar en %s (%s %s): %s' % (red, t['fecha'], t['momento'], e))
        if not reg:
            estado.pop(t['id'], None)
    limite = (ahora.date() - datetime.timedelta(days=30)).isoformat()
    estado = {k: v for k, v in estado.items() if k[:10] >= limite}
    if not prueba:
        with open(ESTADO, 'w', encoding='utf-8') as fh:
            json.dump(estado, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write('\n')
    print('Publicaciones:', hechos)


def escribir_cola():
    c = Cartelera()
    hoy = datetime.datetime.now(BA).date()
    datos = {'generado': datetime.datetime.now(BA).isoformat(timespec='minutes'),
             'activo': c.conf.get('activo', True), 'cola': c.cola(hoy, 8)}
    with open(os.path.join(DATA, 'impuntual-cola.json'), 'w', encoding='utf-8') as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    print('El Impuntual: %d tuits en la cola' % len(datos['cola']))


if __name__ == '__main__':
    if '--publicar' in sys.argv:
        publicar('--prueba' in sys.argv)
    elif '--cola' in sys.argv:
        escribir_cola()
    else:
        desde = datetime.datetime.now(BA).date()
        for a in sys.argv[1:]:
            if re.match(r'^\d{4}-\d{2}-\d{2}$', a):
                desde = datetime.date.fromisoformat(a)
        for t in Cartelera().cola(desde, 7):
            print('%s %s  %-12s %-9s %s%s' % (t['fecha'], t['hora'], t['momento'], t['estado'], t['origen'],
                                              ('  ⚠ ' + '; '.join(t['avisos'])) if t['avisos'] else ''))
            for p in t['partes']:
                print('    ' + p.replace('\n', '\n    '))
            print()
