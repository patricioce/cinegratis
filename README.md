# CINE GRATIS · cinegratis.com.ar

Agenda de cine gratis en Buenos Aires y el conurbano.

## Cómo está armado
- `public/index.html`: la web entera (HTML, estilos y JavaScript).
- `public/data/funciones.json`: las funciones. Cada una: `id`, `fecha` (AAAA-MM-DD), `hora` (HH:MM o vacío), `titulo`, `director`, `extra`, `ciclo`, `sede` (clave de sedes.json), `entrada` (`libre`, `reserva`, `retiro` o `gorra`), `sinopsis`, `fuente`, `foto`, `credito_foto`, `trailer`.
- `public/data/sedes.json`: las sedes. Clave → `n` nombre, `b` barrio, `z` zona (`CABA` o `Conurbano`), `d` dirección, `e` cómo se entra, `u` link.
- `public/data/elegidas.json`: la elegida de cada día. Fecha → [id de la función, texto].
- `scripts/build.py`: genera `calendario.ics`, `calendario-caba.ics` y `calendario-conurbano.ics`, las páginas para compartir `public/f/CÓDIGO/` (vista previa con título, fecha y foto en WhatsApp y redes) y las páginas para buscadores: `/sedes/`, `/sedes/CÓDIGO/` (próximas funciones, aviso de temporada y archivo de cada sede), `/archivo/` (todas las funciones pasadas, por mes), `/director/SLUG/` y `/directores/` (cada director con dos o más películas en la agenda; los nombres compartidos se separan por coma o «y», y «Varios» no cuenta), `/aire-libre/` (cine al aire libre: funciones marcadas y ciclos de la temporada, de `public/data/aire-libre.json`), `/pelicula/SLUG/` (una página por película con todas sus funciones, sinopsis, foto, cómo se entra y datos estructurados; queda publicada aunque la película ya haya pasado) y `sitemap.xml`. Todos los listados enlazan a la página de cada película; `/f/CÓDIGO/` sigue sirviendo para compartir, con la página de la película como canónica. En Cloudflare (o con `--prerender`) también escribe en la portada la cartelera de los próximos días y los eventos en formato schema.org, para que Google y las vistas previas no vean "Cargando la cartelera…". Cloudflare Pages lo corre en cada publicación. Esas páginas no se suben al repositorio.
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
- **El Impuntual:** después de actualizar la cartelera, escribí en `public/data/impuntual-tuits.json` los tuits de los próximos 7 días (mañana, recordatorio y noche de cada día, y los jueves un hilo con la semana), siguiendo la sección "El Impuntual" de este README y las perillas de `public/data/impuntual.json`. Mañana y recordatorio van con estado `listo`; noche, hilo y extra, con `a revisar`. No pises los tuits que ya están escritos para esos días.
- **Cine al aire libre (de diciembre a marzo):** buscá ciclos gratis al aire libre en CABA y el conurbano (Parque de la Memoria, patio de la Casa Nacional del Bicentenario, plaza de la Usina del Arte, Jardín Botánico, plazas y parques de los municipios). Cargá cada función con `aire_libre: true` (o la sede con `aire_libre: true` si es un parque o una plaza) y actualizá la lista `ciclos` de `public/data/aire-libre.json`: estado `confirmado` con fechas cuando salga la programación, `terminado` cuando pase. Todo eso arma la página `/aire-libre/`.
- No toques `scripts/fotos-cache.json` y no uses `[skip ci]` en el commit de la revisión.
- Mantené `funciones.json` con sangría de 2 espacios y agregá las funciones nuevas al final.

## Fuentes caídas

La acción de GitHub **Fuentes** (`.github/workflows/fuentes.yml`) corre los martes y revisa la web de cada sede y la fuente de cada función próxima (`scripts/fuentes.py`). Si alguna se cayó, abre un aviso en la pestaña Issues del repositorio (GitHub lo manda por mail) y lo cierra solo cuando todo vuelve a andar. Las páginas que rechazan a los robots se listan aparte, sin alarma.

## Avisame

Cualquiera puede seguir sedes, directores y ciclos y recibir un mail los jueves a la tarde cuando aparece algo nuevo de eso.
- En el sitio: botón "Avisame" en cada sede y cada película, y la página `#avisos` para elegir varios.
- `functions/api/avisos.js`: recibe el pedido y manda un mail para confirmar (no se guarda nada hasta el clic). Al confirmar, guarda en Brevo: lista "CINE GRATIS · Avisos" y atributos `SIGUE_SEDES`, `SIGUE_DIRECTORES`, `SIGUE_CICLOS`. Cada mail trae un link firmado a "Mis avisos" (guardado en el atributo `AVISOS_LINK`) para cambiar lo que se sigue o darse de baja. Si la persona marca la casilla, también entra a la lista de la carta de los jueves.
- `scripts/avisos.py` y la acción **Avisos** (`.github/workflows/avisos.yml`): los jueves 17:13 cruzan las funciones nuevas con lo que sigue cada persona y mandan un solo mail por persona, solo si hay coincidencias. `scripts/avisos-estado.json` guarda qué funciones ya se avisaron: no lo toques. La acción necesita el secreto `BREVO_API_KEY` en GitHub. Para probar sin mandar nada: Actions → Avisos → Run workflow con `prueba`.

## El Impuntual

El bot de CINE GRATIS en X, Bluesky y Threads. Un porteño de humor seco y algo literario que llega tarde a todo menos a las funciones, y que no usa puntos.

**Cómo escribe**
- En minúscula y sin ningún signo que lleve puntos: ni `.` ni `:` ni `;` ni `…` ni `¿?` ni `¡!`. El remate va en una línea aparte. `scripts/impuntual.py` borra esos signos solo antes de publicar, por las dudas.
- Muy corto: una línea con el dato y una con el remate. Ej.: `a las 20 y media el viaje en el york` / `el colectivo no espera y la película tampoco`.
- **Todo tuit que nombra una función dice a qué hora es**, en palabras: `a las 18`, `a las 20 y media`, `a las 14 y 20`. Si falta, la página /impuntual/ lo marca.
- Se declara bot. Se ríe de sí mismo (llega tarde, no usa relojes) y de las películas, nunca del público ni de las sedes. Sin emojis, sin hashtags, sin links. Nunca cuenta finales. Nada de política partidaria.
- Perillas (0 a 10, en el panel): canchero, literario, seco, picante, audacia, tardanza (cuánto habla de llegar tarde) y tuits por día.

**Cómo funciona**
- `public/data/impuntual-tuits.json` (panel: **El Impuntual · tuits**): los tuits escritos. Momentos: `mañana` (9:07, la elegida de hoy), `recordatorio` (1 h 30 antes de la elegida), `noche` (22:31, la elegida de mañana), `hilo` (10:13, partes separadas por una línea `---`) y `extra` (a la `hora` que diga). Estados: `listo` sale solo; `a revisar` espera; `descartado` no sale.
- `public/data/impuntual.json` (panel: **El Impuntual · ajustes**): prendido o apagado, perillas, horarios, qué momentos salen solos con la versión automática, los remates de esa versión y cómo nombra cada sede.
- Si un momento no tiene tuit escrito, sale una versión automática con la elegida, su hora y un remate del banco.
- Bluesky y Threads: la acción **Impuntual** (`.github/workflows/impuntual.yml`) corre cada 20 minutos, publica lo que ya es hora y está `listo`, y anota lo publicado en `scripts/impuntual-estado.json` (no lo toques) con un commit `[skip ci]`. Necesita los secretos `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD` y `THREADS_TOKEN`. El token de Threads vence a los 60 días: hay que renovarlo.
- X: su API es paga, así que se publica a mano desde **cinegratis.com.ar/impuntual/**, que muestra la cola con un botón "Publicar en X" por tuit (abre X con el texto escrito). La cola se arma en cada publicación del sitio (`scripts/build.py`).
- Para ver la cola en la compu: `python3 scripts/impuntual.py` (o con una fecha: `python3 scripts/impuntual.py 2026-12-16`).

## Medición y dominio

- Todas las páginas (la portada y las que arma `scripts/build.py`) llevan el código de Cloudflare Web Analytics (`BEACON` en build.py).
- `functions/_middleware.js` redirige con 301 `cinegratis.pages.dev` y `www.cinegratis.com.ar` a `cinegratis.com.ar`; las vistas previas (`xxxx.cinegratis.pages.dev`) no se tocan.
