# Tablero de canales PHPunta — cómo refrescarlo (cada lunes)

Tablero: https://claude.ai/artifact/9AGdfrvTx1FJ6D36eaEq9f  (tipo «Data», privado hasta que Felipe lo comparta)

El tablero lee UN archivo de datos (`data/tablero.json`) subido al artifact. Cada dataset del tablero
apunta a ese archivo y la página toma su sección. Refrescar = juntar datos → armar el archivo →
subirlo → apuntar los datasets al archivo nuevo. La página (`pagina/index.html`) no se toca.

Todo es de SOLO LECTURA: no cambia nada en Meta, Google, Windsor ni Supabase.

## Ventana

- Semana = los 7 días que terminan AYER (hora de Uruguay). Un lunes: lunes a domingo anterior.
- Se compara con los 7 días previos. Meta trae además 8 semanas para los gráficos.
- En los pasos de abajo: FIN = ayer, INI = FIN−6, PFIN = INI−1, PINI = PFIN−6, D30 = hoy−28.

## Paso 1 — Meta (curl, sin MCP)

```
cd tools/tablero
python3 fetch_meta.py            # o: python3 fetch_meta.py AAAA-MM-DD  (último día incluido)
```
Escribe `raw/meta.json`: campañas (semana y anterior), cuenta en 8 bloques de 7 días, Instagram
(17841461497021482), página de Facebook (146197691913665; usa el token de la página que devuelve la API).
El proxy de la sesión inyecta el token de Meta: no hace falta pasarlo.

## Paso 2 — Windsor (herramientas MCP `mcp__Windsor_ai__get_data`) → raw/*.json

Windsor está en prueba gratis: solo da los ÚLTIMOS 30 DÍAS. Pedir siempre desde D30 o más cerca.
Guardar cada respuesta (la lista `data`) en el archivo crudo que se indica, con la misma forma que el
archivo actual (abrirlo como ejemplo).

GA4 — connector `googleanalytics4`, accounts `["565813905"]` (phpunta.uy; NUNCA la otra cuenta):
1. `fields ["date","active_users","sessions","newusers","engaged_sessions"]`, desde D30 hasta FIN → `raw/ga4.json` › `diario`
2. `fields ["active_users","sessions","newusers","engaged_sessions"]`, INI–FIN → `total_actual`; PINI–PFIN → `total_anterior`
3. `fields ["session_default_channel_group","session_source_medium","sessions","active_users","engaged_sessions"]`, INI–FIN → `canales_actual`
4. `fields ["date","event_name","event_count"]`, PINI–FIN → `eventos_diarios` (alcanza con los eventos de reserva/WhatsApp)
5. `fields ["page_path","event_count","active_users"]`, INI–FIN, `filters [["event_name","eq","page_view"]]` → `paginas_actual`
6. `fields ["event_count","active_users"]`, INI–FIN, `filters [["event_name","eq","page_view"],"and",["page_path","contains","/reservas/"]]`
   → `vistas_fichas_actual.vistas` = ese total − vistas de `/reservas/`, `/en/reservas/`, `/pt/reservas/`;
   `vistas_lista_actual.vistas` = suma de esas tres + `/reservas` (sin barra).

Search Console — connector `searchconsole`, accounts `["https://phpunta.uy/"]` (NUNCA mery.uy):
1. `fields ["date","clicks","impressions","ctr","position"]`, desde D30 hasta FIN → `raw/gsc.json` › `diario`
2. `fields ["query","clicks","impressions","ctr","position"]`, INI–FIN → `consultas` (las 12 con más impresiones y las que tienen clics)
3. `fields ["page","clicks","impressions","ctr","position"]`, INI–FIN, `filters [["impressions","gte",5]]` → `paginas` (ruta sin el dominio)

Google Ads — connector `google_ads`, accounts `["174-920-2968"]`:
1. `fields ["date","campaign","campaign_status","spend","clicks","impressions","conversions"]`, D30–FIN → `raw/google_ads.json` › `filas_con_actividad`
2. lo mismo sin `date` y con `options {"include_inactive": true}` → `campanas` (cada fila: campaign, campaign_status, spend, clicks, impressions, conversions)

## Paso 3 — Supabase (MCP `mcp__Supabase__execute_sql`, project_id `kuphsavfjohlmechthjh`, solo SELECT) → raw/supabase.json

Reemplazar las fechas (las horas `03:00+00` son la medianoche de Uruguay; el último límite es FIN+1).

A) WhatsApp desde anuncios (el log guarda 7 días):
```sql
with a as (
 select (created_at at time zone 'America/Montevideo')::date as dia, instance_name, remote_jid,
   raw_payload->'data'->'contextInfo'->'externalAdReply'->>'sourceId' as ad_id,
   left(raw_payload->'data'->'contextInfo'->'externalAdReply'->>'title',80) as ad_title
 from evolution_webhook_log
 where created_at >= 'INI 03:00+00' and created_at < 'FIN+1 03:00+00'
   and raw_payload->'data'->'contextInfo'->'externalAdReply' is not null
   and coalesce(from_me,false)=false)
select 'dia' k, dia::text a, null b, count(*) mensajes, count(distinct remote_jid) numeros from a group by dia
union all select 'ad', ad_id, max(ad_title), count(*), count(distinct remote_jid) from a group by ad_id
union all select 'linea', instance_name, null, count(*), count(distinct remote_jid) from a group by instance_name
union all select 'total', null, null, count(*), count(distinct remote_jid) from a
order by 1,2 limit 200;
```
→ `wa_ads_dia` (dia, mensajes, numeros), `wa_ads_anuncio` (ad_id, titulo, mensajes, numeros),
`wa_ads_linea` (con el nombre de la línea, no el id), `wa_ads_numeros_semana` (fila total).

B) Reservas nuevas por semana (8 semanas; sem_atras 0 = la semana del informe):
```sql
with r as (
 select (created_at at time zone 'America/Montevideo')::date dia,
  case when lower(coalesce(nullif(ov_ota,''),ota,'')) ~ 'airbnb' then 'Airbnb'
       when lower(coalesce(nullif(ov_ota,''),ota,'')) ~ 'booking' then 'Booking'
       when lower(coalesce(nullif(ov_ota,''),ota,'')) ~ '(direct|premiumhostpunta|phpunta|web|whatsapp|online|manual)' then 'Directo'
       when coalesce(nullif(ov_ota,''),ota,'') = '' then 'Sin canal' else 'Otro' end canal
 from guias_reservas
 where status in ('CONFIRMED','PAID') and booking_id not like 'fin\_%' and coalesce(ov_sin_estadia,false)=false
   and coalesce(nullif(ov_guest_name,''),guest_name,'') !~* '(propietari|owner)'
   and created_at >= 'FIN−55 03:00+00' and created_at < 'FIN+1 03:00+00')
select 'res' k, ((date 'FIN' - dia)/7) sem_atras, canal, count(*) n from r group by 2,3
union all
select 'web', ((date 'FIN' - (created_at at time zone 'America/Montevideo')::date)/7), coalesce(tipo,'aprobada')||'·'||estado, count(*)
from web_solicitudes where borrada_at is null and created_at >= 'FIN−55 03:00+00' and created_at < 'FIN+1 03:00+00' group by 2,3
order by 1,2,3 limit 200;
```
→ `reservas_semana` ({sem_atras, Airbnb, Booking, Directo}) y `web_semana`
({sem_atras, inmediata_pago_pendiente, solicitud_pendiente, aprobada}).

## Paso 4 — Armar el archivo

```
python3 build.py            # escribe data/tablero.json (también arma las 3 lecturas con reglas fijas)
```
build.py consulta la Graph API (curl) solo para saber a qué campaña pertenece cada anuncio.
Si en `faltantes` (al final de build.py) algo dejó de faltar (p. ej. Windsor pago, eventos reserva_*), editar esa lista.

## Paso 5 — Subir y apuntar el tablero al archivo nuevo

1. Subir el archivo (herramienta Artifact):
   `action publish, url https://claude.ai/artifact/9AGdfrvTx1FJ6D36eaEq9f, file_path data/tablero.json (ruta absoluta), asset true`
   → devuelve `/_blob/<id>`.
2. `python3 preparar_store.py /_blob/<id>` → escribe `store/` y `store/writes.json`.
3. Leer las versiones actuales: `ArtifactData action list, collection datasets` (y `files`, `dash`).
4. `ArtifactData action batch` con las entradas de `store/writes.json`, agregando a cada una `if_version`
   con la versión leída. Si la página no cambió, se pueden mandar solo los 21 datasets (sin `files/index.html`
   ni `dash/meta`). OJO: `files/index.html` lo puede haber editado Felipe con el lápiz; no pisarlo sin leerlo.
5. Borrar el archivo de la semana anterior: `Artifact action delete, url …, path <id viejo>` (solo el asset viejo).
6. Revisar: `ArtifactData get collection data/users/me doc_id check` (y `runs`) con el tablero abierto.

## Qué usa cada parte

| Parte | Cómo |
|---|---|
| Meta Ads, Instagram, Facebook | curl a la Graph API v21 (fetch_meta.py, build.py) |
| GA4, Search Console, Google Ads | MCP Windsor (`get_data`) — solo 30 días por la prueba gratis |
| WhatsApp desde anuncios, reservas, solicitudes web | MCP Supabase (`execute_sql`, solo SELECT) |
| Subir y publicar | herramientas Artifact y ArtifactData |

## Límites conocidos

- Windsor (prueba gratis): sin datos de más de 30 días → GA4/Search Console/Google Ads no tienen 8 semanas.
- GA4 y Search Console tienen datos recién desde el 24-nov-2026; Search Console llega con ~2 días de atraso.
- `evolution_webhook_log` guarda 7 días: no hay semana anterior de conversaciones desde anuncios en el log
  (la comparación usa la cifra de Meta).
- Clics a WhatsApp por ubicación: el parámetro `ubicacion` no está registrado como dimensión personalizada en GA4.
- Eventos `reserva_*` existen desde el 2-dic-2026.
