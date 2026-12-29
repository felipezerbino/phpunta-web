"""Arma un reel vertical (1080x1920, 30 fps) a partir de un guion: tramos de video, fotos con
movimiento, voz cortada por frases, música que baja cuando habla la voz y textos sincronizados.

Uso:  python3 reel.py guion.json salida.mp4      (ejemplo: guiones/2027-01-12-llegas.json)
Los textos van SIEMPRE entre y=480 e y=1400 (Instagram tapa el resto).
Rutas del guion relativas a la carpeta del guion o absolutas. Pide ffmpeg y Pillow."""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
FONTS = os.environ.get('FUENTES', '/home/user/phpunta-backend/assets/fonts/')
def fu(n, s):
    a = next((x for x in os.listdir(FONTS) if x.lower().startswith(n.lower() + '.') or x.lower().startswith(n.lower() + '_')), None) or next(x for x in os.listdir(FONTS) if x.lower().startswith(n.lower()))
    return ImageFont.truetype(FONTS + a, s)
def sh(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)
G = json.load(open(sys.argv[1])); BASE = os.path.dirname(os.path.abspath(sys.argv[1])); OUT = sys.argv[2]
T = tempfile.mkdtemp()
def ruta(p): return p if os.path.isabs(p) else os.path.join(BASE, p)

# 1) voz: se cortan las frases y se unen con pausas propias; los tiempos quedan exactos
v = G['voz']; t = v.get('inicio', .25); frases = []; fil = []
for i, f in enumerate(v['frases']):
    d = (f['a'] - f['de']) / v['tempo']
    fil.append(f"[0:a]atrim={f['de']}:{f['a']},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={f['a']-f['de']-.04}:d=0.04,atempo={v['tempo']},adelay={int(t*1000)}|{int(t*1000)}[v{i}]")
    frases.append((t, t + d, f)); t += d + f.get('pausa', .18)
total = t + G.get('cola', .8)
n = len(frases)
sh('-i', ruta(v['archivo']), '-filter_complex', ';'.join(fil) + ';' + ''.join(f'[v{i}]' for i in range(n)) +
   f'amix={n}:normalize=0,aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=7,apad=whole_dur={total}[o]', '-map', '[o]', '-ac', 2, '-ar', 48000, T + '/voz.wav')
sh('-i', T + '/voz.wav', '-stream_loop', -1, '-i', ruta(G['musica']['archivo']), '-filter_complex',
   f"[0:a]asplit[a][k];[1:a]atrim=0:{total},volume={G['musica']['volumen']}[m];[m][k]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=350[d];"
   f"[a][d]amix=2:normalize=0,afade=t=out:st={total-1}:d=1,alimiter=limit=0.9[o]", '-map', '[o]', '-t', total, '-ar', 48000, T + '/a.wav')

# 2) imagen: cada plano arranca en una frase (indice) + corrimiento, y dura hasta el siguiente
ini = [0 if i == 0 else frases[p['frase']][0] + p.get('mas', 0) for i, p in enumerate(G['planos'])] + [total]
cuadros = [round(x * FPS) for x in ini]; segs = []
for i, p in enumerate(G['planos']):
    N = cuadros[i+1] - cuadros[i]; o = f'{T}/s{i}.mp4'; segs.append(o)
    enc = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', 14, '-pix_fmt', 'yuv420p', '-r', FPS]
    if 'video' in p:
        vel = p.get('vel', 1)
        sh('-ss', p['de'], '-t', N / FPS * vel + .4, '-i', ruta(p['video']), '-an', '-vf',
           f"setpts=(PTS-STARTPTS)/{vel},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},{p.get('filtro','eq=saturation=1.08:contrast=1.03')},unsharp=5:5:.5,tpad=stop_mode=clone:stop_duration=1",
           '-frames:v', N, *enc, o)
    else:
        im = Image.open(ruta(p['foto'])).convert('RGB')
        if p.get('oscuro'): im = Image.blend(im, Image.new('RGB', im.size, (13, 27, 42)), p['oscuro'])
        q = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *map(str, enc), o], stdin=subprocess.PIPE)
        a, b = p['desde'], p['hasta']                         # [centro_x, centro_y, zoom] en fracciones
        for k in range(N):
            u = k / max(1, N - 1); cx, cy, z = (a[j] + (b[j] - a[j]) * u for j in range(3))
            h = min(im.height, im.width * H / W) / z; w = h * W / H
            x = min(max(cx * im.width - w / 2, 0), im.width - w); y = min(max(cy * im.height - h / 2, 0), im.height - h)
            q.stdin.write(im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h)).tobytes())
        q.stdin.close(); q.wait()
open(T + '/l.txt', 'w').write(''.join(f"file '{s}'\n" for s in segs))
sh('-f', 'concat', '-safe', 0, '-i', T + '/l.txt', '-c', 'copy', T + '/base.mp4')

# 3) textos
def dibujar(lineas, y, sombra=True):
    """lineas: [(texto, fuente, tamaño, color)] centradas desde y"""
    c = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(c); y0 = y
    for tx, fn, s, col in lineas:
        f = fu(fn, s)
        while f.getlength(tx) > W - 150: s -= 2; f = fu(fn, s)
        d.text((W / 2, y), tx, font=f, fill=col, anchor='ma'); y += int(s * 1.16)
    assert y0 >= 480 and y <= 1420, f'texto fuera de zona segura: {y0}-{y} {lineas}'
    if not sombra: return c
    a = c.split()[3]; s = Image.new('RGBA', (W, H)); s.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.6))))
    r = Image.new('RGBA', (W, H)); r = Image.alpha_composite(r, s); return Image.alpha_composite(r, c)
caps = []
for x in G.get('titulos', []):
    A = frases[x['frase']][0] if x['frase'] else 0; B = frases[x['hasta']][1] + .15 if 'hasta' in x else total
    caps.append((dibujar([tuple(l) for l in x['lineas']], x['y']), A + x.get('mas', 0), B))
for A, B, f in frases:
    tr = f.get('texto') or []; L = sum(len(x) for x in tr) or 1; p = A
    for x in tr:
        d = (B - A) * len(x) / L; caps.append((dibujar([(l, 'Jost_600', 66, '#ffffff') for l in x.split('|')], 1190), p, p + d + (.12 if x is tr[-1] else 0))); p += d
inp = []; fc = []; cur = '[0:v]'
for i, (im, A, B) in enumerate(caps):
    im.save(f'{T}/c{i}.png'); inp += ['-i', f'{T}/c{i}.png']
    fc.append(f"{cur}[{i+2}:v]overlay=enable='between(t,{A:.3f},{B:.3f})'[k{i}]"); cur = f'[k{i}]'
sh('-i', T + '/base.mp4', '-i', T + '/a.wav', *inp, '-filter_complex', ';'.join(fc), '-map', cur, '-map', '1:a', '-c:v', 'libx264', '-preset', 'fast',
   '-crf', 18, '-maxrate', '12M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
   '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', total, OUT)
print('listo', OUT, round(total, 2), 's'); print([round(x, 2) for x in ini])
