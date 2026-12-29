"""Placas simples: "foto" (una foto entera 1080x1350 con UNA línea corta) y "duelo" (historia 1080x1920 partida en dos para que respondan).
Uso: python3 foto_linea.py guion.json   (guion = lista de placas; ver guiones/)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter
from carrusel_mapa import fu, cubre, ajusta, ORO
def sombra(im, desde, hasta, op):
    g = Image.new('L', (1, im.height)); [g.putpixel((0, y), int(255 * op * min(1, max(0, (y - desde) / (hasta - desde))))) for y in range(im.height)]
    im.paste(Image.new('RGB', im.size, '#0d1b2a'), (0, 0), g.resize(im.size))
B = os.path.dirname(os.path.abspath(sys.argv[1])) + '/'
for p in json.load(open(sys.argv[1])):
    os.makedirs(os.path.dirname(B + p['salida']), exist_ok=True)
    if p['tipo'] == 'foto':
        im = cubre(B + p['foto'], 1080, 1350, *p.get('centro', [.5, .5])); sombra(im, 900, 1350, .82); d = ImageDraw.Draw(im)
        ajusta(d, (70, 1212), p['linea'], 'ci', 104, '#ffffff', 'ls', 940); ajusta(d, (70, 1280), 'Premium Host Punta · Reg. MINTUR 2011', 'j5', 28, '#e7cf8e', 'ls', 900)
    else:
        im = Image.new('RGB', (1080, 1920)); [im.paste(cubre(B + x['foto'], 1080, 960, *x.get('centro', [.5, .5])), (0, 960 * i)) for i, x in enumerate(p['lados'])]
        im = Image.blend(im, Image.new('RGB', im.size, '#0d1b2a'), .45); d = ImageDraw.Draw(im)
        for i, x in enumerate(p['lados']):
            d.text((540, (560, 1330)[i]), x['tx'], font=fu('c', 190), fill='#ffffff', anchor='mm'); d.text((540, (690, 1460)[i]), x['sub'], font=fu('j5', 42), fill='#ffffff', anchor='mm')
        d.rectangle([0, 885, 1080, 1035], fill='#0d1b2a'); d.rectangle([0, 879, 1080, 885], fill=ORO); d.rectangle([0, 1035, 1080, 1041], fill=ORO)
        ajusta(d, (540, 960), p['pregunta'], 'j6', 54, '#ffffff', 'mm', 960); ajusta(d, (540, 1560), 'phpunta.uy/reservas · Reg. MINTUR 2011', 'j5', 34, '#e7cf8e', 'mm', 900)
    im.save(B + p['salida'], quality=93, subsampling=0)
