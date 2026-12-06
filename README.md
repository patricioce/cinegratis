# CINE GRATIS · cinegratis.com.ar

Agenda de cine gratis en Buenos Aires y el conurbano.

## Cómo está armado
- `public/index.html`: la web entera (HTML, estilos y JavaScript).
- `public/data/funciones.json`: las funciones. Cada una: `id`, `fecha` (AAAA-MM-DD), `hora` (HH:MM o vacío), `titulo`, `director`, `extra`, `ciclo`, `sede` (clave de sedes.json), `entrada` (`libre`, `reserva`, `retiro` o `gorra`), `sinopsis`, `fuente`, `foto`, `credito_foto`, `trailer`.
- `public/data/sedes.json`: las sedes. Clave → `n` nombre, `b` barrio, `z` zona (`CABA` o `Conurbano`), `d` dirección, `e` cómo se entra, `u` link.
- `public/data/elegidas.json`: la elegida de cada día. Fecha → [id de la función, texto].
- `scripts/build.py`: genera `calendario.ics`, `calendario-caba.ics` y `calendario-conurbano.ics`, las páginas para compartir `public/f/CÓDIGO/` (vista previa con título, fecha y foto en WhatsApp y redes) y las páginas para buscadores: `/sedes/`, `/sedes/CÓDIGO/` (próximas funciones, aviso de temporada y archivo de cada sede), `/archivo/` (todas las funciones pasadas, por mes) y `sitemap.xml`. En Cloudflare (o con `--prerender`) también escribe en la portada la cartelera de los próximos días y los eventos en formato schema.org, para que Google y las vistas previas no vean "Cargando la cartelera…". Cloudflare Pages lo corre en cada publicación. Esas páginas no se suben al repositorio.
- Dentro del sitio: `#sede-CÓDIGO` es la página de cada sede y `#archivo` el archivo de funciones pasadas.
- `public/og.png`: imagen general para compartir el sitio.

## Cómo se actualiza
Los jueves, la tarea programada de Claude revisa las fuentes, actualiza la planilla y reescribe los tres archivos de `public/data/`. Al subir el cambio a GitHub, Cloudflare Pages publica solo.

## Hosting
Cloudflare Pages, conectado a este repo (rama `main`).
- Build command: `python3 scripts/fotos.py && python3 scripts/build.py`
- El plan gratis permite 500 publicaciones por mes (cada push a `main` es una). Un commit cuyo mensaje incluye `[skip ci]` no publica.
- Build output directory: `public`
- Variables: `TMDB_TOKEN` (fotos y tráileres) y `BREVO_API_KEY` (correo de los formularios).
- `public/_headers`: encabezados de los calendarios y los datos.

## Formularios
`functions/api/form.js` recibe `sumar-funcion` (sedes) y `aviso-cambio` (correcciones) y los manda por correo a hola@cinegratis.com.ar con Brevo. La newsletter va directo al formulario de Brevo.

## Panel de control

El sitio se edita desde Pages CMS (https://app.pagescms.org, entrando con GitHub). La configuración está en `.pages.yml`, que se genera con `python3 scripts/panel.py` (correrlo cada vez que se agrega una sede).

- `public/data/sitio.json`: textos, aviso destacado e interruptores de cada sección.
- `public/data/funciones.json`: lista de funciones. `oculta: true` la saca del sitio; `manual: true` hace que la revisión automática no la toque.
- `public/data/elegidas.json`: lista de elegidas (`fecha`, `funcion`, `texto`, `fijada`).
- `public/data/sedes.json`: lista de sedes (`id`, `n`, `b`, `z`, `d`, `e`, `u`, `temporada`). `temporada` es el aviso que se muestra cuando la sede no tiene funciones (ej. "Vuelve en marzo").
- `public/data/fotos-pendientes.json`: sección **Fotos pendientes** del panel. Lista las funciones próximas sin foto; subís una imagen (queda en `public/img/`) o pegás un link, y al publicarse la foto pasa a la función.

### La sala (diseño con proyector)
La web arranca con las luces prendidas (versión clara). Cuando la primera película llega al haz del proyector, la sala se oscurece; al llegar al "Fin", se vuelven a prender. El punto de luz arriba a la derecha prende y apaga el proyector, y el navegador de cada visitante recuerda su elección.

Desde el panel (Textos y secciones) se puede:
- Apagar el efecto del proyector entero, los estados en vivo ("Proyectando ahora", "en 40 min", "Terminó"), el cambio de rollo, el "Fin" con créditos y el botón "Compartir".
- Elegir cómo arranca la luz: automática, siempre prendida o siempre apagada.
- Editar la frase que explica el proyector, el talón de la entrada de la newsletter, la página de sedes, el "Fin" y la página de error.

En cada función: `suspendida` la deja en la agenda en negro con el sello "Suspendida" (y en los calendarios figura como cancelada); `duracion` (minutos) sirve para saber cuándo termina.

## Fotos

`scripts/fotos.py` completa foto y tráiler de cada función que no los tenga, en este orden:
1. La memoria de fotos (`scripts/fotos-cache.json`): lo que ya se encontró antes, así no se vuelve a buscar.
2. TMDB (con reglas estrictas para no poner la foto de otra película).
3. La imagen que publicó la página del evento (`og:image`), solo si esa página es de esa función y no un listado de varias.

Lo corren Cloudflare Pages en cada publicación y la acción de GitHub **Fotos** (`.github/workflows/fotos.yml`), que se dispara sola cuando cambia `funciones.json` y guarda en el repo lo que encontró, con un commit `[skip ci]` que no gasta otra publicación. La acción necesita el secreto `TMDB_TOKEN` en GitHub (Settings → Secrets and variables → Actions). El resumen de cada corrida, en la pestaña Actions, lista las funciones próximas que siguen sin foto.

Las búsquedas tienen un tope de 8 minutos por corrida, para que el build nunca se acerque al límite de 20 minutos de Cloudflare. Lo que no se encontró se vuelve a buscar cada 14 días.

## Reglas extra para la revisión de los jueves

Estas reglas completan las de la tarea programada; si alguna choca, mandan estas.
- **Todas las funciones tienen que salir con foto.** Para las que TMDB no va a tener (cortos, estrenos argentinos recientes, programas y ciclos), buscá la imagen oficial de la sede, de la distribuidora, del festival o del ciclo, y cargala en `foto` con su `credito_foto`. En el resumen final, listá las funciones próximas que quedaron sin foto.
- **Exhibición continua:** si la fuente oficial da días de la semana y horarios para el mes (ej. "miércoles a domingo, 14:20, 16:30 y 18:40" en la nota de diciembre), cargá una función por cada día del período con el primer horario en `hora` y los demás en `extra` ("también 16:30 y 18:40").
- **CC Borges:** las entradas de cine se retiran en persona y son gratis (`entrada: retiro`). La fuente es la nota mensual "Cine en [mes]" de argentina.gob.ar.
- **Sedes y festivales nuevos (dic. 2026):** Casa de la Provincia de Buenos Aires (Cine Continuado, martes y viernes 15 h, marzo a noviembre), Museo Etnográfico, Espacio Memoria y Casa por la Identidad (ex ESMA), Centro Cultural Haroldo Conti, Museo de la Reconquista (Tigre), Espacio INCAA Quilmes, FIC.UBA, Cinemigrante. Están en la planilla, hojas Sedes y Festivales.
- No toques `scripts/fotos-cache.json` y no uses `[skip ci]` en el commit de la revisión.
- Mantené `funciones.json` con sangría de 2 espacios y agregá las funciones nuevas al final.

## Fuentes caídas

La acción de GitHub **Fuentes** (`.github/workflows/fuentes.yml`) corre los martes y revisa la web de cada sede y la fuente de cada función próxima (`scripts/fuentes.py`). Si alguna se cayó, abre un aviso en la pestaña Issues del repositorio (GitHub lo manda por mail) y lo cierra solo cuando todo vuelve a andar. Las páginas que rechazan a los robots se listan aparte, sin alarma.

## Avisame

Cualquiera puede seguir sedes, directores y ciclos y recibir un mail los jueves a la tarde cuando aparece algo nuevo de eso.
- En el sitio: botón "Avisame" en cada sede y cada película, y la página `#avisos` para elegir varios.
- `functions/api/avisos.js`: recibe el pedido y manda un mail para confirmar (no se guarda nada hasta el clic). Al confirmar, guarda en Brevo: lista "CINE GRATIS · Avisos" y atributos `SIGUE_SEDES`, `SIGUE_DIRECTORES`, `SIGUE_CICLOS`. Cada mail trae un link firmado a "Mis avisos" (guardado en el atributo `AVISOS_LINK`) para cambiar lo que se sigue o darse de baja. Si la persona marca la casilla, también entra a la lista de la carta de los jueves.
- `scripts/avisos.py` y la acción **Avisos** (`.github/workflows/avisos.yml`): los jueves 17:13 cruzan las funciones nuevas con lo que sigue cada persona y mandan un solo mail por persona, solo si hay coincidencias. `scripts/avisos-estado.json` guarda qué funciones ya se avisaron: no lo toques. La acción necesita el secreto `BREVO_API_KEY` en GitHub. Para probar sin mandar nada: Actions → Avisos → Run workflow con `prueba`.
