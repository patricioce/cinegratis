"""Avisame: manda los avisos de los jueves.

Lo corre la acción de GitHub "Avisos" (.github/workflows/avisos.yml) los jueves
a la tarde, después de la revisión de la mañana. Necesita el secreto
BREVO_API_KEY en GitHub.

1. Toma las funciones próximas que no estaban la semana anterior
   (scripts/avisos-estado.json guarda las que ya se vieron).
2. Lee de Brevo la lista "CINE GRATIS · Avisos" con lo que sigue cada persona
   (SIGUE_SEDES, SIGUE_DIRECTORES, SIGUE_CICLOS).
3. Le manda a cada una UN mail con las funciones nuevas que coinciden.
   Si no hay ninguna, no le manda nada.

Con --prueba no manda nada: muestra a quién le escribiría y qué.
Con --solo=correo@ejemplo.com manda solo a esa persona (para probar).
"""
import urllib.parse, datetime, html, json, os, re, sys, time, unicodedata, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTADO = os.path.join(ROOT, 'scripts', 'avisos-estado.json')
SITIO = 'https://cinegratis.com.ar'
LISTA = 'CINE GRATIS · Avisos'
REMITENTE = {'name': 'CINE GRATIS', 'email': 'hola@cinegratis.com.ar'}
KEY = os.environ.get('BREVO_API_KEY', '').strip()
PRUEBA = '--prueba' in sys.argv
SOLO = next((a.split('=', 1)[1].strip().lower() for a in sys.argv if a.startswith('--solo=')), '')
HOY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat()
ENT = {'libre': 'Entrada libre', 'reserva': 'Con reserva', 'retiro': 'Retirar entrada', 'gorra': 'A la gorra'}
DN = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MN = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
E = lambda x: html.escape(str(x or ''), quote=True)


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def brevo(metodo, ruta, cuerpo=None):
    req = urllib.request.Request('https://api.brevo.com/v3' + ruta, method=metodo,
                                 data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                 headers={'api-key': KEY, 'accept': 'application/json', 'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode('utf-8', 'ignore')[:300]
        if e.code == 401:
            print('avisos.py: Brevo rechazó la clave (401): %s' % cuerpo)
            print('Si dice "unrecognised IP address", en Brevo: Settings > Security > Authorized IPs, desactivá el bloqueo de IPs desconocidas.')
        raise urllib.error.HTTPError(e.url, e.code, cuerpo, e.headers, None)


def partir(s):
    return [x.strip() for x in str(s or '').split('|') if x.strip()]


def coincide(f, sig):
    """Por qué le interesa esta función a esta persona (o '' si no)."""
    if f.get('sede') in sig['sedes']:
        return 'sede'
    d = set(norm(f.get('director')).split())
    for x in sig['directores']:
        t = set(norm(x).split())
        if t and t <= d:
            return 'director'
    c = norm(f.get('ciclo'))
    for x in sig['ciclos']:
        n = norm(x)
        if n and c and (n in c or c in n):
            return 'ciclo'
    return ''


def cuando(f):
    if f.get('_cuando'):
        return f['_cuando']
    d = datetime.date.fromisoformat(f['fecha'])
    return DN[d.weekday()].capitalize() + ' ' + str(d.day) + ' de ' + MN[d.month - 1] + (' · ' + f['hora'] if f.get('hora') else '')


def foto(f):
    u = str(f.get('foto') or '')
    return u if u.startswith('https://') else SITIO + u if u.startswith('/img/') else ''


def agrupar(funciones):
    """La misma película en la misma sede en varios días va en una sola entrada."""
    grupos = {}
    for f in funciones:
        grupos.setdefault((norm(f['titulo']), f['sede']), []).append(f)
    out = []
    for fs in grupos.values():
        f = dict(fs[0])
        if len(fs) > 1:
            dias = [DN[datetime.date.fromisoformat(x['fecha']).weekday()] + ' ' + str(int(x['fecha'][8:])) for x in fs]
            f['_cuando'] = 'Varios días: ' + (', '.join(dias[:4]) + (' y %d más' % (len(dias) - 4) if len(dias) > 4 else '')) + \
                           (' · ' + f['hora'] if f.get('hora') else '')
        out.append(f)
    return out


def mail(email, funciones, sig, S, gestion):
    funciones = agrupar(funciones)
    n = len(funciones)
    asunto = 'Hay una función nueva de lo que seguís' if n == 1 else 'Hay %d funciones nuevas de lo que seguís' % n
    gestion = gestion if gestion.startswith(SITIO + '/#avisos?t=') else SITIO + '/#avisos'
    filas = ''
    for f in funciones:
        s = S.get(f['sede'], {})
        img = foto(f)
        filas += ('<tr><td style="padding:14px 0;border-top:1px solid #e1dbce">' +
                  ('<a href="%s/f/%s/"><img src="%s" alt="" width="472" style="width:100%%;max-width:472px;height:auto;display:block;margin:0 0 10px"></a>' % (SITIO, E(f['id']), E(img)) if img else '') +
                  '<p style="margin:0;font:13px Helvetica,Arial,sans-serif;color:#a4560a">' + E(cuando(f)) + '</p>' +
                  '<p style="margin:4px 0;font:400 22px/1.2 Georgia,serif"><a href="%s/f/%s/" style="color:#1b1a18">%s</a></p>' % (SITIO, E(f['id']), E(f['titulo'])) +
                  '<p style="margin:0;font:14px/1.4 Helvetica,Arial,sans-serif;color:#655f54">' +
                  E(' · '.join(x for x in [f.get('director'), s.get('n'), ENT.get(f.get('entrada'), '')] if x)) + '</p></td></tr>')
    sigue = [S.get(k, {}).get('n', k) for k in sig['sedes']] + sig['directores'] + sig['ciclos']
    cuerpo = ('<div style="background:#f6f2ea;padding:24px 0"><div style="max-width:520px;margin:0 auto;background:#fffdf9;border:1px solid #e1dbce;padding:24px;color:#1b1a18">'
              '<p style="font:italic 20px Georgia,serif;margin:0 0 16px"><i>cine</i> <b>gratis</b></p>'
              '<h1 style="font:400 26px/1.2 Georgia,serif;margin:0 0 6px">' + E(asunto) + '</h1>'
              '<p style="font:14px/1.5 Helvetica,Arial,sans-serif;color:#655f54;margin:0 0 8px">Seguís: ' + E(', '.join(sigue)) + '.</p>'
              '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">' + filas + '</table>'
              '<p style="font:13px/1.5 Helvetica,Arial,sans-serif;color:#655f54;margin:20px 0 0">Antes de ir, confirmá con cada sede: los horarios pueden cambiar.<br>'
              '<a href="' + gestion + '" style="color:#655f54">Cambiar mis avisos o darme de baja</a></p></div></div>')
    texto = asunto + '\n\n' + '\n\n'.join('%s\n%s · %s\n%s/f/%s/' % (cuando(f), f['titulo'], S.get(f['sede'], {}).get('n', ''), SITIO, f['id']) for f in funciones) + \
            '\n\nCambiar mis avisos o darme de baja: ' + gestion
    return {'sender': REMITENTE, 'to': [{'email': email}], 'subject': asunto, 'htmlContent': cuerpo, 'textContent': texto,
            'tags': ['avisame'], 'headers': {'List-Unsubscribe': '<' + gestion + '>'}}


def main():
    F = [f for f in json.load(open(os.path.join(ROOT, 'public', 'data', 'funciones.json'), encoding='utf-8'))
         if not f.get('oculta') and not f.get('suspendida') and f.get('fecha', '') >= HOY and f.get('id')]
    S = json.load(open(os.path.join(ROOT, 'public', 'data', 'sedes.json'), encoding='utf-8'))
    S = {x['id']: x for x in S} if isinstance(S, list) else S
    F = [f for f in F if f.get('sede') in S and not S[f['sede']].get('oculta')]
    try:
        estado = json.load(open(ESTADO, encoding='utf-8'))
    except (OSError, ValueError):
        estado = None
    ids = sorted({f['id'] for f in F})
    if estado is None:  # primera vez: se toma lo que hay como ya visto
        json.dump({'vistas': ids, 'fecha': HOY}, open(ESTADO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('avisos.py: primera corrida, guardé %d funciones como vistas. No mando nada.' % len(ids))
        return
    vistas = set(estado.get('vistas', []))
    nuevas = sorted([f for f in F if f['id'] not in vistas], key=lambda f: (f['fecha'], f.get('hora') or '99'))
    print('avisos.py: %d funciones nuevas desde la última corrida.' % len(nuevas))
    if not KEY:
        print('avisos.py: falta BREVO_API_KEY.')
        sys.exit(1)

    lista = None
    for off in range(0, 500, 50):
        ls = brevo('GET', '/contacts/lists?limit=50&offset=%d' % off).get('lists', [])
        lista = next((l['id'] for l in ls if l.get('name') == LISTA), None)
        if lista or len(ls) < 50:
            break
    contactos = []
    if lista:
        off = 0
        while True:
            r = brevo('GET', '/contacts/lists/%d/contacts?limit=500&offset=%d' % (lista, off))
            cs = r.get('contacts', [])
            contactos += cs
            off += len(cs)
            if len(cs) < 500:
                break
    print('avisos.py: %d personas con avisos.' % len(contactos))

    enviados, resumen = 0, []
    for c in contactos:
        email = (c.get('email') or '').lower()
        if not email or c.get('emailBlacklisted') or (SOLO and email != SOLO):
            continue
        a = c.get('attributes') or {}
        sig = {'sedes': partir(a.get('SIGUE_SEDES')), 'directores': partir(a.get('SIGUE_DIRECTORES')), 'ciclos': partir(a.get('SIGUE_CICLOS'))}
        suyas = [f for f in nuevas if coincide(f, sig)]
        if not suyas:
            continue
        resumen.append('- %s: %d (%s)' % (email.split('@')[0][:2] + '…@' + email.split('@')[-1], len(suyas), ', '.join(f['titulo'] for f in suyas[:4])))
        if PRUEBA:
            continue
        try:
            brevo('POST', '/smtp/email', mail(email, suyas[:40], sig, S, a.get('AVISOS_LINK') or ''))
            enviados += 1
            time.sleep(0.3)
        except urllib.error.HTTPError as e:
            print('avisos.py: no pude mandarle a', email, '-', e.code, e.read()[:200])

    if not PRUEBA and not SOLO:
        todas = {f.get('id') for f in json.load(open(os.path.join(ROOT, 'public', 'data', 'funciones.json'), encoding='utf-8'))}
        json.dump({'vistas': sorted((vistas | set(ids)) & todas), 'fecha': HOY}, open(ESTADO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    txt = '## Avisos\n\n%d funciones nuevas · %d personas con avisos · %d mails %s.\n\n%s\n' % (
        len(nuevas), len(contactos), len(resumen) if PRUEBA else enviados, 'por mandar (prueba)' if PRUEBA else 'enviados', '\n'.join(resumen))
    print(txt)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8').write(txt)


if __name__ == '__main__':
    main()
