# CINE GRATIS · cinegratis.com.ar

Agenda de cine gratis en Buenos Aires y el conurbano.

## Cómo está armado
- `public/index.html`: la web entera (HTML, estilos y JavaScript).
- `public/data/funciones.json`: las funciones. Cada una: `id`, `fecha` (AAAA-MM-DD), `hora` (HH:MM o vacío), `titulo`, `director`, `extra`, `ciclo`, `sede` (clave de sedes.json), `entrada` (`libre`, `reserva`, `retiro` o `gorra`), `sinopsis`, `fuente`, `foto`, `credito_foto`, `trailer`.
- `public/data/sedes.json`: las sedes. Clave → `n` nombre, `b` barrio, `z` zona (`CABA` o `Conurbano`), `d` dirección, `e` cómo se entra, `u` link.
- `public/data/elegidas.json`: la elegida de cada día. Fecha → [id de la función, texto].
- `scripts/build.py`: genera `calendario.ics`, `calendario-caba.ics` y `calendario-conurbano.ics`, y las páginas para compartir `public/f/CÓDIGO/` (vista previa con título, fecha y foto en WhatsApp y redes). Cloudflare Pages lo corre en cada publicación.
- `public/og.png`: imagen general para compartir el sitio.

## Cómo se actualiza
Los jueves, la tarea programada de Claude revisa las fuentes, actualiza la planilla y reescribe los tres archivos de `public/data/`. Al subir el cambio a GitHub, Cloudflare Pages publica solo.

## Hosting
Cloudflare Pages, conectado a este repo (rama `main`).
- Build command: `python3 scripts/fotos.py && python3 scripts/build.py`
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
- `public/data/sedes.json`: lista de sedes (`id`, `n`, `b`, `z`, `d`, `e`, `u`).

### La sala (diseño con proyector)
La web arranca con las luces prendidas (versión clara). Cuando la primera película llega al haz del proyector, la sala se oscurece; al llegar al "Fin", se vuelven a prender. El punto de luz arriba a la derecha prende y apaga el proyector, y el navegador de cada visitante recuerda su elección.

Desde el panel (Textos y secciones) se puede:
- Apagar el efecto del proyector entero, la cuenta regresiva de entrada, los estados en vivo ("Proyectando ahora", "en 40 min", "Terminó"), el cambio de rollo, el "Fin" con créditos y el botón "Compartir".
- Elegir cómo arranca la luz: automática, siempre prendida o siempre apagada.
- Editar la frase que explica el proyector, el talón de la entrada de la newsletter, la página de sedes, el "Fin" y la página de error.

En cada función: `suspendida` la deja en la agenda en negro con el sello "Suspendida" (y en los calendarios figura como cancelada); `duracion` (minutos) sirve para saber cuándo termina.
