"""Genera .pages.yml, la configuración del panel de control (Pages CMS).

Correlo cada vez que se agregue una sede a public/data/sedes.json, para que
aparezca en la lista desplegable de sedes del panel:

    python3 scripts/panel.py

El archivo se escribe en JSON, que también es YAML válido.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEDES = json.load(open(os.path.join(ROOT, 'public', 'data', 'sedes.json'), encoding='utf-8'))
if isinstance(SEDES, dict):
    SEDES = [dict(id=k, **v) for k, v in SEDES.items()]


def F(name, label, type_='string', **kw):
    d = {'name': name, 'label': label, 'type': type_}
    d.update(kw)
    return d


def B(name, label, **kw):
    return F(name, label, 'boolean', **kw)


def obj(name, label, fields):
    return {'name': name, 'label': label, 'type': 'object', 'fields': fields}


DATE = {'format': 'yyyy-MM-dd'}

sitio = {
    'name': 'sitio', 'label': 'Textos y secciones', 'type': 'file', 'path': 'public/data/sitio.json',
    'fields': [
        F('contacto', 'Correo de contacto'),
        F('instagram', 'Usuario de Instagram (sin @)'),
        obj('aviso', 'Aviso destacado arriba de todo', [
            B('activo', 'Mostrar el aviso'),
            F('texto', 'Texto del aviso', 'text', description='Una o dos oraciones. Ej.: Esta semana no hay funciones en el Borges por obras.'),
            F('link', 'Link para más info (opcional)', description='Tiene que empezar con https://'),
            F('hasta', 'Mostrar hasta (opcional)', 'date', default='', options=DATE,
              description='El aviso se apaga solo después de esta fecha.'),
        ]),
        obj('mostrar', 'Secciones (prender y apagar)', [
            B('elegida', 'La elegida del día'),
            B('newsletter', 'Recuadro de suscripción a la newsletter'),
            B('sumar', 'Formulario "Sumá tu función"'),
            B('calendarios', 'Calendarios y botones "+ calendario"'),
            B('sedes', 'Página de sedes'),
            B('aviso_cambio', 'Formulario "¿Algo cambió?" en cada película'),
            B('fotos', 'Fotos y miniaturas'),
            B('trailers', 'Tráileres'),
            B('proyector', 'Efecto del proyector y modo oscuro', description='Apagado: la web queda siempre en la versión clara, sin haz de luz.'),
            B('en_vivo', 'Estados en vivo: "Proyectando ahora", "en 40 min", "Terminó"'),
            B('rollos', 'Cambio de rollo entre días'),
            B('fin', '"Fin" y créditos al final de cada página', description='Apagado: vuelve el pie de página de texto.'),
            B('compartir', 'Botón "Compartir" en cada película'),
            B('popup', 'Invitación a suscribirse', description='Franja que sube desde abajo en la segunda o tercera página que ve cada visitante. No vuelve a salir por 30 días si la cierran, ni nunca si se suscriben.'),
        ]),
        obj('proyector', 'Proyector', [
            F('arranque', 'Cómo arranca la luz', 'select', options={'values': [
                {'value': 'auto', 'label': 'Automático: se apaga la sala cuando aparece la primera película'},
                {'value': 'prendido', 'label': 'Prendido: la web arranca en versión oscura'},
                {'value': 'apagado', 'label': 'Apagado: la web arranca en versión clara'}]},
              description='Quien visita puede prender o apagar el proyector con un click; esa elección queda guardada en su navegador.'),
        ]),
        obj('automatico', 'Automatismos', [
            B('fotos_tmdb', 'Buscar fotos y tráileres en TMDB al publicar'),
        ]),
        obj('portada', 'Portada', [
            F('bajada', 'Bajada debajo del título'),
            F('vacio', 'Mensaje cuando no hay funciones con los filtros elegidos', 'text'),
            F('guia', 'Frase que explica el proyector', 'text'),
        ]),
        obj('newsletter', 'Newsletter', [
            F('titulo', 'Título'), F('texto', 'Texto', 'text'),
            F('boton', 'Texto del botón'), F('exito', 'Mensaje al suscribirse'),
            F('talon', 'Texto del talón de la entrada'),
        ]),
        obj('popup', 'Invitación a suscribirse', [
            F('kicker', 'Rótulo chico de arriba'), F('titulo', 'Título'), F('texto', 'Texto', 'text'),
            F('boton', 'Texto del botón'), F('cerrar', 'Texto para cerrar'), F('exito', 'Mensaje al suscribirse'),
        ]),
        obj('sumar', 'Sumá tu función', [
            F('titulo', 'Título'), F('bajada', 'Bajada', 'text'), F('exito', 'Mensaje al enviar', 'text'),
        ]),
        obj('calendario', 'Página de calendarios', [
            F('titulo', 'Título'), F('bajada', 'Bajada', 'text'),
        ]),
        obj('sedes', 'Página de sedes', [
            F('titulo', 'Título'), F('bajada', 'Bajada', 'text'),
        ]),
        obj('fin', '"Fin" y créditos', [
            F('titulo', 'Palabra final'), F('programacion', 'Línea de programación', 'text'),
            F('antes', 'Línea "Antes de ir"', 'text'),
        ]),
        obj('error', 'Página de error (link roto)', [
            F('titulo', 'Título'), F('texto', 'Texto', 'text'), F('boton', 'Texto del botón'),
        ]),
        obj('pie', 'Pie de página', [
            F('texto', 'Texto', 'text'), F('creditos', 'Créditos de imágenes', 'text'),
        ]),
    ],
}

funciones = {
    'name': 'funciones', 'label': 'Funciones', 'type': 'file', 'path': 'public/data/funciones.json', 'list': True,
    'fields': [
        F('fecha', 'Fecha', 'date', required=True, options=DATE),
        F('hora', 'Hora', description='Formato 18:30. Vacío si la sede no la anunció.'),
        F('titulo', 'Película', required=True),
        F('director', 'Dirección'),
        F('extra', 'Datos extra', description='Año · país · duración · formato. Ej.: 1970 · Italia · 35 mm'),
        F('ciclo', 'Ciclo o festival'),
        F('sede', 'Sede', 'select', required=True,
          description='Si la sede no está en la lista, agregala primero en "Sedes".',
          options={'values': [{'value': s['id'], 'label': s['n']} for s in sorted(SEDES, key=lambda s: s['n'])]}),
        F('entrada', 'Entrada', 'select', required=True, options={'values': [
            {'value': 'libre', 'label': 'Entrada libre'}, {'value': 'reserva', 'label': 'Con reserva'},
            {'value': 'retiro', 'label': 'Retirar entrada'}, {'value': 'gorra', 'label': 'A la gorra'}]}),
        F('sinopsis', 'Sinopsis', 'text', description='Una o dos oraciones propias, sin copiar.'),
        F('fuente', 'Fuente (link)'),
        F('foto', 'Foto (link)', description='Vacío: el sitio la busca solo en TMDB al publicar.'),
        F('credito_foto', 'Crédito de la foto'),
        F('trailer', 'Tráiler (link de YouTube o Vimeo)'),
        F('duracion', 'Duración (minutos)', 'number', description='Para saber cuándo termina. Vacío: 110 minutos, o la que figure en "Datos extra".'),
        B('aire_libre', 'Al aire libre', description='Marcala si se proyecta afuera (patio, plaza, parque). Aparece en la página de cine al aire libre.'),
        B('suspendida', 'Función suspendida', description='Queda en la agenda, en negro y con el sello "Suspendida".'),
        B('oculta', 'Ocultar del sitio', description='La función queda guardada pero no se muestra.'),
        B('manual', 'Editada a mano', description='La revisión automática de los jueves no la toca ni la vuelve a mostrar.'),
        F('id', 'Código', description='Se usa en el link de la película (cinegratis.com.ar/#f-CÓDIGO). '
          'Si lo dejás vacío se arma solo. No lo cambies en funciones ya publicadas.'),
    ],
}

elegidas = {
    'name': 'elegidas', 'label': 'La elegida del día', 'type': 'file', 'path': 'public/data/elegidas.json', 'list': True,
    'fields': [
        F('fecha', 'Día', 'date', required=True, options=DATE),
        F('funcion', 'Código de la función', required=True,
          description='El código está en el link de la película: cinegratis.com.ar/#f-CÓDIGO'),
        F('texto', 'Texto', 'text', description='Una o dos oraciones.'),
        B('fijada', 'Fijada a mano', description='La revisión automática no la reemplaza.'),
    ],
}

sedes = {
    'name': 'sedes', 'label': 'Sedes', 'type': 'file', 'path': 'public/data/sedes.json', 'list': True,
    'fields': [
        F('id', 'Código', required=True,
          description='Corto, sin espacios ni acentos (ej.: bcn). No lo cambies en sedes que ya tienen funciones.'),
        F('n', 'Nombre', required=True),
        F('b', 'Barrio o localidad'),
        F('z', 'Zona', 'select', required=True, options={'values': ['CABA', 'Conurbano']}),
        F('d', 'Dirección'),
        F('e', 'Cómo es la entrada', 'text'),
        F('seo', 'Nombre como se busca', description='Cómo la busca la gente en Google, para el título de su página. Ej.: Cine Munro, Sala Lugones.'),
        F('texto', 'Sobre la sala', 'text', description='Dos o tres oraciones propias: qué lugar es, qué programa, cuándo conviene llegar. Aparece en la página de la sede.'),
        F('u', 'Web de la sede'),
        F('temporada', 'Aviso de temporada', 'text',
          description='Se muestra cuando la sede no tiene funciones anunciadas. Ej.: Vuelve en marzo con su ciclo de los martes.'),
        B('aire_libre', 'Sede al aire libre', description='Todas sus funciones van a la página de cine al aire libre (ej.: un parque).'),
        B('oculta', 'Apagar la sede', description='Oculta la sede y todas sus funciones del sitio, sin borrarlas.'),
    ],
}

aire_libre = {
    'name': 'aire_libre', 'label': 'Cine al aire libre', 'type': 'file', 'path': 'public/data/aire-libre.json',
    'description': 'La página cinegratis.com.ar/aire-libre/. Las funciones aparecen solas (las marcadas "Al aire libre" '
                   'y las de sedes al aire libre); acá se editan la presentación y la lista de ciclos de cada verano.',
    'fields': [
        F('intro', 'Presentación', 'text'),
        F('consejos', 'Antes de ir', 'text'),
        {'name': 'ciclos', 'label': 'Ciclos de la temporada', 'type': 'object', 'list': True, 'fields': [
            F('nombre', 'Nombre del ciclo', required=True),
            F('lugar', 'Lugar y dirección'),
            F('cuando', 'Cuándo', 'text', description='Lo que se sabe. Ej.: En febrero de 2026: sábados y domingos a las 20.'),
            F('estado', 'Estado', 'select', options={'values': ['confirmado', 'a confirmar', 'terminado']}),
            F('link', 'Link a la fuente', description='Tiene que empezar con https://'),
            F('sede', 'Código de la sede (opcional)', description='Si el ciclo es de una sede del sitio, enlaza a su página.'),
        ]},
    ],
}

pendientes = {
    'name': 'fotos', 'label': 'Fotos pendientes', 'type': 'file', 'path': 'public/data/fotos-pendientes.json', 'list': True,
    'description': 'Funciones próximas que todavía no tienen foto. Subí una imagen o pegá un link y guardá: '
                   'al publicarse, la foto pasa a la función y la fila desaparece de esta lista.',
    'fields': [
        F('titulo', 'Película', description='Solo para saber cuál es: no hace falta cambiarlo.'),
        F('fecha', 'Fecha'),
        F('sede', 'Sede'),
        F('foto', 'Subir foto', 'image', description='Horizontal, idealmente un fotograma o el afiche oficial.'),
        F('link', 'O pegá un link a la imagen', description='Tiene que empezar con https://'),
        F('credito_foto', 'Crédito de la foto', description='Quién la publicó (la sede, la distribuidora, el festival).'),
        F('id', 'Código de la función', description='No lo cambies: así se sabe a qué función va la foto.'),
    ],
}

MOMENTO = {'values': ['mañana', 'recordatorio', 'noche', 'hilo', 'extra']}
ESTADO = {'values': ['listo', 'a revisar', 'descartado']}

impuntual_tuits = {
    'name': 'impuntual_tuits', 'label': 'El Impuntual · tuits', 'type': 'file',
    'path': 'public/data/impuntual-tuits.json', 'list': True,
    'description': 'Los tuits escritos del bot. Los que dicen "listo" salen solos en Bluesky y Threads; '
                   'los "a revisar" esperan a que los pases a "listo". En X se publican a mano desde '
                   'cinegratis.com.ar/impuntual/. Si un momento no tiene tuit escrito, sale una versión automática.',
    'fields': [
        F('fecha', 'Día', 'date', required=True, options=DATE),
        F('momento', 'Momento', 'select', required=True, options=MOMENTO,
          description='mañana 9:07 · recordatorio 1 h 30 antes de la elegida · noche 22:31 (adelanto de mañana) · '
                      'hilo 10:13 · extra a la hora que pongas.'),
        F('hora', 'Hora (solo extra o hilo)', description='Formato 12:03. Vacío: la hora del momento.'),
        F('texto', 'Texto', 'text', required=True,
          description='En minúscula y sin puntos (los signos con puntos se borran solos al publicar). '
                      'Cada línea es un salto. En un hilo, separá los tuits con una línea que diga ---.'),
        F('estado', 'Estado', 'select', required=True, options=ESTADO),
        F('funcion', 'Código de la función', description='Para chequear que el tuit diga la hora correcta.'),
    ],
}

impuntual_ajustes = {
    'name': 'impuntual', 'label': 'El Impuntual · ajustes', 'type': 'file', 'path': 'public/data/impuntual.json',
    'fields': [
        B('activo', 'Prendido', description='Apagado: no sale nada solo en Bluesky ni en Threads.'),
        obj('perillas', 'Perillas de personalidad (0 a 10)', [
            F('canchero', 'Canchero', 'number', description='0 castellano neutro · 10 barra de bar porteña'),
            F('literario', 'Literario', 'number', description='0 directo · 10 cada tuit es un aforismo'),
            F('seco', 'Seco', 'number', description='0 cálido · 10 ironía mínima, remate cortante'),
            F('picante', 'Picante y opinión', 'number', description='0 informa · 10 opina fuerte y pincha'),
            F('audacia', 'Audacia al interactuar', 'number', description='0 solo menciones · 10 se mete en charlas ajenas'),
            F('tardanza', 'Cuánto habla de llegar tarde', 'number', description='0 nunca · 10 en todos los tuits'),
            F('por_dia', 'Tuits por día', 'number', description='Entre 1 y 5.'),
        ]),
        obj('automatico', 'Qué sale solo con la versión automática', [
            B('manana', 'Mañana'), B('recordatorio', 'Recordatorio'), B('noche', 'Noche'),
        ]),
        obj('horarios', 'Horarios', [
            F('manana', 'Mañana (ej. 09:07)'), F('noche', 'Noche (ej. 22:31)'), F('hilo', 'Hilo de los jueves (ej. 10:13)'),
            F('recordatorio_min', 'Recordatorio: minutos antes de la función', 'number'),
        ]),
        obj('remates', 'Remates de la versión automática', [
            F('manana', 'Mañana', 'string', list=True), F('recordatorio', 'Recordatorio', 'string', list=True),
            F('noche', 'Noche', 'string', list=True), F('vacio', 'Días sin funciones', 'string', list=True),
        ]),
        {'name': 'sedes', 'label': 'Cómo nombra cada sede', 'type': 'object', 'list': True,
         'fields': [F('sede', 'Código de la sede'), F('como', 'Cómo la nombra (ej. el borges)')]},
    ],
}

conf = {'media': {'input': 'public/img', 'output': '/img'},
        'content': [pendientes, sitio, funciones, elegidas, sedes, aire_libre, impuntual_tuits, impuntual_ajustes]}
head = ('# Panel de control de CINE GRATIS (Pages CMS: https://app.pagescms.org)\n'
        '# Generado por scripts/panel.py. Para sumar sedes a la lista desplegable,\n'
        '# editá public/data/sedes.json y corré: python3 scripts/panel.py\n')
open(os.path.join(ROOT, '.pages.yml'), 'w', encoding='utf-8').write(head + json.dumps(conf, ensure_ascii=False, indent=2) + '\n')
print('.pages.yml generado con %d sedes' % len(SEDES))
