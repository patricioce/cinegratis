# CINE GRATIS · cinegratis.com.ar

Agenda de cine gratis en Buenos Aires y el conurbano.

## Cómo está armado
- `public/index.html`: la web entera (HTML, estilos y JavaScript).
- `public/data/funciones.json`: las funciones. Cada una: `id`, `fecha` (AAAA-MM-DD), `hora` (HH:MM o vacío), `titulo`, `director`, `extra`, `ciclo`, `sede` (clave de sedes.json), `entrada` (`libre`, `reserva`, `retiro` o `gorra`), `sinopsis`, `fuente`, `foto`, `credito_foto`, `trailer`.
- `public/data/sedes.json`: las sedes. Clave → `n` nombre, `b` barrio, `z` zona (`CABA` o `Conurbano`), `d` dirección, `e` cómo se entra, `u` link.
- `public/data/elegidas.json`: la elegida de cada día. Fecha → [id de la función, texto].
- `scripts/build.py`: genera `calendario.ics`, `calendario-caba.ics` y `calendario-conurbano.ics`. Netlify lo corre en cada publicación.

## Cómo se actualiza
Los jueves, la tarea programada de Claude revisa las fuentes, actualiza la planilla y reescribe los tres archivos de `public/data/`. Al subir el cambio a GitHub, Netlify publica solo.

## Formularios
Netlify Forms: `sumar-funcion` (sedes), `newsletter` (suscripciones, hasta pasarlas a Brevo) y `aviso-cambio` (correcciones). Se ven en Netlify → Forms.
