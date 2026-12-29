#!/usr/bin/env python3
"""Arma data/tablero.json (el archivo de datos del tablero) a partir de raw/*.json.

Entradas (ver README.md):
  raw/meta.json        <- fetch_meta.py (curl a la Graph API)
  raw/ga4.json         <- google_directo.py (Analytics 565813905)
  raw/gsc.json         <- google_directo.py (Search Console https://phpunta.uy/)
  raw/google_ads.json  <- google_directo.py (Google Ads visto por Analytics)
  raw/supabase.json    <- conector de Supabase (execute_sql, solo SELECT)
Salida: data/tablero.json  {seccion: [filas]}
Sin datos personales: ningún nombre ni teléfono.
"""
import json, os, re, subprocess, datetime as dt

AQUI = os.path.dirname(os.path.abspath(__file__))
def leer(n):
    p = os.path.join(AQUI, "raw", n)
    return json.load(open(p)) if os.path.exists(p) else {}

meta, ga4, gsc, gads, sb = (leer(x) for x in ("meta.json", "ga4.json", "gsc.json", "google_ads.json", "supabase.json"))
F = meta["fechas"]
fin = dt.date.fromisoformat(F["fin"])

def num(x):
    try: return float(x)
    except Exception: return 0.0
def acts(r):
    return {a["action_type"]: num(a["value"]) for a in r.get("actions", [])}
def f0(x): return f"{x:,.0f}".replace(",", ".")
def pct(a, b):
    return None if not b else round((a - b) / b * 100, 1)

CONV = "onsite_conversion.messaging_conversation_started_7d"
estado = {c["id"]: c for c in meta.get("campanas", [])}

# ---------- Meta: campañas ----------
def campfila(r, ant):
    a = acts(r); aa = acts(ant) if ant else {}
    g, ga = num(r.get("spend")), num(ant.get("spend")) if ant else None
    conv = a.get(CONV, 0); conva = aa.get(CONV, 0) if ant else None
    c = estado.get(r["campaign_id"], {})
    return {
        "campana": r["campaign_name"], "campaign_id": r["campaign_id"],
        "estado": {"ACTIVE": "Activa", "PAUSED": "Pausada"}.get(c.get("effective_status"), c.get("effective_status", "")),
        "gasto": round(g, 2), "gasto_ant": None if ga is None else round(ga, 2),
        "alcance": int(num(r.get("reach"))), "impresiones": int(num(r.get("impressions"))),
        "clics": int(num(r.get("clicks"))), "clics_enlace": int(num(r.get("inline_link_clicks"))),
        "ctr": round(num(r.get("ctr")), 2),
        "conv_wa": int(conv), "conv_wa_ant": None if conva is None else int(conva),
        "costo_conv": round(g / conv, 1) if conv else None,
        "lpv": int(a.get("landing_page_view", 0)),
        "view_content": int(a.get("offsite_conversion.fb_pixel_view_content", a.get("view_content", 0))),
        "initiate_checkout": int(a.get("offsite_conversion.fb_pixel_initiate_checkout", a.get("initiate_checkout", 0))),
        "add_payment_info": int(a.get("offsite_conversion.fb_pixel_add_payment_info", a.get("add_payment_info", 0))),
        "lead": int(a.get("offsite_conversion.fb_pixel_lead", a.get("lead", 0))),
        "purchase": int(a.get("offsite_conversion.fb_pixel_purchase", a.get("purchase", 0))),
    }

ant_by = {r["campaign_id"]: r for r in meta["camp_anterior"]}
camps = [campfila(r, ant_by.get(r["campaign_id"])) for r in meta["camp_actual"]]
vistos = {c["campaign_id"] for c in camps}
for r in meta["camp_anterior"]:  # campañas que gastaron solo la semana anterior
    if r["campaign_id"] not in vistos:
        f = campfila({"campaign_id": r["campaign_id"], "campaign_name": r["campaign_name"]}, r)
        camps.append(f)
# activas sin gasto todavía (p. ej. remarketing recién creado)
for c in meta.get("campanas", []):
    if c.get("effective_status") == "ACTIVE" and c["id"] not in {x["campaign_id"] for x in camps}:
        camps.append(campfila({"campaign_id": c["id"], "campaign_name": c["name"]}, None) | {"nota": "Sin gasto todavía"})
camps.sort(key=lambda c: -c["gasto"])
for c in camps:
    c.setdefault("nota", "")

def es_web(c):  # campaña que lleva a la web (no a WhatsApp)
    r = ant_by.get(c["campaign_id"])
    if not c["clics_enlace"] and r:  # sin actividad esta semana: se decide con la anterior
        c = campfila(r, None)
    return c["lpv"] >= 0.5 * max(c["clics_enlace"], 1) and c["lpv"] > 10 or "web" in c["campana"].lower() or "remarketing" in c["campana"].lower()

for c in camps:
    if es_web(c): c["costo_conv"] = None; c["tipo"] = "Web"
    else: c["tipo"] = "WhatsApp"
gasto_meta = sum(c["gasto"] for c in camps)
gasto_meta_ant = sum(c["gasto_ant"] or 0 for c in camps)
conv = sum(c["conv_wa"] for c in camps)
conv_ant = sum(c["conv_wa_ant"] or 0 for c in camps)
msg = [c for c in camps if not es_web(c)]
g_msg, g_msg_ant = sum(c["gasto"] for c in msg), sum(c["gasto_ant"] or 0 for c in msg)
c_msg, c_msg_ant = sum(c["conv_wa"] for c in msg), sum(c["conv_wa_ant"] or 0 for c in msg)
costo = round(g_msg / c_msg, 1) if c_msg else None
costo_ant = round(g_msg_ant / c_msg_ant, 1) if c_msg_ant else None

semanas = []
for r in meta["cuenta_semanal"]:
    a = acts(r)
    semanas.append({"semana": r["date_start"], "fin": r["date_stop"], "gasto": round(num(r["spend"]), 2),
                    "alcance": int(num(r.get("reach"))), "clics_enlace": int(num(r.get("inline_link_clicks"))),
                    "conv_wa": int(a.get(CONV, 0)), "lpv": int(a.get("landing_page_view", 0))})

pix = {k: sum(c[k] for c in camps) for k in ("lpv", "view_content", "initiate_checkout", "add_payment_info", "lead", "purchase")}
embudo_pixel = [
    {"paso": "Llegaron a la web (LPV)", "evento": "landing_page_view", "valor": pix["lpv"]},
    {"paso": "Vieron una ficha", "evento": "ViewContent", "valor": pix["view_content"]},
    {"paso": "Tocaron Reservar", "evento": "InitiateCheckout", "valor": pix["initiate_checkout"]},
    {"paso": "Generaron link de pago", "evento": "AddPaymentInfo", "valor": pix["add_payment_info"]},
    {"paso": "Enviaron solicitud", "evento": "Lead", "valor": pix["lead"]},
    {"paso": "Pagaron", "evento": "Purchase", "valor": pix["purchase"]},
]

# ---------- WhatsApp desde anuncios (log de Evolution) ----------
def nombre_campana(ad_id):
    out = subprocess.run(["curl", "-s", f"https://graph.facebook.com/v21.0/{ad_id}?fields=campaign%7Bname%7D"],
                         capture_output=True, text=True).stdout
    try: return json.loads(out).get("campaign", {}).get("name", "")
    except Exception: return ""
wa_anuncio = [dict(r, campana=nombre_campana(r["ad_id"])) for r in sb.get("wa_ads_anuncio", [])]
wa_dia = sb.get("wa_ads_dia", [])
wa_numeros = sb.get("wa_ads_numeros_semana")

# ---------- Instagram y Facebook ----------
def tv(j, m):
    for x in j.get("data", []):
        if x["name"] == m: return x.get("total_value", {}).get("value")
    return None
def serie(j, m):
    for x in j.get("data", []):
        if x["name"] == m: return {v["end_time"][:10]: v["value"] for v in x["values"]}
    return {}
def suma_rango(s, a, b, desfase=1):  # end_time = día siguiente 08:00 UTC
    tot = 0
    for k, v in s.items():
        d = dt.date.fromisoformat(k) - dt.timedelta(days=desfase)
        if dt.date.fromisoformat(a) <= d <= dt.date.fromisoformat(b): tot += v
    return tot
igd = meta["ig_diario"]
fbd = meta["fb_diario"]
fbw = serie(meta["fb_semana"], "page_total_media_view_unique")
def fbw_en(d):
    return fbw.get((dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat())
fb_follows = serie(fbd, "page_follows")
social = [
    {"red": "Instagram", "metrica": "Seguidores", "actual": meta["ig_perfil"].get("followers_count"), "anterior": None, "nota": "total hoy"},
    {"red": "Instagram", "metrica": "Seguidores nuevos", "actual": suma_rango(serie(igd, "follower_count"), F["ini"], F["fin"], 0),
     "anterior": suma_rango(serie(igd, "follower_count"), F["pini"], F["pfin"], 0), "nota": ""},
    {"red": "Instagram", "metrica": "Cuentas alcanzadas", "actual": tv(meta["ig_total_actual"], "reach"), "anterior": tv(meta["ig_total_anterior"], "reach"), "nota": "incluye anuncios"},
    {"red": "Instagram", "metrica": "Visitas al perfil", "actual": tv(meta["ig_total_actual"], "profile_views"), "anterior": tv(meta["ig_total_anterior"], "profile_views"), "nota": ""},
    {"red": "Instagram", "metrica": "Interacciones", "actual": tv(meta["ig_total_actual"], "total_interactions"), "anterior": tv(meta["ig_total_anterior"], "total_interactions"), "nota": ""},
    {"red": "Instagram", "metrica": "Toques al link de la bio", "actual": tv(meta["ig_total_actual"], "website_clicks"), "anterior": tv(meta["ig_total_anterior"], "website_clicks"), "nota": ""},
    {"red": "Facebook", "metrica": "Seguidores", "actual": meta["fb_perfil"].get("followers_count"), "anterior": None, "nota": "total hoy"},
    {"red": "Facebook", "metrica": "Seguidores nuevos", "actual": suma_rango(serie(fbd, "page_daily_follows_unique"), F["ini"], F["fin"]),
     "anterior": suma_rango(serie(fbd, "page_daily_follows_unique"), F["pini"], F["pfin"]), "nota": ""},
    {"red": "Facebook", "metrica": "Personas alcanzadas", "actual": fbw_en(F["fin"]), "anterior": fbw_en(F["pfin"]), "nota": "incluye anuncios"},
    {"red": "Facebook", "metrica": "Interacciones", "actual": suma_rango(serie(fbd, "page_post_engagements"), F["ini"], F["fin"]),
     "anterior": suma_rango(serie(fbd, "page_post_engagements"), F["pini"], F["pfin"]), "nota": "incluye anuncios"},
]
def primera_linea(t):
    t = (t or "").strip().split("\n")[0]
    return (t[:70] + "…") if len(t) > 70 else t
posts = []
for m in meta.get("ig_posts", []):
    i = m.get("ins", {})
    posts.append({"red": "Instagram", "fecha": m["timestamp"][:10], "texto": primera_linea(m.get("caption")),
                  "tipo": {"REELS": "Reel", "FEED": "Post", "STORY": "Historia"}.get(m.get("media_product_type"), m.get("media_type")),
                  "alcance": i.get("reach"), "interacciones": i.get("total_interactions"), "link": m.get("permalink")})
for p in meta.get("fb_posts", []):
    inter = p.get("reactions", {}).get("summary", {}).get("total_count", 0) + p.get("comments", {}).get("summary", {}).get("total_count", 0) + (p.get("shares") or {}).get("count", 0)
    posts.append({"red": "Facebook", "fecha": p["created_time"][:10], "texto": primera_linea(p.get("message")),
                  "tipo": "Reel" if "/reel/" in (p.get("permalink_url") or "") else "Post",
                  "alcance": p.get("alcance"), "interacciones": inter, "link": p.get("permalink_url")})
posts.sort(key=lambda p: p["fecha"], reverse=True)

# ---------- GA4 ----------
grupos = {}
ES = {"Paid Social": "Anuncios en redes", "Direct": "Directo", "Organic Search": "Google orgánico", "Organic Social": "Redes orgánicas",
      "Referral": "Otros sitios", "Paid Search": "Google Ads", "Unassigned": "Sin clasificar", "Email": "Email", "AI Assistant": "Asistentes de IA"}
for r in ga4.get("canales_actual", []):
    g = ES.get(r["session_default_channel_group"], r["session_default_channel_group"])
    x = grupos.setdefault(g, {"canal": g, "sesiones": 0, "usuarios": 0, "comprometidas": 0})
    x["sesiones"] += r["sessions"]; x["usuarios"] += r["active_users"]; x["comprometidas"] += r["engaged_sessions"]
ga4_canales = sorted(grupos.values(), key=lambda x: -x["sesiones"])
ev = {}
for r in ga4.get("eventos_diarios", []):
    if F["ini"] <= r["date"] <= F["fin"]:
        ev[r["event_name"]] = ev.get(r["event_name"], 0) + r["event_count"]
NUEVOS = ["reserva_form_abierto", "reserva_error", "reserva_abandono_aviso", "reserva_abandono_sigue"]
ga4_embudo = [
    {"paso": "Vistas de la lista", "evento": "page_view /reservas/", "valor": ga4.get("vistas_lista_actual", {}).get("vistas"), "nota": ""},
    {"paso": "Vistas de fichas", "evento": "page_view /reservas/<ficha>/", "valor": ga4.get("vistas_fichas_actual", {}).get("vistas"), "nota": ""},
    {"paso": "Tocaron Reservar", "evento": "click_reservar", "valor": ev.get("click_reservar", 0), "nota": ""},
    {"paso": "Abrieron el formulario", "evento": "reserva_form_abierto", "valor": ev.get("reserva_form_abierto", 0), "nota": "" if ev.get("reserva_form_abierto") else "Recién empieza a medir (desde el 2-dic)"},
    {"paso": "Empezaron a escribir", "evento": "form_start", "valor": ev.get("form_start", 0), "nota": ""},
    {"paso": "Ir a pagar", "evento": "begin_checkout", "valor": ev.get("begin_checkout", 0), "nota": ""},
    {"paso": "Solicitud enviada", "evento": "generate_lead", "valor": ev.get("generate_lead", 0), "nota": ""},
]
ga4_otros = [
    {"evento": "click_whatsapp", "nombre": "Clics a WhatsApp", "valor": ev.get("click_whatsapp", 0), "nota": "por ubicación: no disponible (el parámetro no está registrado en GA4)"},
    {"evento": "reserva_error", "nombre": "Errores al reservar", "valor": ev.get("reserva_error", 0), "nota": "" if ev.get("reserva_error") else "ninguno en la semana"},
    {"evento": "reserva_abandono_aviso", "nombre": "Avisos de abandono", "valor": ev.get("reserva_abandono_aviso", 0), "nota": "" if ev.get("reserva_abandono_aviso") else "Recién empieza a medir"},
    {"evento": "reserva_abandono_sigue", "nombre": "Siguieron tras el aviso", "valor": ev.get("reserva_abandono_sigue", 0), "nota": "" if ev.get("reserva_abandono_sigue") else "Recién empieza a medir"},
]
ga4_dias = [{"dia": r["date"], "usuarios": r["active_users"], "sesiones": r["sessions"]} for r in ga4.get("diario", []) if r["date"] >= F["pini"]]
fichas = [{"ficha": re.sub(r"^/(?:en/|pt/)?reservas/|/$", "", r["page_path"]), "vistas": r["event_count"], "personas": r["active_users"]}
          for r in ga4.get("paginas_actual", []) if re.match(r"^/(en/|pt/)?reservas/[^/]+/$", r["page_path"])]
fichas = sorted(fichas, key=lambda x: -x["vistas"])[:10]

# ---------- Search Console ----------
gd = gsc.get("diario", [])
def gsum(a, b, k):
    return sum(r[k] for r in gd if a <= r["date"] <= b)
g_dias_act = [r for r in gd if F["ini"] <= r["date"] <= F["fin"]]
gsc_tot = {"clics": gsum(F["ini"], F["fin"], "clicks"), "impresiones": gsum(F["ini"], F["fin"], "impressions"),
           "dias": len(g_dias_act), "ultimo_dia": max((r["date"] for r in gd), default=None)}
gsc_tot["ctr"] = round(gsc_tot["clics"] / gsc_tot["impresiones"] * 100, 2) if gsc_tot["impresiones"] else None
gsc_tot["posicion"] = round(sum(r["position"] * r["impressions"] for r in g_dias_act) / gsc_tot["impresiones"], 1) if gsc_tot["impresiones"] else None
ant_dias = [r for r in gd if F["pini"] <= r["date"] <= F["pfin"]]
gsc_tot_ant = {"clics": sum(r["clicks"] for r in ant_dias), "dias": len(ant_dias)}
# misma cantidad de días que la semana actual (Search Console llega con atraso)
_ant_mismos = sorted(ant_dias, key=lambda r: r["date"])[:len(g_dias_act)]
gsc_tot_ant["clics_mismos_dias"] = sum(r["clicks"] for r in _ant_mismos) if len(_ant_mismos) == len(g_dias_act) else None

# ---------- Reservas ----------
rs = {r["sem_atras"]: r for r in sb.get("reservas_semana", [])}
ws = {r["sem_atras"]: r for r in sb.get("web_semana", [])}
reservas_semanas = []
for i in range(7, -1, -1):
    ini = fin - dt.timedelta(days=7 * i + 6)
    r, w = rs.get(i, {}), ws.get(i, {})
    reservas_semanas.append({"semana": ini.isoformat(), "airbnb": r.get("Airbnb", 0), "booking": r.get("Booking", 0),
                             "directo": r.get("Directo", 0),
                             "web": w.get("inmediata_pago_pendiente", 0) + w.get("solicitud_pendiente", 0) + w.get("aprobada", 0)})
web_act, web_ant = reservas_semanas[-1]["web"], reservas_semanas[-2]["web"]
dir_act, dir_ant = reservas_semanas[-1]["directo"], reservas_semanas[-2]["directo"]
abnb_act, abnb_ant = reservas_semanas[-1]["airbnb"], reservas_semanas[-2]["airbnb"]
web_estado = [
    {"estado": "Pago pendiente (reserva inmediata)", "n": ws.get(0, {}).get("inmediata_pago_pendiente", 0)},
    {"estado": "Solicitud pendiente", "n": ws.get(0, {}).get("solicitud_pendiente", 0)},
    {"estado": "Aprobada o pagada", "n": ws.get(0, {}).get("aprobada", 0)},
]

# ---------- Google Ads ----------
gads_rows = [{"campana": c["campaign"], "estado": {"ENABLED": "Activa", "PAUSED": "Pausada"}.get(c["campaign_status"], c["campaign_status"]),
              "gasto": c["spend"], "clics": c["clicks"], "impresiones": c["impressions"],
              "cpc": round(c["spend"] / c["clicks"], 1) if c["clicks"] else None, "conversiones": c.get("conversions")} for c in gads.get("campanas", [])]
gasto_google = sum(r["gasto"] for r in gads_rows)

# ---------- KPIs ----------
visitas_central = ga4.get("total_actual", {}).get("active_users")
kpis = [
    {"id": "gasto", "nombre": "Gasto en anuncios", "actual": round(gasto_meta + gasto_google, 2), "anterior": round(gasto_meta_ant, 2),
     "formato": "uyu", "bueno": "neutro", "nota": f"Meta $U {f0(gasto_meta)} · Google $U {f0(gasto_google)}"},
    {"id": "conv", "nombre": "Conversaciones de WhatsApp desde anuncios", "actual": conv, "anterior": conv_ant, "formato": "n", "bueno": "sube",
     "nota": f"según Meta · el log de WhatsApp registró {wa_numeros} números distintos"},
    {"id": "costo", "nombre": "Costo por conversación", "actual": costo, "anterior": costo_ant, "formato": "uyu", "bueno": "baja",
     "nota": "gasto de campañas de mensajes ÷ sus conversaciones"},
    {"id": "visitas", "nombre": "Personas en phpunta.uy", "actual": visitas_central, "anterior": ga4.get("total_anterior", {}).get("active_users"), "formato": "n", "bueno": "sube",
     "nota": "" if ga4.get("total_anterior") else "sin dato de la semana anterior"},
    {"id": "web", "nombre": "Reservas y solicitudes web", "actual": web_act, "anterior": web_ant, "formato": "n", "bueno": "sube",
     "nota": "ninguna pagada todavía" if not ws.get(0, {}).get("aprobada") else f"{ws.get(0, {}).get('aprobada')} pagada o aprobada"},
    {"id": "directas", "nombre": "Reservas directas confirmadas", "actual": dir_act, "anterior": dir_ant, "formato": "n", "bueno": "sube",
     "nota": f"Airbnb: {abnb_act} (antes {abnb_ant})"},
    {"id": "organico", "nombre": "Clics desde Google orgánico", "actual": gsc_tot["clics"], "anterior": gsc_tot_ant.get("clics_mismos_dias"), "formato": "n", "bueno": "sube",
     "nota": (f"{gsc_tot['dias']} de 7 días con datos (Search Console llega con atraso); se compara con los mismos {gsc_tot['dias']} días de la semana anterior" if gsc_tot['dias'] < 7 else "")},
]

# ---------- Lecturas (armadas desde los números) ----------
lect = []
if costo and costo_ant:
    mejor = max(msg, key=lambda c: c["conv_wa"]) if msg else None
    s = (f"Meta gastó $U {f0(gasto_meta)} ({'+' if gasto_meta>=gasto_meta_ant else ''}{pct(gasto_meta, gasto_meta_ant)}%) y las conversaciones de WhatsApp "
         f"pasaron de {conv_ant} a {conv}; el costo por conversación {'bajó' if costo < costo_ant else 'subió'} de $U {f0(costo_ant)} a $U {f0(costo)}.")
    if mejor and costo < costo_ant:
        s += f" Conviene sostener «{mejor['campana']}», que trajo {mejor['conv_wa']}."
    lect.append({"n": 1, "tema": "Anuncios", "texto": s})
vc, ic = pix["view_content"], pix["initiate_checkout"]
if vc:
    s = (f"La campaña web trajo {f0(pix['lpv'])} visitas y {f0(vc)} vistas de fichas, pero solo {ic} toques en Reservar, "
         f"{pix['lead']} {'solicitud' if pix['lead']==1 else 'solicitudes'} y {pix['purchase']} pagos según el píxel.")
    if ic / vc < 0.05:
        s += f" Menos de 1 de cada 20 que ve una ficha empieza a reservar: el freno está en la ficha o el formulario."
    lect.append({"n": 2, "tema": "Central de reservas", "texto": s})
inact = [r for r in gads_rows if r["estado"] == "Activa" and not r["impresiones"]]
if inact:
    lect.append({"n": 3, "tema": "Google", "texto": f"Google Ads tiene {len(inact)} campaña activa sin una sola impresión en 4 semanas: conviene revisar facturación y políticas en Google Ads. "
                 f"En orgánico, Google dio {gsc_tot['clics']} clics en {gsc_tot['dias']} días, casi todos por el nombre de la marca."})
else:
    lect.append({"n": 3, "tema": "Google", "texto": f"Google orgánico dio {gsc_tot['clics']} clics en {gsc_tot['dias']} días con datos."})

faltantes = [
    {"dato": "Tendencia de 8 semanas en GA4 y Search Console", "motivo": "Tienen datos desde el 24-nov."},
    {"dato": "Conversaciones de WhatsApp desde anuncios de la semana anterior", "motivo": "El registro de mensajes de WhatsApp se guarda 7 días."},
    {"dato": "Clics a WhatsApp por ubicación", "motivo": "El parámetro «ubicacion» no está registrado como dimensión en GA4."},
    {"dato": "Search Console de los últimos 2 días", "motivo": "Google publica esos datos con atraso."},
]

for r in kpis + social:
    r["cambio_pct"] = pct(r["actual"], r["anterior"]) if (r["actual"] is not None and r["anterior"]) else None
out = {
    "info": [{"desde": F["ini"], "hasta": F["fin"], "ant_desde": F["pini"], "ant_hasta": F["pfin"], "generado": dt.datetime.now(dt.timezone.utc).isoformat()[:16] + "Z", "moneda": "UYU"}],
    "kpis": kpis, "lecturas": lect,
    "meta_campanas": camps, "meta_semanas": semanas, "embudo_pixel": embudo_pixel,
    "wa_dia": wa_dia, "wa_anuncio": wa_anuncio,
    "social": social, "posts": posts,
    "ga4_canales": ga4_canales, "ga4_embudo": ga4_embudo, "ga4_otros": ga4_otros, "ga4_dias": ga4_dias, "fichas": fichas,
    "gsc_totales": [gsc_tot],
    "gsc_consultas": gsc.get("consultas", [])[:10], "gsc_paginas": gsc.get("paginas", [])[:10],
    "reservas_semanas": reservas_semanas,
    "google_ads": gads_rows, "faltantes": faltantes,
}
os.makedirs(os.path.join(AQUI, "data"), exist_ok=True)
json.dump(out, open(os.path.join(AQUI, "data", "tablero.json"), "w"), ensure_ascii=False, indent=1)
print("data/tablero.json listo:", {k: len(v) for k, v in out.items()})
