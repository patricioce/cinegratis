"""Revisa que las páginas de donde sale la agenda sigan funcionando.

Lo corre la acción de GitHub "Fuentes" (.github/workflows/fuentes.yml) todos
los martes, con tiempo para arreglar algo antes de la revisión del jueves.
Revisa la web de cada sede (sedes.json) y la fuente de cada función próxima
(funciones.json). Escribe el informe en fuentes-informe.md, que la acción usa
para abrir o actualizar un aviso ("issue") en GitHub, que llega por mail.

- Caída: la página no existe (404, 410), da error del servidor (5xx) o no
  responde en dos intentos.
- No se pudo verificar: el sitio rechaza a los robots (401, 403, 429). No es
  necesariamente un problema, pero conviene mirarla a mano.
"""
import datetime, json, os, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/124.0 Safari/537.36 cinegratis.com.ar')
HOY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date().isoformat()


def probar(url):
    ultimo = ''
    for intento in range(2):
        for metodo in ('HEAD', 'GET'):
            try:
                req = urllib.request.Request(url, method=metodo, headers={'User-Agent': UA, 'Accept-Language': 'es-AR,es'})
                with urllib.request.urlopen(req, timeout=20) as r:
                    return 'ok', r.status
            except urllib.error.HTTPError as e:
                if e.code in (405, 501) and metodo == 'HEAD':
                    continue  # el servidor no acepta HEAD: probamos con GET
                if e.code in (401, 403, 429):
                    return 'bloqueada', e.code
                if e.code in (404, 410):
                    return 'caida', e.code
                ultimo = 'error %d' % e.code
            except Exception as e:  # sin respuesta, DNS, certificado
                ultimo = type(e).__name__
                break
        time.sleep(3)
    return 'caida', ultimo


def main():
    S = json.load(open(os.path.join(ROOT, 'public', 'data', 'sedes.json'), encoding='utf-8'))
    S = S if isinstance(S, list) else [dict(id=k, **v) for k, v in S.items()]
    F = json.load(open(os.path.join(ROOT, 'public', 'data', 'funciones.json'), encoding='utf-8'))
    nombre = {s.get('id'): s.get('n', s.get('id')) for s in S}
    urls = {}
    for s in S:
        if not s.get('oculta') and str(s.get('u') or '').startswith('http'):
            urls.setdefault(s['u'], set()).add('web de ' + s.get('n', s['id']))
    for f in F:
        if f.get('oculta') or f.get('fecha', '') < HOY or not str(f.get('fuente') or '').startswith('http'):
            continue
        urls.setdefault(f['fuente'], set()).add('fuente de "%s" (%s, %s)' % (f['titulo'], f['fecha'], nombre.get(f.get('sede'), f.get('sede'))))

    caidas, bloqueadas = [], []
    for url, usos in sorted(urls.items()):
        estado, detalle = probar(url)
        if estado == 'caida':
            caidas.append((url, detalle, usos))
        elif estado == 'bloqueada':
            bloqueadas.append((url, detalle, usos))
        print(estado, detalle, url)

    def lista(items):
        out = ''
        for url, detalle, usos in items:
            usos = sorted(usos)
            out += '- %s (%s)\n  Se usa como: %s%s\n' % (url, detalle, '; '.join(usos[:4]), ' y %d más' % (len(usos) - 4) if len(usos) > 4 else '')
        return out

    txt = 'Revisión del %s: %d páginas revisadas.\n\n' % (HOY, len(urls))
    if caidas:
        txt += '### Caídas (%d)\n\nHay que buscar el link nuevo o la fuente nueva antes del jueves.\n\n' % len(caidas) + lista(caidas) + '\n'
    if bloqueadas:
        txt += '### No se pudieron verificar (%d)\n\nEl sitio rechaza a los robots. Probablemente andan, pero conviene abrirlas a mano.\n\n' % len(bloqueadas) + lista(bloqueadas) + '\n'
    if not caidas and not bloqueadas:
        txt += 'Todas las fuentes responden.\n'
    with open(os.path.join(ROOT, 'fuentes-informe.md'), 'w', encoding='utf-8') as fh:
        fh.write(txt)
    resumen = os.environ.get('GITHUB_STEP_SUMMARY')
    if resumen:
        with open(resumen, 'a', encoding='utf-8') as fh:
            fh.write('## Fuentes\n\n' + txt)
    with open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a') as fh:
        fh.write('caidas=%d\n' % len(caidas))
    print('Caídas: %d · sin verificar: %d · revisadas: %d' % (len(caidas), len(bloqueadas), len(urls)))


if __name__ == '__main__':
    main()
    sys.exit(0)
