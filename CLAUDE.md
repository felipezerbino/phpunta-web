# CLAUDE.md — Página Web PHPunta (phpunta.uy)

Sitio público de Premium Host Punta. Dueño: **Felipe** (arquitecto, no programador). **Todo en español**, directo y sintético.

## Qué hay acá
- Sitio estático trilingüe: español en la raíz, `/en/` y `/pt/`. 9 páginas por idioma, un `.html` autónomo por página (sin frameworks ni build).
- `assets/img/` (fotos), íconos/favicons, `site.webmanifest`, `sitemap.xml`, `robots.txt`.
- Estética: navy `#0d1b2a`, dorado `#c9a84c`/`#a88a3a`, crema `#faf7f0`; Cormorant Garamond + Jost. SEO completo (meta, OG, JSON-LD, hreflang): mantenerlo al tocar una página y en los tres idiomas.

## Origen (5-nov-2026)
Importado de lo publicado en `https://phpunta.uy` (descarga de las 27 páginas del sitemap + lo que referencian). **Lo que NO está en el repo** porque el servidor no lo entrega:
- `enviar.php` (lo usan los formularios de contacto y de propietarios) — vive solo en el hosting.
- `.htaccess` u otra configuración del servidor, si la hay.
Un deploy NUNCA debe borrar esos archivos del hosting.

## Hosting
cPanel `phpunta.uy` (hostingmontevideo), raíz `public_html/`. Ahí conviven carpetas INTOCABLES de otras apps: `comunicacion/`, `limpiezas/`, `operaciones/`, `pagos/`, `portalpropietarios/`, `portalinmobiliarias/`, `optimizer/`, `mensajes/`, `reservas/`, `wp/`, `wpr/`, `deployer/`. El deploy de la web solo puede escribir los archivos de este repo, sin borrar nada.
Cloudflare: no se usa (la zona se dio de baja el 2-nov-2026; Felipe decidió no seguir por ahora).

## Deploy (6-nov-2026)
- **Push a `main` → `.github/workflows/deploy.yml` → publica en la raíz de phpunta.uy por HTTPS** por el receptor `phpunta.uy/limpiezas/deployer/deploy.php` (app `web`). Secret del repo: `DEPLOY_TOKEN` (= `deployer/deploy_token.txt` de la raíz). Desde el 11-nov ese receptor acepta ese token SOLO para app=web, porque el de la raíz no se puede actualizar por FTP (la cuenta principal está enjaulada en `comunicacion/`). El `deployer/deploy.php` de la raíz quedó viejo y sin uso.
- Sube SOLO lo que cambió desde lo publicado (`https://phpunta.uy/web-version.json` guarda el commit). La primera vez la base es el commit de importación. "Subir todo": Actions → Publicar la web → Run workflow → tildar "completo".
- **Nunca borra.** Un archivo eliminado del repo sigue en el hosting: borrarlo a mano.
- El receptor solo acepta en la web: archivos sueltos en la raíz y carpetas `assets/`, `en/`, `pt/`, `reservas/`, `reservasnueva/`, `alquileres/`; html/css/js/imágenes/video/sitemap. Nada `.php`, `.htaccess` ni ocultos. Una carpeta nueva exige cambiar `deploy.php` (repo phpunta-comunicaciones) y correr allá el workflow "Instalar deploy.php en limpiezas/deployer" (FTP plano: solo con OK de Felipe).
- Lotes de ≤1,5 MB: el tope de subida del PHP del hosting no está medido. Un archivo más grande (los videos de 6-7 MB) puede ser rechazado: el workflow lo dice y hay que subirlo por el Administrador de archivos.
- Verificación: el último paso compara `web-version.json` publicado con el commit.

## Central de reservas (ES/PT/EN — PUBLICADA en /reservas, /pt/reservas, /en/reservas desde el 11-nov-2026)
- **Plantillas** (no se publican, empiezan con _): `reservas/_lista.html` (buscador + lista + mapa) y `reservas/_ficha.html`
  (cada propiedad). Están en ESPAÑOL; `tools/i18n_reservas.py` (PARES es→pt→en aplicados en el armado) genera PT y EN.
  **Regla: todo texto nuevo que vea el visitante lleva su par PT/EN en ese archivo en el mismo cambio** (probar con
  `python3 tools/probar-i18n-reservas.py`: `restos()` tiene que dar 0). Rutas en JS: `BASE` (meta php-base); links entre
  idiomas: `__BASE_ES__/__BASE_PT__/__BASE_EN__` en los pares.
- **Generador** `tools/generar-reservas.py` (corre en cada deploy y cada 2 horas, desde el 18-dic): lee `/web/seo?lang=` del backend y arma
  la lista y una página por propiedad en los 3 idiomas con SEO completo (title, description, canonical, hreflang, OG, JSON-LD
  VacationRental + BreadcrumbList/ItemList, contenido pre-armado para buscadores) y `sitemap-reservas.xml`. Una propiedad
  nueva publicada en el panel aparece sola. Las páginas generadas no se versionan (.gitignore) y el deploy sube solo las que
  cambiaron (`reservas-manifest.json`).
- **Publicada (11-nov-2026, OK de Felipe):** deploy.yml con `RESERVAS_ES_DIR: reservas` (sin noindex, con
  `sitemap-reservas.xml` en robots.txt); `/reservasnueva/…` quedan como redirecciones a `/reservas/…` (conservan fechas y
  `?sel=`); menús y botones del sitio apuntan a la central de cada idioma (`tools/enlazar-reservas.py`, ya corrido). En el
  hosting la raíz es `public_html/phpunta.uy/`: ahí había `reservas/index.php` redirigiendo a reservas.phpunta.uy, y el
  receptor lo renombra a `index.php.anterior` la primera vez que publica `reservas/index.html` (la respuesta trae
  `retirado`). Para volver atrás: `RESERVAS_ES_DIR: reservasnueva` y renombrar ese archivo a mano.
- Textos de las propiedades en PT/EN: los traduce el backend con la IA en el fondo (v2.754, cache en guias_traducciones);
  mientras no están, salen en español. Estado: `/diag/web-traducciones`.
- **Pagos (26-nov-2026, backend v2.825):** seña 50% al reservar; el SALDO se paga EL DÍA DE LA LLEGADA (puede ser en efectivo);
  100% obligatorio si el total es menor a USD 500 o si llega el mismo día; pagando el 100%, el resto se devuelve si cancela hasta el
  día antes de la llegada; la garantía se entrega al ingresar. Medios: PHPunta Pay (dLocal) desde la ficha, transferencia, efectivo,
  Western Union, Mercado Pago (pesos, +6%). **Regla: si cambia la política en el backend (`WEB_POLITICA_GENERAL`, `_WEB_POL_TX`),
  cambiar en el mismo día la ficha (`reservas/_ficha.html` + pares), la guía y FAQ (`tools/guia_contenido.py`), las bases
  (`tools/legales_reserva.py`) y las Condiciones generales (estáticas, 3 idiomas).**
- **Sección «El edificio» de cada ficha (dic-2026):** el generador la arma en los 3 idiomas y la deja en `<template id="tplEdif">`
  (la app la muestra después de las comodidades) y en el contenido para buscadores; suma `containedInPlace` al JSON-LD y el
  edificio a la meta description. **El nombre** sale del campo `edificio` de `/web/seo` (backend v2.858 = `nombre_edificio` de la
  Base); `tools/edificios.json` es solo corrección manual: una entrada gana sobre el backend (`{"nombre","tipo"}`, tipo edificio |
  casa | casas | chacra | complejo) y `{"ocultar": true}` saca la sección. Sin nombre, no hay sección (no se inventa). **El texto:**
  tipo + edificio + barrio, más hasta 2 frases del resumen del anuncio EN ESE IDIOMA (backend) que hablen del edificio o del
  entorno (comodidades del edificio, seguridad, distancias); si el resumen PT/EN todavía no está traducido no se toma nada (nunca
  español en PT/EN) y va la lista de comodidades del diccionario `ED_TX`. Se descartan las frases de la unidad (dormitorios, piso,
  balcón, ático), direcciones, códigos y wifi (`ED_NO`). Textos nuevos de la sección: en `ED_TX` (3 idiomas).
- **Formulario de reserva de la ficha (2-dic-2026):** tocar Reservar/Solicitar abre directo el formulario (ya no hay cartel previo
  de reglas). UNA casilla acepta política + bases + reglas (el POST sigue mandando `acepta`, `acepta_bases`, `acepta_reglas` en
  true, como pide el backend v2.753); la política va plegada con un resumen en positivo armado con la `politica` de la cotización.
  Botón de enviar en un pie fijo; orden nombre, teléfono, email; lo escrito se guarda al tipear (`phweb_res_n|t|e|m`); tocar el
  fondo NO cierra; Atrás del teléfono cierra el formulario (entrada en el historial con `pushState`). Errores del servidor o de
  red muestran "Escribir por WhatsApp" (`waLink(true)`) y van arriba del pie (no adentro: el pie no tapa la casilla). Con un
  `estado` del servidor el formulario NO se cierra solo: "Elegir otras fechas" (cierra sin aviso, recotiza y lleva al calendario)
  o, si el estado es `solicitud`, "Enviar como solicitud" (pasa el formulario a solicitud con lo escrito). En "por solicitud":
  "te respondemos en menos de 15 minutos, de 8 a 22 h".
- **Formulario corto (29-dic-2026):** de cada 10 que lo abrían, 8 no escribían nada. Ahora entra casi todo en una pantalla del
  teléfono: resumen corto + línea verde (lo que tranquiliza), nombre, WhatsApp, email, casilla y botón. La política se despliega
  al tocar su link; el mensaje al equipo, con "Agregar un mensaje". Cómo pagar (50% / todo) se pregunta SOLO en la inmediata (una
  solicitud manda siempre `pago:'sena'`). En vez de "Volver" (está la X) va "Prefiero seguir por WhatsApp" (`waForm`, evento
  `click_whatsapp` con ubicacion `formulario_reserva`; después de usarlo no sale el aviso de abandono). **Regla: un campo nuevo no
  entra si saca la casilla de la primera pantalla a 390×664.**
- **Aviso de abandono:** con el formulario abierto 3 s o más, sin envío correcto y sin la sesión del equipo, una vez por visita
  (`sessionStorage phweb_abandono_visto`): al tocar X/Volver/Escape, Atrás, 45 s quieto en el teléfono o 60 s en la computadora,
  o el mouse que sale por arriba. Ofrece WhatsApp con la reserva armada. "No, gracias" cierra el formulario solo si el aviso salió
  por X/Volver o Atrás. Eventos GA4: `reserva_form_abierto`, `reserva_error` (motivo), `reserva_abandono_aviso` (disparador,
  ultimo_campo, segundos), `reserva_abandono_sigue`, `click_whatsapp` con ubicacion `abandono_reserva` (+ `Contact` de Meta).
  **GA4 no cuenta al equipo:** con los tokens del equipo en el navegador, las dos plantillas no cargan gtag ni mandan eventos.
- Bases y condiciones y Reglas de la casa: `tools/legales_reserva.py` → `python3 tools/generar-legales.py` arma
  `condiciones-reserva.html`, `reglas-de-la-casa.html` y sus versiones PT/EN. La reserva exige aceptar los dos y la política
  (backend v2.753). Horarios de las reglas: check-in 16 h, check-out 10 h.
- **Selección por link que convierte (8-dic-2026, backend v2.890):** con `?sel=` la lista muestra el mapa con las opciones,
  cada tarjeta tiene "Me interesa esta" (abre WhatsApp de Reservas con la propiedad y las fechas) y `selClic` avisa a
  `POST /web/seleccion/clic` qué ficha se abrió o tocó (sin el equipo; responde siempre igual). El seguimiento de la IA
  recomienda la ficha más vista. Textos nuevos con sus pares PT/EN en `tools/i18n_reservas.py`.

## Central de reservas (`reservasnueva/`, historia — fase 1 vitrina, 11-nov-2026)
Reemplaza al sitio de reservas de Avantio (reservas.phpunta.uy). Oculta: `noindex`, fuera del sitemap y sin links desde la web; se publica cuando Felipe la apruebe (ahí: sacar noindex, canonical, sitemap, links del menú y decidir la URL final — `alquileres/` ya está habilitada en el receptor).
- `reservasnueva/index.html`: buscador (fechas, huéspedes, zona), filtros que sirven (tipo, dormitorios, piscina, frente al mar, playa, parrillero, jacuzzi, orden), lista con scroll continuo y mapa (Leaflet + OpenStreetMap; CARTO pide clave desde nov-2026) con "Buscar en esta zona" / "Buscar al mover el mapa". El estado vive en la URL (se puede compartir).
- `reservasnueva/_ficha.html`: PLANTILLA de la página de cada propiedad. El deploy corre `tools/generar-fichas.py`, que lee `/web/slugs` del backend y escribe `reservasnueva/<slug>/index.html` (no se versionan: `.gitignore`). Los archivos que empiezan con `_` no se publican. El workflow corre también cada 2 horas (propiedades nuevas, títulos nuevos). Una propiedad que deja de publicarse conserva su página con "ya no está disponible" (el receptor nunca borra).
- Datos: backend `/web/*` (v2.738): catálogo, ficha, calendario, cotización, búsqueda. El slug (URL) no cambia una vez creado. Títulos = los de Airbnb sin "PHPunta" y nada más (el número del título es sugerente a propósito: no poner la unidad real); precios = total directo (tabla de Avantio con descuentos + limpieza REAL) × (1 + recargo). Config en `app_config.web_reservas` (`recargo_pct`, `sena_pct`, `whatsapp_reservas`).
- **Inmediata o por solicitud (11-nov, backend v2.742):** solo las propiedades marcadas "Inmediata" en el panel (Portal › Web › Lista rápida) pagan la seña online (insignia "⚡ Reserva inmediata" en tarjeta y ficha, filtro en el buscador); el resto —y las inmediatas con menos de 2 días a la llegada— muestran "Solicitar reserva": formulario sin pago, el equipo la aprueba en el panel y manda el link. Las páginas por propiedad generadas (`reservasnueva/<slug>/`) están en `.gitignore`: si quedan carpetas viejas en el disco, al probar local se sirven ésas y no `_ficha.html` (borrarlas con `git clean -Xdf reservasnueva/`).
- **Reserva online (11-nov, backend v2.741):** "Reservar" abre un formulario (nombre, email, teléfono, aceptar la política) → `POST /web/reservar` → link de pago de PHPunta Payments (dLocal) por la seña, sin recargo extra. No bloquea Avantio: el equipo confirma al ver el pago. Política de cancelación en una sección propia de la ficha y, por estadía con fechas exactas, en la caja de precio y en el formulario. Propiedades inactivas = vitrina (sin precio, sin calendario, solo WhatsApp; no aparecen al buscar con fechas). Pendiente fase 2: bloqueo automático en Avantio y alta en nuestras apps.
- Probar local: `python3 -m http.server` en la raíz y abrir `/reservasnueva/?api=http://localhost:<puerto>` (el `?api=` solo se acepta en localhost).
- **Ficha (11-nov, v2):** descripción y comodidades del anuncio de Airbnb (backend v2.740), camas por dormitorio, puntaje y
  reseñas, calendario SIN precios por día (pedido de Felipe) con la nota "actualizados en tiempo real", total por N noches sin
  desglose ("incluye la tarifa de limpieza"; con descuento, el precio sin descuento tachado en rojo y el descuento en negativo),
  "en otras plataformas te hubiera costado hasta USD X" (factor de Airbnb, sin nombrar plataforma ni %), Compartir (con o sin
  fechas), "Hacé preguntas sobre este alojamiento" (IA) y mapa con los lugares de la guía por categoría.
- **Selecciones:** con la sesión del equipo (la misma de Comunicaciones o el Portal: mismo dominio; si no, `?equipo=1` o
  "Acceso equipo" en el pie) aparece "Armar selección": círculos en las tarjetas y "Crear link" → `?sel=<id>` muestra solo
  esas propiedades con las fechas y precios elegidos. Funciona solo en `phpunta.uy` (sin www: localStorage es por origen).
- **Regla (14-nov):** en el teléfono nada puede quedar más ancho que la pantalla: iOS Safari agranda la página entera para que entre (se ve achicada, corrida a la izquierda, con una franja vacía a la derecha) y el `overflow-x:hidden` del body no lo impide. La barra de filtros hace salto de línea en todo ancho ≤999 y `html` lleva `overflow-x: clip`. Chromium no reproduce este efecto: medir que ningún elemento pase el ancho de la pantalla.
- El calendario del buscador va por encima de la barra de filtros (`body.pop-on .hero`): el `.hero` tiene `isolation`.
- Logo del menú: `assets/img/logo.webp` (11-nov, copiado de reservas.phpunta.uy). Los links del menú "Reservas" ya van a /reservas (11-nov).

## Link de la campaña a huéspedes anteriores (1-dic-2026, backend v2.852)
El mensaje de la campaña lleva `?h=<código>` en el link a la central. `_lista.html` y `_ficha.html` (justo después de `API`)
lo mandan una vez a `POST /web/campana-visita` (no si el navegador tiene la sesión del equipo) y lo sacan de la dirección.

## Píxel de Meta (27-nov-2026)
- Píxel **PHPunta Web Reservas `2128046518583356`** (cuenta publicitaria act_916738323282161), en las dos plantillas de la central
  (`reservas/_lista.html` y `_ficha.html`, bloque `META PIXEL` antes de `</head>`; los tres idiomas salen solos del generador).
  Con la sesión del equipo en el navegador (`phweb_team_token`, `phprop_admin_token`, `php_token`) NO se carga: el equipo no entra
  a las audiencias ni a las conversiones. `fbEv()` nunca rompe la página (bloqueadores).
- Eventos (estándar de Meta, sin datos personales): `PageView` (toda página de la central); `Search` (lista, al buscar con fechas:
  checkin/checkout, huéspedes, zona); `ViewContent` (ficha: content_ids=[slug], content_type hotel, value USD si hay cotización);
  `InitiateCheckout` (tocar Reservar/Solicitar); `AddPaymentInfo` (se generó el link de pago, value = seña o total); `Lead`
  (solicitud enviada); `Contact` (cualquier clic a WhatsApp). `Purchase` lo manda la página de pagos
  (`phpunta-comunicaciones/pagos/`, v1.17) solo para cobros web pagados.
- **Regla: todo evento nuevo de Analytics (`gaEv`) en la central lleva su par de Meta (`fbEv`) si corresponde a un paso del embudo.**
- **Sitio institucional (2-dic-2026):** las 46 páginas estáticas (raíz, `en/`, `pt/`, incluida la 404) llevan el MISMO bloque
  de GA4 y el MISMO bloque `META PIXEL` de la central (copiados de `reservas/_lista.html`): con la sesión del equipo no se
  cargan ni Meta ni GA. Más `fbEvC()` (= `fbq('trackCustom')`, segura como `fbEv`). Eventos: `PageView`; `Contact` en todo clic
  a WhatsApp (en el mismo listener que `click_whatsapp` de GA); `Lead` cuando enviar.php contesta `ok` en los formularios de
  contacto (`content_category: contacto`) y de propietarios (`propietarios`); en las páginas de propietarios
  (`propietarios.html`, `en/owners.html`, `pt/proprietarios.html`) el evento personalizado `PropietarioInteres` con `accion`
  whatsapp / email / formulario / agenda al tocar esos botones, y `formulario_enviado` al enviar bien (para públicos de
  propietarios). `tools/generar-guia.py` y `tools/generar-legales.py` copian el `<head>` del molde, así que heredan los bloques
  solos. **Regla: una página institucional nueva copia el `<head>` de una existente (con los dos bloques); si cambia el bloque
  de la central, cambiarlo también en las 46.**

## Guía de Punta del Este (17-nov-2026)
- Páginas de respuestas para buscadores e IA (ES/PT/EN): `guia-punta-del-este.html` (portada), `guia-zonas-punta-del-este.html`,
  `guia-temporada-punta-del-este.html`, `preguntas-frecuentes.html` y sus versiones en `pt/` y `en/`. Enlazadas desde el PIE
  de todas las páginas (no del menú, decisión de Felipe) y en `sitemap.xml`; `llms.txt` en la raíz las lista para las IA.
- Las arma `python3 tools/generar-guia.py` (molde: "Cómo trabajamos" de cada idioma, con barra superior de redes e idiomas y el pie completo; textos en `tools/guia_contenido.py`, todo
  texto en los TRES idiomas). Se commitean. Los botones "Ver propiedades en <zona>" salen solo para las zonas con propiedades
  en la central al momento de generar (las demás: WhatsApp): **volver a correrlo si cambian las zonas de la cartera o los textos.**
  Fotos livianas en `assets/img/guia/` (900 px). Reglas del contenido: solo geografía pública y políticas ya decididas
  (nada de comisiones ni datos internos); distancias de `phpunta-backend/docs/ia/zonas_punta.json`.
- **Regla (17-nov): el menú del teléfono va POR DEBAJO de la barra de navegación** (`.mobile-menu` z-index 88 < `.nav` 90): si lo
  tapa, el botón para cerrarlo queda debajo y no se puede volver a cerrar (pasaba en las 18 páginas legales). Ficha de Google
  (reseñas) = `https://maps.app.goo.gl/PHPB9T7P7JGDvrNQ9`, en la barra superior, el pie, Contacto y el `sameAs` de la portada.

## Redes: zona segura de los textos (5-dic-2026)
Lección del reel de Redemption (1-dic), republicado el 5-dic: en el feed, Instagram y Facebook muestran el reel recortado a 4:5,
centrado, y el nombre de la cuenta tapa la franja de arriba de lo que queda visible. El título quedaba cortado.
**Regla para todo reel 1080×1920** (las historias no se recortan en el feed: en ellas solo hay que dejar libres ~250 px arriba, por el nombre y la barra de progreso, y ~250 px abajo, por la caja de respuesta):
- Ningún texto ni logo entre y=0 e y≈450: es lo que recorta el feed (285 px) más la franja del nombre de la cuenta.
- Ningún texto debajo de y≈1450 en un reel: abajo hay recorte y, a pantalla completa, la descripción y los botones de Reels.
- Lo importante va en el centro, entre y=480 y y=1400. La portada (`thumb_offset`) tiene que leerse bien también
  en el recorte 3:4 del perfil (y=240…1680).
- Antes de publicar, armar la hoja de control: cada cuadro recortado a 1080×1350 (y=285…1635), con la franja de
  arriba (0…150) marcada. Ningún texto puede tocarla.
Carruseles y posts 1080×1350: el texto no va en los 60 px de cada borde (el perfil los recorta a 3:4).
Plantilla corregida del reel: scratchpad `soc/reel1b/index.html`.

## Redes: sistema del muro (5-dic-2026, aprobado por Felipe)
Punto intermedio entre volantes y solo fotos (página "Muro de Instagram", artifact 2vBvwqU6U4rzKhrWCHkmGX):
- Toda portada (post, carrusel, reel) es una FOTO entera. Nada de placas de color lisas, botones dibujados, emojis en la imagen
  ni capturas de reseñas.
- ~7 de cada 12 llevan UNA línea corta abajo sobre la foto, con degradé suave: arriba en mayúsculas chicas qué es (NAVIDAD ·
  24 AL 27 DIC, GUÍA, PARA GRUPOS) y debajo, en Cormorant cursiva blanca, el dato útil (Quedan 11 casas, ¿Qué zona elegir?,
  Hasta 20% menos). Las otras van sin texto (detalles, vistas) o con una cita de huésped sobre crema.
- Título largo, precios, link y WhatsApp van del segundo cuadro en adelante.
- Antes de pedirle OK a Felipe, mostrar cada pieza puesta en el muro con las anteriores.
- A las 4 semanas (≈2-ene-2027) comparar guardados, compartidos, visitas al perfil y clics a WhatsApp contra las piezas de antes.
