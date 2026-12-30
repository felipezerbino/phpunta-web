#!/usr/bin/env python3
"""Publicador de redes de PHPunta (Instagram + historias). Sin IA: publica lo que Felipe ya aprobó.

Cada publicación es un archivo en redes/cola/<id>.json (hora en UTC, controles y acciones).
Lo que ya salió queda en redes/estado.json, así nada se publica dos veces.

Uso:
  python3 redes/publicador.py                 publica lo que ya tocaba (hasta VENTANA_H horas tarde)
  python3 redes/publicador.py --prueba        revisa permisos, controles y archivos SIN publicar
  python3 redes/publicador.py --id <id>       solo esa publicación (respeta la hora)
  python3 redes/publicador.py --id <id> --ya  esa publicación ahora, aunque no sea la hora

Token: variable META_TOKEN (token de Meta con acceso a la página). Sin ella, usa la conexión
de la sesión de Claude (el proxy agrega el token), para poder correrlo de respaldo desde ahí.

Salida: 0 todo bien · 1 error · 2 una publicación quedó frenada por un control (fechas, planilla).
Con 1 o 2 GitHub marca la corrida en rojo y le manda un mail a Felipe.
"""
import json, os, sys, subprocess, time, datetime, glob

R = os.path.dirname(os.path.abspath(__file__)) + '/'
G = 'https://graph.facebook.com/v21.0'
PAGE = '146197691913665'
IG = '17841461497021482'
B = 'https://phpunta-backend-production.up.railway.app'
VENTANA_H = 6          # una publicación atrasada más que esto ya no sale sola: se avisa
PREVIA_H = 3           # desde 3 h antes se revisan los controles de lo que Facebook tiene programado:
                       # Facebook sale solo a la hora justa, así que revisar recién ahí llega tarde
ESTADO = R + 'estado.json'
USER_TOKEN = os.environ.get('META_TOKEN', '').strip()

args = sys.argv[1:]
PRUEBA = '--prueba' in args
YA = '--ya' in args
SOLO = args[args.index('--id') + 1] if '--id' in args else None
if SOLO and SOLO.endswith(':previa'):   # Supabase despierta una revisión previa con <id>:previa
    SOLO = SOLO[:-len(':previa')]


def log(*a):
    print(*a, flush=True)


def curl(a, intentos=3):
    for i in range(intentos):
        p = subprocess.run(['curl', '-sSg', '--max-time', '300'] + a, capture_output=True, text=True)
        try:
            return json.loads(p.stdout)
        except Exception:
            if i == intentos - 1:
                return {'raw': (p.stdout or p.stderr)[:400]}
            time.sleep(5 * (i + 1))


_pt = []
def tok():
    """Token de la página (se pide en cada corrida, nunca se guarda)."""
    if not _pt:
        url = f'{G}/{PAGE}?fields=access_token' + (f'&access_token={USER_TOKEN}' if USER_TOKEN else '')
        r = curl([url])
        if 'access_token' not in r:
            raise SystemExit('No pude obtener el token de la página: ' + json.dumps(r)[:300])
        _pt.append(r['access_token'])
    return _pt[0]


def get(p):
    return curl([f'{G}/{p}' + ('&' if '?' in p else '?') + 'access_token=' + tok()])


def post(p, params, files=None):
    a = ['-X', 'POST', f'{G}/{p}', '--form-string', 'access_token=' + tok()]
    for k, v in params.items():
        a += ['--form-string', f'{k}={v}']
    for k, f in (files or {}).items():
        a += ['-F', f'{k}=@{f}']
    return curl(a, intentos=1)


def back(path):
    return curl([B + path])


# ---------- estado ----------
def cargar_estado():
    return json.load(open(ESTADO)) if os.path.exists(ESTADO) else {}

E = cargar_estado()

def guardar():
    json.dump(E, open(ESTADO, 'w'), ensure_ascii=False, indent=1, sort_keys=True)


# ---------- controles ----------
def dias(desde, hasta):
    d = datetime.date.fromisoformat(desde); h = datetime.date.fromisoformat(hasta)
    while d < h:                      # "hasta" es el día de salida: esa noche no cuenta
        yield d.isoformat(); d += datetime.timedelta(days=1)


def controles(c):
    """Lista de motivos para NO publicar (vacía = se puede)."""
    mal = []
    ok_slugs = set(json.load(open(R + 'permitidas.json'))['slugs'])
    for s in c.get('planilla', []):
        if s not in ok_slugs:
            mal.append(f'{s}: no está habilitada para redes en la planilla')
    for l in c.get('libre', []):
        r = back(f"/web/calendario?slug={l['slug']}&desde={l['desde']}&hasta={l['hasta']}")
        if 'dias' not in r:
            mal.append(f"{l['slug']}: no pude leer el calendario ({json.dumps(r)[:120]})"); continue
        ocup = {x['f'] for x in r['dias'] if x.get('o')}
        faltan = [d for d in dias(l['desde'], l['hasta']) if d in ocup]
        leidos = {x['f'] for x in r['dias']}
        sin_dato = [d for d in dias(l['desde'], l['hasta']) if d not in leidos]
        if faltan:
            mal.append(f"{l['slug']}: ya no está libre {l['desde']}→{l['hasta']} (ocupado: {', '.join(faltan[:6])})")
        elif sin_dato:
            mal.append(f"{l['slug']}: el calendario no trajo todos los días ({len(sin_dato)} faltan)")
    for p in c.get('precios', []):
        for n in range(4):            # "consultar" suele ser el tope de cotizaciones por minuto: se reintenta
            r = back(f"/web/cotizar?slug={p['slug']}&desde={p['desde']}&hasta={p['hasta']}&huespedes=2")
            t = r.get('total')
            if t or r.get('estado') not in (None, 'consultar') or n == 3:
                break
            time.sleep(25)
        if not t:
            mal.append(f"{p['slug']}: no pude cotizar ({r.get('estado')})"); continue
        dif = abs(t - p['total']) / p['total'] * 100
        if dif > p.get('tolerancia_pct', 3):
            mal.append(f"{p['slug']}: el precio pasó de USD {p['total']} a USD {t} ({dif:.1f}%)")
    return mal


# ---------- Instagram / Facebook ----------
def url_publica(path):
    """Instagram necesita una URL: se sube como foto de Facebook SIN publicar y se usa su dirección."""
    r = post(PAGE + '/photos', {'published': 'false'}, files={'source': R + path})
    if 'id' not in r:
        raise RuntimeError('No pude subir la imagen ' + path + ': ' + json.dumps(r)[:300])
    return get(r['id'] + '?fields=images')['images'][0]['source'], r['id']


def prueba_escritura():
    """Confirma que el token puede PUBLICAR sin publicar nada: sube una foto oculta a Facebook, prepara
    una foto de Instagram que no se publica (Meta la descarta sola) y borra la de Facebook."""
    f = sorted(glob.glob(R + 'media/*/*.jpg'))[0].replace(R, '')
    try:
        url, fid = url_publica(f)
    except Exception as e:
        return 'Facebook NO: ' + str(e)[:300]
    c = post(IG + '/media', {'image_url': url, 'caption': 'prueba'})
    curl(['-X', 'DELETE', f'{G}/{fid}?access_token={tok()}'], intentos=1)
    lim = get(IG + '/content_publishing_limit?fields=quota_usage')
    if 'id' not in c or 'data' not in lim:
        return 'Facebook OK · Instagram NO: ' + json.dumps(c if 'id' not in c else lim)[:300]
    d = curl([f'{G}/debug_token?input_token={tok()}&access_token={tok()}']).get('data', {})
    v = d.get('expires_at'); a = d.get('data_access_expires_at')
    dia = lambda x: 'nunca' if x == 0 else ('no se sabe' if x is None else datetime.date.fromtimestamp(x).isoformat())
    return f'OK en Facebook e Instagram · el token vence: {dia(v)} · acceso a datos hasta: {dia(a)}'


def esperar(cid):
    for _ in range(60):
        s = get(cid + '?fields=status_code,status')
        if s.get('status_code') == 'FINISHED':
            return
        if s.get('status_code') == 'ERROR':
            raise RuntimeError('Instagram rechazó el archivo: ' + json.dumps(s)[:300])
        time.sleep(6)
    raise RuntimeError('Instagram tardó demasiado en procesar ' + cid)


def ya_esta_en_ig(texto):
    """No duplicar: si el mismo texto ya está entre las últimas publicaciones, se da por hecho."""
    r = get(IG + '/media?fields=caption,permalink,timestamp&limit=15')
    for m in r.get('data', []):
        if (m.get('caption') or '').strip() == texto.strip():
            return m['permalink']
    return None


def publicar_ig(cid):
    esperar(cid)
    r = post(IG + '/media_publish', {'creation_id': cid})
    if 'id' not in r:
        raise RuntimeError('No se pudo publicar en Instagram: ' + json.dumps(r)[:300])
    return get(r['id'] + '?fields=permalink').get('permalink', r['id'])


def accion(a, antes=None):
    t = a['tipo']; antes = antes or {}
    if t in ('ig_foto', 'ig_carrusel', 'ig_reel'):
        previo = ya_esta_en_ig(a['texto'])
        if previo:
            return {'ok': True, 'link': previo, 'nota': 'ya estaba publicado'}
    if t == 'ig_foto':
        url, _ = url_publica(a['imagen'])
        c = post(IG + '/media', {'image_url': url, 'caption': a['texto']})
        return {'ok': True, 'link': publicar_ig(c['id'])}
    if t == 'ig_carrusel':
        hijos = []
        for f in a['imagenes']:
            url, _ = url_publica(f)
            c = post(IG + '/media', {'image_url': url, 'is_carousel_item': 'true'})
            if 'id' not in c:
                raise RuntimeError('Instagram no aceptó ' + f + ': ' + json.dumps(c)[:300])
            hijos.append(c['id'])
        for h in hijos:
            esperar(h)
        c = post(IG + '/media', {'media_type': 'CAROUSEL', 'children': ','.join(hijos), 'caption': a['texto']})
        return {'ok': True, 'link': publicar_ig(c['id'])}
    if t == 'ig_reel':
        f = R + a['video']; sz = os.path.getsize(f)
        c = post(IG + '/media', {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': a['texto'],
                                 'share_to_feed': 'true', 'thumb_offset': str(a.get('portada_ms', 0))})
        if 'id' not in c:
            raise RuntimeError('Instagram no aceptó el reel: ' + json.dumps(c)[:300])
        up = curl(['-X', 'POST', f"https://rupload.facebook.com/ig-api-upload/v21.0/{c['id']}",
                   '-H', 'Authorization: OAuth ' + tok(), '-H', 'offset: 0', '-H', f'file_size: {sz}',
                   '--data-binary', '@' + f], intentos=1)
        if not up.get('success'):
            raise RuntimeError('Falló la subida del video: ' + json.dumps(up)[:300])
        return {'ok': True, 'link': publicar_ig(c['id'])}
    if t == 'historia':
        if historias_mal({'acciones': [a]}):
            raise RuntimeError('la historia no es 9:16: ' + a['imagen'])
        # Si en el intento anterior una de las dos ya salió, no se repite.
        ig, fb, err = antes.get('ig'), antes.get('fb'), []
        if not ig:
            try:
                url, _ = url_publica(a['imagen'])
                c = post(IG + '/media', {'media_type': 'STORIES', 'image_url': url})
                if 'id' not in c:
                    raise RuntimeError(json.dumps(c)[:200])
                esperar(c['id'])
                r = post(IG + '/media_publish', {'creation_id': c['id']})
                ig = r.get('id')
                if not ig:
                    err.append(json.dumps(r)[:200])
            except Exception as e:
                err.append('Instagram: ' + str(e)[:200])
        if not fb:
            ph = post(PAGE + '/photos', {'published': 'false'}, files={'source': R + a['imagen']})
            r = post(PAGE + '/photo_stories', {'photo_id': ph.get('id', '')})
            fb = r.get('post_id') or ('ok' if r.get('success') else None)
            if not fb:
                err.append('Facebook: ' + json.dumps(r)[:200])
        return {'ok': bool(ig and fb), 'ig': ig, 'fb': fb, 'error': ' | '.join(err) or None}
    raise RuntimeError('Acción desconocida: ' + t)


def borrar_fb(ids):
    hechos = []
    for i in ids:
        # Un posteo tiene is_published y un video published; pedir los dos juntos da error.
        r = get(i + ('?fields=is_published' if '_' in i else '?fields=published'))
        v = r.get('is_published', r.get('published'))
        if v is None:
            hechos.append(f'{i}: no pude ver si ya salió, no se borra ({json.dumps(r)[:120]})'); continue
        if v:
            hechos.append(f'{i}: ya había salido, no se borra'); continue
        d = curl(['-X', 'DELETE', f'{G}/{i}?access_token={tok()}'], intentos=1)
        hechos.append(f'{i}: borrado' if d.get('success') else f'{i}: no se pudo borrar ({d})')
    return hechos


# ---------- corrida ----------
def ahora():
    return datetime.datetime.now(datetime.timezone.utc)


def cola():
    for f in sorted(glob.glob(R + 'cola/*.json')):
        p = json.load(open(f))
        if SOLO and p['id'] != SOLO:
            continue
        yield p


def tamano_jpg(f):
    """(ancho, alto) de un JPG, sin librerías."""
    d = open(f, 'rb').read(); i = 2
    while i + 9 < len(d) and d[i] == 0xFF:
        m = d[i + 1]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(d[i + 7:i + 9], 'big'), int.from_bytes(d[i + 5:i + 7], 'big')
        i += 2 + int.from_bytes(d[i + 2:i + 4], 'big')
    return 0, 0


def historias_mal(p):
    """Una historia que no es vertical 9:16 Instagram la agranda y le corta los costados (pasó el 29 y 30-dic):
    esa pieza no sale hasta que se corrija la imagen."""
    mal = []
    for a in p['acciones']:
        if a['tipo'] == 'historia' and os.path.exists(R + a['imagen']):
            w, h = tamano_jpg(R + a['imagen'])
            if not h or abs(w / h - 9 / 16) > 0.01 or w < 700:
                mal.append(f"{a['imagen']}: la historia mide {w}x{h} y tiene que ser vertical, 1080x1920")
    return mal


def revisar_archivos(p):
    falt = historias_mal(p)
    for a in p['acciones']:
        for k in ('imagen', 'video'):
            if k in a and not os.path.exists(R + a[k]):
                falt.append(a[k])
        for f in a.get('imagenes', []):
            if not os.path.exists(R + f):
                falt.append(f)
    return falt


def main():
    codigo = 0
    if PRUEBA:
        tok()
        perms = curl([f'{G}/me/permissions?access_token={USER_TOKEN}']) if USER_TOKEN else {'nota': 'sin META_TOKEN: conexión de la sesión'}
        log('Permisos:', ', '.join(p['permission'] for p in perms.get('data', []) if p.get('status') == 'granted') or perms)
        log('Prueba de escritura:', prueba_escritura())
        log('Instagram conectado:', get(IG + '?fields=username').get('username'))
    for p in cola():
        pid = p['id']; st = E.setdefault(pid, {})
        cuando = datetime.datetime.fromisoformat(p['cuando'].replace('Z', '+00:00'))
        if st.get('fin'):
            continue
        falt = revisar_archivos(p)
        if PRUEBA:
            mal = controles(p.get('controles', {}))
            log(f'[{pid}] {cuando:%d/%m %H:%M} UTC · archivos', 'OK' if not falt else f'MAL {falt}',
                '· controles', 'OK' if not mal else mal)
            if falt or mal:
                codigo = 2
            continue
        if not YA and ahora() < cuando:
            if falt and cuando - ahora() <= datetime.timedelta(hours=48):   # avisa con tiempo para corregirla
                log(f'[{pid}] ARCHIVOS MAL (sale {cuando:%d/%m %H:%M} UTC): {falt}'); codigo = max(codigo, 1)
            fb = p.get('controles', {}).get('si_falla_borrar_fb', [])
            if fb and cuando - ahora() <= datetime.timedelta(hours=PREVIA_H):
                mal = controles(p['controles'])
                # Un problema pasajero (el servidor no contestó) no frena en la revisión previa.
                firmes = [m for m in mal if 'no pude' not in m and 'no trajo' not in m]
                log(f'[{pid}] revisión previa:', 'OK' if not mal else mal)
                if firmes:
                    st['fin'] = 'frenada'; st['motivo'] = firmes; st['borrado_fb'] = borrar_fb(fb)
                    log(f'[{pid}] FRENADA antes de la hora:', *firmes, *st['borrado_fb'], sep='\n  ')
                    guardar(); codigo = max(codigo, 2)
            continue
        if not YA and ahora() - cuando > datetime.timedelta(hours=VENTANA_H):
            st['fin'] = 'vencida'; st['nota'] = f'no salió: pasaron más de {VENTANA_H} h de la hora'
            log(f'[{pid}] VENCIDA: no se publicó a tiempo'); guardar(); codigo = 1; continue
        if falt:
            log(f'[{pid}] ARCHIVOS MAL, no se publica: {falt}'); codigo = 1; continue
        mal = controles(p.get('controles', {}))
        if mal:
            st['fin'] = 'frenada'; st['motivo'] = mal
            st['borrado_fb'] = borrar_fb(p['controles'].get('si_falla_borrar_fb', []))
            log(f'[{pid}] FRENADA, no se publica:', *mal, *st['borrado_fb'], sep='\n  ')
            guardar(); codigo = max(codigo, 2); continue
        acc = st.setdefault('acciones', {})
        todo_ok = True
        for i, a in enumerate(p['acciones']):
            if acc.get(str(i), {}).get('ok'):
                continue
            try:
                res = accion(a, acc.get(str(i)))
            except Exception as e:
                res = {'ok': False, 'error': str(e)[:400]}
            res['at'] = ahora().isoformat(timespec='seconds')
            acc[str(i)] = res; guardar()
            log(f'[{pid}] {a["tipo"]}:', res)
            if not res.get('ok'):
                todo_ok = False; codigo = 1
                break
        if todo_ok:
            st['fin'] = 'publicada'; guardar()
            log(f'[{pid}] PUBLICADA')
    return codigo


if __name__ == '__main__':
    sys.exit(main())
