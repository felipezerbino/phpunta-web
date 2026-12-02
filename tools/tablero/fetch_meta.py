#!/usr/bin/env python3
"""Junta los datos de Meta (anuncios, Instagram y página de Facebook) por la Graph API.

Solo lectura. Usa curl (el proxy de la sesión inyecta el token de Meta).
Uso:  python3 fetch_meta.py [AAAA-MM-DD_fin]     (fin = último día incluido; por defecto, ayer)
Salida: raw/meta.json
"""
import json, subprocess, sys, datetime as dt, os, time

G = "https://graph.facebook.com/v21.0"
ACT = "act_916738323282161"
IG = "17841461497021482"
PAGE = "146197691913665"
AQUI = os.path.dirname(os.path.abspath(__file__))

def fechas(fin=None):
    if fin:
        end = dt.date.fromisoformat(fin)
    else:  # ayer en Montevideo (UTC-3)
        end = (dt.datetime.utcnow() - dt.timedelta(hours=3)).date() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=6)
    pend = start - dt.timedelta(days=1)
    pstart = pend - dt.timedelta(days=6)
    tstart = end - dt.timedelta(days=55)  # 8 semanas
    return dict(fin=end.isoformat(), ini=start.isoformat(), pfin=pend.isoformat(),
                pini=pstart.isoformat(), tini=tstart.isoformat())

def get(path, **params):
    args = ["curl", "-s", "-G", f"{G}/{path}"]
    for k, v in params.items():
        args += ["--data-urlencode", f"{k}={v}"]
    for intento in range(3):
        out = subprocess.run(args, capture_output=True, text=True).stdout
        try:
            j = json.loads(out)
        except Exception:
            j = {"error": {"message": "respuesta ilegible", "raw": out[:200]}}
        if "error" not in j or intento == 2:
            return j
        time.sleep(2)
    return j

def todas(path, **params):
    j = get(path, **params); rows = list(j.get("data", []))
    while j.get("paging", {}).get("next"):
        out = subprocess.run(["curl", "-s", j["paging"]["next"]], capture_output=True, text=True).stdout
        try: j = json.loads(out)
        except Exception: break
        rows += j.get("data", [])
    return rows

def main():
    f = fechas(sys.argv[1] if len(sys.argv) > 1 else None)
    out = {"fechas": f, "generado": dt.datetime.utcnow().isoformat() + "Z"}
    campos = "campaign_id,campaign_name,objective,spend,reach,impressions,clicks,inline_link_clicks,ctr,cpc,actions,cost_per_action_type,date_start,date_stop"
    def ins(since, until, **extra):
        return todas(f"{ACT}/insights", level="campaign", fields=campos,
                     time_range=json.dumps({"since": since, "until": until}), limit="100", **extra)
    out["camp_actual"] = ins(f["ini"], f["fin"])
    out["camp_anterior"] = ins(f["pini"], f["pfin"])
    # cuenta entera, en bloques de 7 días (8 semanas)
    out["cuenta_semanal"] = todas(f"{ACT}/insights", level="account",
        fields="spend,reach,impressions,clicks,inline_link_clicks,actions,date_start,date_stop",
        time_range=json.dumps({"since": f["tini"], "until": f["fin"]}), time_increment="7", limit="100")
    out["campanas"] = todas(f"{ACT}/campaigns", fields="id,name,status,effective_status,objective,daily_budget,start_time", limit="100")
    # Instagram
    out["ig_perfil"] = get(IG, fields="username,followers_count,media_count")
    def ig_total(since, until):
        s = int(dt.datetime.fromisoformat(since + "T03:00:00").timestamp())
        u = int((dt.datetime.fromisoformat(until + "T03:00:00") + dt.timedelta(days=1)).timestamp())
        return get(f"{IG}/insights", metric="reach,profile_views,total_interactions,views,website_clicks",
                   metric_type="total_value", period="day", since=str(s), until=str(u))
    out["ig_total_actual"] = ig_total(f["ini"], f["fin"])
    out["ig_total_anterior"] = ig_total(f["pini"], f["pfin"])
    out["ig_diario"] = get(f"{IG}/insights", metric="follower_count,reach", period="day",
                           since=f["pini"], until=(dt.date.fromisoformat(f["fin"]) + dt.timedelta(days=1)).isoformat())
    media = get(f"{IG}/media", fields="id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count", limit="30").get("data", [])
    sel = [m for m in media if f["ini"] <= m["timestamp"][:10] <= f["fin"]]
    for m in sel:
        mi = get(f"{m['id']}/insights", metric="reach,total_interactions,views")
        m["ins"] = {x["name"]: x["values"][0]["value"] for x in mi.get("data", [])}
    out["ig_posts"] = sel
    # Página de Facebook (token de página)
    pt = get(PAGE, fields="access_token").get("access_token", "")
    out["fb_perfil"] = get(PAGE, fields="name,followers_count,fan_count")
    hasta = (dt.date.fromisoformat(f["fin"]) + dt.timedelta(days=1)).isoformat()
    out["fb_diario"] = get(f"{PAGE}/insights", metric="page_media_view,page_post_engagements,page_daily_follows_unique,page_follows",
                           period="day", since=f["pini"], until=hasta, access_token=pt)
    out["fb_semana"] = get(f"{PAGE}/insights", metric="page_total_media_view_unique", period="week",
                           since=f["pini"], until=hasta, access_token=pt)
    posts = get(f"{PAGE}/posts", fields="id,message,created_time,permalink_url,shares,reactions.summary(true).limit(0),comments.summary(true).limit(0)",
                since=f["ini"], until=hasta, limit="50", access_token=pt).get("data", [])
    for p in posts:
        pi = get(f"{p['id']}/insights", metric="post_total_media_view_unique", access_token=pt)
        p["alcance"] = next((x["values"][0]["value"] for x in pi.get("data", [])), None)
    out["fb_posts"] = posts
    os.makedirs(os.path.join(AQUI, "raw"), exist_ok=True)
    with open(os.path.join(AQUI, "raw", "meta.json"), "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("raw/meta.json listo", f)

if __name__ == "__main__":
    main()
