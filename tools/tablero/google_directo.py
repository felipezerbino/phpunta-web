#!/usr/bin/env python3
"""Arma raw/ga4.json, raw/gsc.json y raw/google_ads.json con lo que el backend leyó directo de Google (sin Windsor).

Entrada: el resultado de esta consulta (conector de Supabase), guardado en raw/google_semanas.json como una lista JSON:
  select semana_inicio, ga4, gsc, ads, ga4_at, gsc_at from marketing_google_semana
  where semana_inicio between 'INI-21' and 'INI' order by semana_inicio desc;
Uso: python3 google_directo.py AAAA-MM-DD     (INI = el lunes de la semana del informe)
"""
import json, os, sys, datetime as dt
AQUI = os.path.dirname(os.path.abspath(__file__))
ini = dt.date.fromisoformat(sys.argv[1]).isoformat()
filas = {str(f["semana_inicio"])[:10]: f for f in json.load(open(os.path.join(AQUI, "raw", "google_semanas.json")))}
f = filas.get(ini)
if not f or not f.get("ga4") or not f.get("gsc"):
    sys.exit(f"Falta la semana {ini} (o una parte) en marketing_google_semana: mirar Portal > Marketing o /diag/marketing-google. No se arma con datos de otra semana.")
# Google Ads: las últimas 4 semanas sumadas (así lo rotula el tablero).
camp = {}
for x in filas.values():
    for c in ((x.get("ads") or {}).get("campanas") or []):
        y = camp.setdefault(c["campaign"], dict(c, spend=0, clicks=0, impressions=0))
        for k in ("spend", "clicks", "impressions"):
            y[k] = round(y[k] + (c.get(k) or 0), 2)
def guardar(n, d):
    json.dump(d, open(os.path.join(AQUI, "raw", n), "w"), ensure_ascii=False, indent=1)
guardar("ga4.json", f["ga4"]); guardar("gsc.json", f["gsc"])
guardar("google_ads.json", {"campanas": sorted(camp.values(), key=lambda c: -c["spend"]), "filas_con_actividad": []})
print("raw/ga4.json, raw/gsc.json y raw/google_ads.json listos:", ini, "·", len(f["ga4"]["diario"]), "días de visitas ·", len(f["gsc"]["diario"]), "de búsquedas ·", len(camp), "campañas")
if not f.get("ads"):
    print("OJO: Google Ads no se pudo leer esa semana (mirar Portal > Marketing).")
