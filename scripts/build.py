"""Genera los calendarios .ics a partir de public/data/funciones.json.
Lo corre Netlify en cada publicación (ver netlify.toml)."""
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
    lines += ['SUMMARY:' + esc(f['titulo'] + ' · CINE GRATIS'),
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
