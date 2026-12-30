# Redes: publicación programada sin IA

Publica en Instagram (y las historias en Instagram y Facebook) lo que Felipe ya aprobó, a la hora,
**sin usar Claude ni gastar tokens**. Facebook se sigue programando en Meta al aprobar cada pieza.

## Cómo funciona
- `cola/<id>.json`: una publicación. Hora en UTC (`cuando`), `controles` y `acciones`:
  - `planilla`: slugs que tienen que estar habilitados para redes (`permitidas.json`, copia de la planilla de Felipe).
  - `libre`: `{slug, desde, hasta}` (hasta = día de salida). Si alguna noche se ocupó, NO se publica.
  - `precios`: `{slug, desde, hasta, total, tolerancia_pct}`. Si el precio se movió más del 3%, NO se publica.
  - `si_falla_borrar_fb`: lo programado en Facebook para esa pieza, que se borra si un control la frena.
  - acciones: `ig_foto`, `ig_carrusel`, `ig_reel`, `historia` (archivos en `media/`).
- `publicador.py`: hace los controles y publica. `estado.json` guarda lo que ya salió (nada sale dos veces;
  además compara con las últimas publicaciones de Instagram).
- `.github/workflows/redes.yml`: corre el publicador. Lo despierta **Supabase a la hora exacta**
  (`supabase.sql`: pg_cron cada 2 min sobre la tabla `redes_disparos`). El reloj propio de GitHub es solo respaldo
  (corre con horas de demora). Una pieza con más de 6 h de atraso no sale sola.
- Si algo falla o queda frenado, la corrida termina en rojo y GitHub le manda un mail a Felipe.

## Para cargar una pieza nueva
1. `python3 phpunta-backend/docs/redes/planilla.py <slugs>` (regla de Felipe) y regenerar `permitidas.json`.
2. Archivos en `media/<id>/`, el JSON en `cola/`, y la hora en Supabase:
   `insert into redes_disparos (id, cuando) values ('<id>', '<hora UTC>');`
3. `python3 redes/publicador.py --prueba` (no publica nada) y push a `main`.

## Secretos (nunca en el repo)
- GitHub › Settings › Secrets › Actions: `META_TOKEN` (token de Meta con la página Premium Host Punta y su Instagram).
- Supabase › Vault: `github_redes_token` (token de GitHub con "Actions: Read and write" sobre este repo).

## Respaldo manual
`python3 redes/publicador.py --id <id> --ya` desde una sesión de Claude con la conexión de Meta (sin META_TOKEN).

## Herramientas para armar piezas (`herramientas/`)
- `reel.py`: reel vertical desde un guion (video + fotos + voz por frases + música + textos en zona segura).
- `carrusel_mapa.py`: carrusel "en el mapa" con la costa real y una placa por propiedad.
- `foto_linea.py`: foto con una sola línea, o historia partida en dos para que respondan.
- `carrusel_presupuesto.js`: carrusel "¿Qué te da tu presupuesto?" (misma semana, tres propiedades) + historia; cotiza en el momento.
- `historia_dia.js`: historias diarias de propiedades libres, con tres formatos (momento, cuenta por persona, pregunta). Molde: `guiones/historias-enero.json`.
- `guiones/`: el guion de cada pieza ya hecha (sirve de molde). `estado_voces.json`: a qué voz le toca.

## Historias: siempre 1080x1920 (30-dic-2026)
Una historia con la portada del post (1080x1350) sale agrandada y con los costados cortados: pasó con Redemption y Fin de año.
El publicador ya no la deja salir y avisa por mail desde 48 h antes. Para hacer la historia de un post: `herramientas/historia_foto.js`
(desde la foto original, lo mejor) o `herramientas/historia_de_post.js` (si arriba hay cielo o fondo liso).
