"""Arma el sitio para publicar. Lo corre Netlify en cada publicación (ver netlify.toml).

Pasos:
1. Revisa los datos (scripts/check.py). Si hay errores, frena: Netlify deja la versión anterior.
2. Copia plantilla/index.html a public/index.html (así el sitio funciona aunque falle lo que sigue).
3. Genera los calendarios .ics (general, CABA, conurbano y uno por función).
4. Genera las imágenes para compartir (scripts/og.py; necesita Pillow).
5. Arma las páginas con la cartelera ya escrita (scripts/prerender.js; necesita Node).
"""
import json, datetime, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import check  # noqa: E402

err, av = check.revisar()
for a in av:
    print('AVISO  ', a)
for e in err:
    print('ERROR  ', e)
if err:
    print('Hay %d errores en los datos: no se publica.' % len(err))
    sys.exit(1)

shutil.copyfile(os.path.join(ROOT, 'plantilla', 'index.html'), os.path.join(PUB, 'index.html'))

F = json.load(open(os.path.join(PUB, 'data', 'funciones.json'), encoding='utf-8'))
S = json.load(open(os.path.join(PUB, 'data', 'sedes.json'), encoding='utf-8'))
ENT = {'libre': 'Entrada libre', 'reserva': 'Con reserva', 'retiro': 'Retirar entrada', 'gorra': 'A la gorra'}
STAMP = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
TZ = ['BEGIN:VTIMEZONE', 'TZID:America/Argentina/Buenos_Aires', 'BEGIN:STANDARD', 'DTSTART:19700101T000000',
      'TZOFFSETFROM:-0300', 'TZOFFSETTO:-0300', 'TZNAME:-03', 'END:STANDARD', 'END:VTIMEZONE']


def esc(s):
    s = str(s).replace('\\', '\\\\')
    for a, b in ((';', '\\;'), (',', '\\,'), ('\n', '\\n')):
        s = s.replace(a, b)
    return s


def fold(line):
    if len(line.encode('utf-8')) <= 74:
        return line
    out, cur = [], ''
    for ch in line:
        if len((cur + ch).encode('utf-8')) > 73:
            out.append(cur); cur = ' ' + ch
        else:
            cur += ch
    out.append(cur)
    return '\r\n'.join(out)


def pagina(f):
    return 'https://cinegratis.com.ar/f/' + f['id'] + '/'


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
    desc = (desc + '\n' if desc else '') + ENT.get(f['entrada'], '') + '. ' + s.get('e', '') + '\n' + pagina(f)
    titulo = f['titulo'] + ' · CINE GRATIS'
    if f.get('estado') == 'suspendida':
        titulo = 'SUSPENDIDA: ' + titulo
    lines += ['SUMMARY:' + esc(titulo), 'LOCATION:' + esc(s.get('n', '') + ', ' + s.get('d', '')),
              'DESCRIPTION:' + esc(desc), 'URL:' + pagina(f)]
    if f.get('estado') == 'suspendida':
        lines.append('STATUS:CANCELLED')
    lines.append('END:VEVENT')
    return [fold(l) for l in lines]


def cal(name, items):
    head = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//CINE GRATIS//cinegratis.com.ar//ES', 'CALSCALE:GREGORIAN',
            'METHOD:PUBLISH', fold('X-WR-CALNAME:' + esc(name)), 'X-WR-TIMEZONE:America/Argentina/Buenos_Aires'] + TZ
    body = [l for f in items for l in event(f)]
    return '\r\n'.join(head + body + ['END:VCALENDAR']) + '\r\n'


def write(rel, text):
    p = os.path.join(PUB, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


write('calendario.ics', cal('CINE GRATIS', F))
write('calendario-caba.ics', cal('CINE GRATIS · CABA', [f for f in F if S.get(f['sede'], {}).get('z') == 'CABA']))
write('calendario-conurbano.ics', cal('CINE GRATIS · Conurbano', [f for f in F if S.get(f['sede'], {}).get('z') == 'Conurbano']))
for f in F:
    write(os.path.join('f', f['id'], 'funcion.ics'), cal(f['titulo'] + ' · CINE GRATIS', [f]))
print('Calendarios generados:', len(F), 'funciones')

if os.environ.get('CG_SIN_IMAGENES') != '1':
    import og
    og.generar(F, S)

node = shutil.which('node')
if node:
    r = subprocess.run([node, os.path.join(ROOT, 'scripts', 'prerender.js')])
    if r.returncode != 0:
        print('AVISO: no se pudieron armar las páginas; el sitio funciona igual con JavaScript.')
else:
    print('AVISO: no hay Node; se publican solo la página principal y los datos.')
