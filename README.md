# CINE GRATIS · cinegratis.com.ar

Agenda de cine gratis en Buenos Aires y el conurbano.

## Cómo está armado
- `plantilla/index.html`: la página base (estilos, encabezado, formularios que Netlify detecta). No se publica tal cual: el build la usa de molde.
- `public/app.js`: toda la lógica. En el navegador arma la agenda, los filtros, «Cerca mío» y los formularios; al publicar, la misma lógica escribe las páginas ya armadas.
- `public/data/funciones.json`: las funciones. Cada una: `id`, `fecha` (AAAA-MM-DD), `hora` (HH:MM o vacío), `titulo`, `director`, `extra`, `ciclo`, `sede` (clave de sedes.json), `entrada` (`libre`, `reserva`, `retiro` o `gorra`), `sinopsis`, `fuente`, `foto`, `credito_foto`, `trailer`.
  Campos opcionales: `estado` (`suspendida` o `cambio`), `nota` (qué cambió o por qué se suspendió) y `sorpresa: true` (cuando la sede no anuncia la película, como el Cineclub Florida; el título va «Película sorpresa»).
- `public/data/sedes.json`: las sedes. Clave → `n` nombre, `b` barrio, `z` zona (`CABA` o `Conurbano`), `d` dirección, `e` cómo se entra, `u` link, `ul` texto del link (opcional), `lat` y `lng` coordenadas (para el mapa y «Cerca mío»).
- `public/data/elegidas.json`: la elegida de cada día. Fecha → [id de la función, texto].
- `netlify/functions/suscribir.mjs`: anota correos en la lista CINE GRATIS de Brevo y le contesta al sitio si salió bien.

## Qué pasa al publicar (`netlify.toml`)
1. `scripts/fotos.py` completa fotos y tráileres desde TMDB (necesita `TMDB_TOKEN` en Netlify).
2. `scripts/build.py`:
   - corre `scripts/check.py`: si hay **errores** en los datos (sede inexistente, fecha mal escrita, id repetido…), frena y Netlify deja online la versión anterior. Los **avisos** (sin foto, sin hora, días vacíos) no frenan;
   - genera `calendario.ics`, `calendario-caba.ics`, `calendario-conurbano.ics` y uno por función (`/f/<id>/funcion.ics`);
   - genera las imágenes para compartir (`scripts/og.py`, con Pillow; tipografías en `scripts/fonts/`);
   - arma las páginas con la cartelera escrita (`scripts/prerender.js`, con Node): inicio, `/f/<id>/`, `/sede/<clave>/`, `/sedes/`, `/calendario/`, `/sumar/`, `/como-funciona/`, `404.html` y `sitemap.xml`. Cada función tiene sus datos para Google (schema.org `ScreeningEvent`).
Todo eso se genera al publicar y no se sube a GitHub (ver `.gitignore`).

Para probar en la compu: `python3 scripts/build.py` y después `python3 -m http.server -d public`.

## Cómo se actualiza
Los jueves, la tarea programada de Claude revisa las fuentes, actualiza la planilla y reescribe los tres archivos de `public/data/`. Antes de subir, corre `python3 scripts/check.py` y `python3 scripts/build.py`. Al subir el cambio a GitHub, Netlify publica solo.

## Formularios
Netlify Forms: `sumar-funcion` (sedes), `newsletter` (copia de cada suscripción) y `aviso-cambio` (correcciones). Se ven en Netlify → Forms. Funcionan también sin JavaScript.

## Variables en Netlify
- `TMDB_TOKEN`: fotos y tráileres.
- `BREVO_API_KEY` (recomendada): con ella las suscripciones van por la API de Brevo y el sitio sabe con certeza si salieron bien. `BREVO_LIST_ID` es opcional (por defecto, 25 = lista «CINE GRATIS»). Sin la clave, la función usa el formulario de Brevo de siempre.
