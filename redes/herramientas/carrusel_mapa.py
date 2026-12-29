"""Carrusel "en el mapa": portada con la costa y los puntos + una placa por propiedad (foto arriba, mapa abajo) + cierre.
Uso: python3 carrusel_mapa.py guion.json carpeta_salida      (1080x1350; además historia.jpg 1080x1920)"""
import json, os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = '/home/user/phpunta-backend/'
FT = {'c': 'CormorantGaramond_600SemiBold', 'ci': 'CormorantGaramond_600SemiBold_Italic', 'j4': 'Jost_400Regular', 'j5': 'Jost_500Medium', 'j6': 'Jost_600SemiBold'}
def fu(n, s): return ImageFont.truetype(f'{R}assets/fonts/{FT[n]}.ttf', int(s))
M = json.load(open(R + 'docs/ia/mapa_base.json'))
MAR, TIERRA, AGUA, ORO, OSC, CREMA = '#12324a', '#f3ead6', '#7fa6b8', '#c9a84c', '#0d1b2a', '#faf7f0'
SS = 2
def mapa(w, h, lng0, lng1, latc, puntos, foco=None, rot=(), t=1):
    """lng0..lng1 llena el ancho; latc = latitud del centro vertical"""
    W, H = w * SS, h * SS; k = W / (lng1 - lng0); kv = k / math.cos(math.radians(latc))
    xy = lambda p: ((p[0] - lng0) * k, H / 2 - (p[1] - latc) * kv)
    im = Image.new('RGB', (W, H), MAR); d = ImageDraw.Draw(im)
    for g in M['tierra']:
        P = [xy(p) for p in g]
        for ancho, col in ((44 * t, '#1a4059'), (20 * t, '#235069')): d.line(P + P[:1], fill=col, width=int(ancho * SS), joint='curve')
    for g in M['tierra']: d.polygon([xy(p) for p in g], fill=TIERRA)
    for a in [a for a in M['agua'] if 'Arroyo' not in a['nombre']]: d.polygon([xy(p) for p in a['poligono']], fill=AGUA)
    for tx, lng, lat, s, col, anc in rot: d.text(xy((lng, lat)), tx, font=fu('ci', s * SS), fill=col, anchor=anc)
    for i, p in enumerate(puntos):
        x, y = xy((p['lng'], p['lat'])); act = foco is None or foco == i; r = (30 if act else 13) * SS * t
        if act:
            d.ellipse([x-r*1.5, y-r*1.5, x+r*1.5, y+r*1.5], fill=None, outline=ORO, width=int(3 * SS))
            d.ellipse([x-r, y-r, x+r, y+r], fill=OSC, outline='#ffffff', width=int(3 * SS))
            d.text((x, y - 1 * SS), str(i + 1), font=fu('j6', 34 * SS * t), fill='#ffffff', anchor='mm')
        else: d.ellipse([x-r, y-r, x+r, y+r], fill='#a88a3a', outline='#ffffff', width=2 * SS)
    return im.resize((w, h), Image.LANCZOS)
def cubre(p, w, h, cx=.5, cy=.5):
    im = Image.open(p).convert('RGB'); s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = int((im.width - w) * cx); y = int((im.height - h) * cy); return im.crop((x, y, x + w, y + h))
def ajusta(d, xy, tx, n, s, col, anc, ancho):
    while fu(n, s).getlength(tx) > ancho: s -= 1
    d.text(xy, tx, font=fu(n, s), fill=col, anchor=anc)
if __name__ == '__main__':
    G = json.load(open(sys.argv[1])); B = os.path.dirname(os.path.abspath(sys.argv[1])) + '/'; O = sys.argv[2] + '/'; os.makedirs(O, exist_ok=True)
    P = G['propiedades']; V = G['vista']; J = dict(quality=93, subsampling=0); n = 1
    # portada
    im = mapa(1080, 1350, V['lng0'], V['lng1'], V['lat_portada'], P, None, [tuple(r) for r in G['rotulos']]); d = ImageDraw.Draw(im)
    y = 84
    for tx, f, s, c in G['portada']: ajusta(d, (70, y), tx, f, s, c, 'la', 940); y += int(s * 1.1) + 6
    ajusta(d, (70, 1282), 'Premium Host Punta · Reg. MINTUR 2011', 'j5', 28, '#ffffff', 'ls', 700); d.text((966, 1282), 'Deslizá', font=fu('j6', 34), fill='#e7cf8e', anchor='rs'); d.line([(980, 1271), (1012, 1271)], fill='#e7cf8e', width=4); d.line([(1000, 1259), (1012, 1271), (1000, 1283)], fill='#e7cf8e', width=4, joint='curve')
    im.save(O + '01.jpg', **J)
    # propiedades
    for i, p in enumerate(P):
        im = Image.new('RGB', (1080, 1350), CREMA); im.paste(cubre(B + p['foto'], 1080, 760, *p.get('centro', [.5, .5])), (0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 760, 1080, 768], fill=ORO)
        # el mapa ocupa la columna derecha, a sangre
        m = mapa(400, 582, V['lng0'], V['lng1'], V['lat'], P, i, t=.62); im.paste(m, (680, 768)); d = ImageDraw.Draw(im)
        d.ellipse([60, 808, 128, 876], fill=OSC); d.text((94, 841), str(i + 1), font=fu('j6', 38), fill='#ffffff', anchor='mm')
        d.text((146, 842), p['zona'], font=fu('j6', 32), fill='#a88a3a', anchor='lm')
        ajusta(d, (60, 894), p['nombre'], 'c', 92, OSC, 'la', 590)
        yy = 1016
        for l in p['datos']: ajusta(d, (60, yy), l, 'j4', 34, '#3a4654', 'la', 595); yy += 46
        d.text((60, 1196), 'del 24 al 31 de enero, en total', font=fu('j4', 30), fill='#676879', anchor='la')
        d.text((60, 1226), f"USD {p['precio']:,}".replace(',', '.'), font=fu('j6', 74), fill=OSC, anchor='la')
        n += 1; im.save(f'{O}{n:02}.jpg', **J)
    # cierre
    im = mapa(1080, 1350, V['lng0'], V['lng1'], V['lat'], P, None); ov = Image.new('RGB', im.size, OSC); im = Image.blend(im, ov, .88); d = ImageDraw.Draw(im)
    y = 430
    for tx, f, s, c in G['cierre']: ajusta(d, (540, y), tx, f, s, c, 'ma', 940); y += int(s * 1.25)
    ajusta(d, (540, 1282), 'Premium Host Punta · Reg. MINTUR 2011', 'j5', 28, '#ffffff', 'ms', 900)
    im.save(f'{O}{n+1:02}.jpg', **J)
    # historia
    im = mapa(1080, 1920, V['lng0'], V['lng1'], V['lat_portada'] - .0085, P, None, [tuple(r) for r in G['rotulos']]); d = ImageDraw.Draw(im); y = 290
    for tx, f, s, c in G['portada']: ajusta(d, (540, y), tx, f, s, c, 'ma', 920); y += int(s * 1.1)
    ajusta(d, (540, 1496), 'phpunta.uy/reservas', 'j6', 62, '#ffffff', 'ma', 900); ajusta(d, (540, 1576), 'Premium Host Punta · Reg. MINTUR 2011', 'j5', 32, '#e7cf8e', 'ma', 900)
    im.save(O + 'historia.jpg', **J)
