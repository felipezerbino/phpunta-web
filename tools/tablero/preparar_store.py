#!/usr/bin/env python3
"""Prepara los documentos del tablero (para ArtifactData batch) en store/.

Uso: python3 preparar_store.py <url_del_archivo_subido>   (p. ej. /_blob/3b3b...)
Escribe:
  store/datasets/<id>.json   un documento por dataset (todos apuntan al mismo archivo semanal)
  store/files/index.html.json   {"text": <pagina/index.html>}
  store/dash/meta.json
  store/writes.json          lista lista para pegar en ArtifactData action="batch"
"""
import json, os, sys, datetime as dt

AQUI = os.path.dirname(os.path.abspath(__file__))
url = sys.argv[1]
data = json.load(open(os.path.join(AQUI, "data", "tablero.json")))
info = data["info"][0]
ahora = dt.datetime.now(dt.timezone.utc).isoformat()[:19] + "Z"

D = {
 "info": ("Período del informe", "Fechas de la semana y de la semana anterior con que se compara."),
 "kpis": ("Números clave de la semana", "Resumen armado desde Meta, GA4, Search Console y Supabase; cambio = (semana − anterior) ÷ anterior."),
 "lecturas": ("Lecturas de la semana", "Frases armadas por el script a partir de los números (reglas fijas, no a mano)."),
 "meta_campanas": ("Meta Ads por campaña", "Graph API v21, cuenta act_916738323282161, nivel campaña; conversaciones = onsite_conversion.messaging_conversation_started_7d."),
 "meta_semanas": ("Meta Ads por semana", "Graph API v21, cuenta entera en bloques de 7 días (8 semanas)."),
 "embudo_pixel": ("Embudo del píxel de Meta", "Eventos del píxel atribuidos a las campañas de la semana (landing_page_view, ViewContent, InitiateCheckout, AddPaymentInfo, Lead, Purchase)."),
 "wa_dia": ("WhatsApp desde anuncios por día", "Supabase, evolution_webhook_log: mensajes entrantes con externalAdReply; personas = números distintos."),
 "wa_anuncio": ("WhatsApp desde anuncios por anuncio", "Supabase, evolution_webhook_log agrupado por sourceId del anuncio; campaña según la Graph API."),
 "social": ("Instagram y Facebook orgánico", "Graph API v21: IG 17841461497021482 y página 146197691913665."),
 "posts": ("Publicaciones de la semana", "Graph API v21: posts de Instagram y Facebook publicados en la semana, con alcance e interacciones."),
 "ga4_canales": ("GA4 sesiones por canal", "Windsor, googleanalytics4, cuenta 565813905 (phpunta.uy), sesiones por canal predeterminado."),
 "ga4_embudo": ("GA4 embudo de la central", "Windsor, googleanalytics4, cuenta 565813905: page_view de la lista y de las fichas, y eventos de reserva."),
 "ga4_otros": ("GA4 otros eventos", "Windsor, googleanalytics4, cuenta 565813905: clics a WhatsApp y eventos reserva_*."),
 "ga4_dias": ("GA4 personas por día", "Windsor, googleanalytics4, cuenta 565813905: usuarios activos por día."),
 "fichas": ("Fichas más vistas", "Windsor, googleanalytics4, cuenta 565813905: page_view por ruta /reservas/<ficha>/."),
 "gsc_totales": ("Search Console totales", "Windsor, searchconsole, https://phpunta.uy/: clics, impresiones, CTR y posición de los días con datos."),
 "gsc_consultas": ("Search Console búsquedas", "Windsor, searchconsole, https://phpunta.uy/: búsquedas con más impresiones de la semana."),
 "gsc_paginas": ("Search Console páginas", "Windsor, searchconsole, https://phpunta.uy/: páginas con más impresiones de la semana."),
 "reservas_semanas": ("Reservas nuevas por semana", "Supabase: guias_reservas confirmadas por fecha de alta (sin estadías del dueño) y web_solicitudes."),
 "google_ads": ("Google Ads por campaña", "Windsor, google_ads, cuenta 174-920-2968, últimas 4 semanas."),
 "faltantes": ("Lo que falta", "Datos que no se pudieron obtener y por qué."),
}
os.makedirs(os.path.join(AQUI, "store", "datasets"), exist_ok=True)
os.makedirs(os.path.join(AQUI, "store", "files"), exist_ok=True)
os.makedirs(os.path.join(AQUI, "store", "dash"), exist_ok=True)
writes = []
for i, (t, d) in D.items():
    doc = {"title": t, "description": d,
           "source": {"kind": "file", "url": url, "name": "tablero.json", "format": "json"},
           "updated": {"at": ahora, "by": f"Script semanal (semana {info['desde']} a {info['hasta']})"},
           "schedule": "Se actualiza los lunes con el script de refresco (ver README).", "staleAfterHours": 336}
    p = os.path.join(AQUI, "store", "datasets", f"{i}.json")
    json.dump(doc, open(p, "w"), ensure_ascii=False, indent=1)
    writes.append({"op": "set", "collection": "datasets", "doc_id": i, "file_path": p})
html = open(os.path.join(AQUI, "pagina", "index.html")).read()
p = os.path.join(AQUI, "store", "files", "index.html.json"); json.dump({"text": html}, open(p, "w"), ensure_ascii=False)
writes.append({"op": "set", "collection": "files", "doc_id": "index.html", "file_path": p})
p = os.path.join(AQUI, "store", "dash", "meta.json"); json.dump({"title": "Tablero de canales PHPunta", "lang": "es-UY"}, open(p, "w"), ensure_ascii=False)
writes.append({"op": "set", "collection": "dash", "doc_id": "meta", "file_path": p})
json.dump(writes, open(os.path.join(AQUI, "store", "writes.json"), "w"), indent=1)
print(f"{len(writes)} documentos listos en store/")
