# BORRADOR (5-dic, sistema del muro): portada foto + una línea; 8 placas. Pendiente OK de Felipe. Al aprobar: reemplaza a mk.py y en pub/nav_publicar.py range(1,8)->range(1,9) y len(ids)<7 -> <8.
# Carrusel "Navidad en Punta del Este" — uso: python3 mk.py <libres>
import sys,json
N=sys.argv[1] if len(sys.argv)>1 else '11'
EXTRAS=json.loads(sys.argv[2]) if len(sys.argv)>2 else None
R='file:///home/user/phpunta-web/tools/redes/sp/'
LOGO=R+'n3/logo.png'; F='file:///home/user/phpunta-web/tools/redes/sp/fonts/'
CSS=f'''<style>
@font-face{{font-family:Jost;font-weight:500;src:url({F}Jost_500Medium.ttf)}}
@font-face{{font-family:Jost;font-weight:600;src:url({F}Jost_600SemiBold.ttf)}}
@font-face{{font-family:Corm;font-weight:600;src:url({F}CormorantGaramond_600SemiBold.ttf)}}
@font-face{{font-family:Corm;font-weight:600;font-style:italic;src:url({F}CormorantGaramond_600SemiBold_Italic.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;overflow:hidden;background:#0d1b2a;font-family:Jost,sans-serif;color:#fff;-webkit-font-smoothing:antialiased;position:relative}}
.ph{{position:absolute;left:0;top:0;width:1080px;height:800px;object-fit:cover}}
.fade{{position:absolute;left:0;top:620px;width:1080px;height:190px;background:linear-gradient(180deg,rgba(13,27,42,0),#0d1b2a)}}
.tag{{position:absolute;left:60px;top:56px;background:rgba(13,27,42,.84);border:2px solid rgba(226,196,110,.75);font-weight:600;font-size:30px;padding:12px 28px;border-radius:50px}}
.tag b{{color:#e2c46e}}
.bd{{position:absolute;left:70px;top:750px;width:940px}}
.n{{font-family:Corm;font-weight:600;font-size:100px;line-height:1}}
.a{{font-family:Corm;font-style:italic;font-weight:600;font-size:50px;color:#e2c46e;margin-top:8px}}
.f{{font-size:32px;color:#d6dce5;margin-top:22px;font-weight:500;line-height:1.45}}
.lib{{margin-top:38px;display:inline-block;border:2px solid rgba(226,196,110,.75);border-radius:20px;padding:16px 28px;font-size:34px;font-weight:600}}
.lib b{{color:#e2c46e}}
.nt{{margin-top:22px;font-size:26px;color:#93a0b2;font-weight:500}}
.foot{{position:absolute;left:0;bottom:66px;width:1080px;text-align:center;font-size:22px;letter-spacing:.16em;color:#7f8ca0;font-weight:500}}
</style>'''
def page(b): return f'<!doctype html><html><head><meta charset="utf-8">{CSS}</head><body>{b}</body></html>'
def prop(img,pos,tag,n,a,f):
    return page(f'''<img class="ph" src="{R}{img}" style="object-position:{pos}"><div class="fade"></div>
<div class="tag">{tag}</div>
<div class="bd"><div class="n">{n}</div><div class="a">{a}</div><div class="f">{f}</div>
<div class="lib">🎄 Libre del <b>24 al 27 de diciembre</b></div>
<div class="nt">Precio final con limpieza en phpunta.uy/reservas</div></div>
<div class="foot">PREMIUM HOST PUNTA · PHPUNTA.UY/RESERVAS</div>''')
S={}
# Portada (sistema del muro, 5-dic): foto entera, una línea corta abajo, sin logo ni botones. Margen 60 px.
S['01']=page(f'''<img src="{R}cal/redemption/g18.jpg" style="position:absolute;inset:0;width:1080px;height:1350px;object-fit:cover;object-position:50% 50%">
<div style="position:absolute;left:0;top:820px;width:1080px;height:530px;background:linear-gradient(180deg,rgba(13,27,42,0) 0,rgba(13,27,42,.55) 55%,rgba(13,27,42,.82) 100%)"></div>
<div style="position:absolute;left:60px;bottom:178px;width:960px;font-size:30px;letter-spacing:.3em;color:#e2c46e;font-weight:600">NAVIDAD · 24 AL 27 DIC</div>
<div style="position:absolute;left:60px;bottom:72px;width:960px;font-family:Corm;font-style:italic;font-weight:600;font-size:88px;line-height:1;color:#fff;text-shadow:0 3px 18px rgba(0,0,0,.45)">Quedan {N} propiedades</div>''')
S['02']=page(f'''<img src="{R}soc/nav/horizonte/g04.jpg" style="position:absolute;inset:0;width:1080px;height:1350px;object-fit:cover;object-position:50% 50%">
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(13,27,42,.92) 0,rgba(13,27,42,.6) 42%,rgba(13,27,42,.25) 62%,rgba(13,27,42,.85) 100%)"></div>
<img src="{LOGO}" style="position:absolute;left:310px;top:80px;width:460px">
<div style="position:absolute;left:0;top:250px;width:1080px;text-align:center;font-size:32px;letter-spacing:.3em;color:#e2c46e;font-weight:600">24 AL 27 DE DICIEMBRE</div>
<div style="position:absolute;left:60px;top:315px;width:960px;text-align:center;font-family:Corm;font-weight:600;font-size:124px;line-height:1.0;text-shadow:0 6px 30px rgba(0,0,0,.6)">Navidad en<br><i style="color:#e2c46e">Punta del Este</i></div>
<div style="position:absolute;left:0;top:600px;width:1080px;text-align:center;font-size:40px;font-weight:500;color:#f2ead2;text-shadow:0 3px 16px rgba(0,0,0,.7)">Fin de semana largo<br>en Uruguay y Argentina</div>
<div style="position:absolute;left:0;bottom:200px;width:1080px;text-align:center;font-family:Corm;font-weight:600;font-size:60px;text-shadow:0 4px 20px rgba(0,0,0,.7)">Quedan <span style="color:#e2c46e">{N} propiedades</span> libres</div>
<div style="position:absolute;left:0;bottom:90px;width:1080px;text-align:center"><span style="display:inline-block;background:#e2c46e;color:#0d1b2a;font-weight:600;font-size:36px;padding:16px 44px;border-radius:60px">Deslizá y elegí la tuya  →</span></div>''')
S['03']=prop('soc/nav/yoo/g02.jpg','50% 60%','Roosevelt · <b>para 2</b>','Yoo 16','Diseño de autor','1 dormitorio · piscinas y amenities del edificio')
S['04']=prop('cal/walmer-lagoon/g01.jpg','50% 50%','Playa Mansa · <b>hasta 4 personas</b>','Walmer L101','Primera línea, frente al mar','2 dormitorios · piscina con vista a la bahía · parrillero')
S['05']=prop('soc/nav/horizonte/g02.jpg','50% 55%','Playa Mansa · <b>hasta 7 personas</b>','Horizonte','3 suites frente al mar','Terraza con parrilla · piscina del edificio')
S['06']=prop('soc/ult/cap-ferrat/g16.jpg','50% 60%','Playa Brava · <b>hasta 9 personas</b>','Cap Ferrat','Ático dúplex con jacuzzi','3 dormitorios · terraza con barbacoa · piscina del edificio')
S['07']=prop('cal/redemption/g19.jpg','50% 55%','Barrio privado · <b>hasta 14 personas</b>','Redemption','Una casona para toda la familia','9 dormitorios · piscina, parque y parrillero techado')
DEF=[('Alexander Blvr','Roosevelt',4),('Artower','Playa Brava',4),('Chronos 1','Península',4),('Bravissima6','Playa Brava',6),('Mouette 3','Playa Mansa',7),('Neorama','Playa Mansa',8)]
LISTA=''.join(f'<div>▪&nbsp; {a} · {b} · hasta {c}</div>' for a,b,c in (EXTRAS if EXTRAS is not None else DEF))
S['08']=page(f'''<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 30%,#173352 0,#0d1b2a 65%)"></div>
<img src="{LOGO}" style="position:absolute;left:290px;top:90px;width:500px">
<div style="position:absolute;left:60px;top:280px;width:960px;text-align:center;font-family:Corm;font-weight:600;font-size:80px;line-height:1.05">Y más libres<br><i style="color:#e2c46e">para Navidad</i></div>
<div style="position:absolute;left:150px;top:500px;width:780px;font-size:34px;line-height:1.6;color:#e3e7ee;font-weight:500">{LISTA}</div>
<div style="position:absolute;left:0;top:930px;width:1080px;text-align:center"><span style="display:inline-block;background:linear-gradient(180deg,#e7cb78,#c9a84c);color:#0d1b2a;font-weight:600;font-size:52px;padding:24px 70px;border-radius:70px">phpunta.uy/reservas</span></div>
<div style="position:absolute;left:0;top:1080px;width:1080px;text-align:center;font-size:32px;color:#cfd5de;font-weight:500">Link en nuestra bio · WhatsApp 099 716 681</div>
<div style="position:absolute;left:0;bottom:60px;width:1080px;text-align:center;font-size:26px;letter-spacing:.14em;color:rgba(232,235,240,.72);font-weight:500">Reg. MINTUR 2011</div>''')
for k,v in S.items(): open(f's{k}.html','w').write(v)
