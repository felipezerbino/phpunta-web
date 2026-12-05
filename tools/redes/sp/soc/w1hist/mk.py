S='file:///home/user/phpunta-web/tools/redes/sp/soc/'
F='file:///home/user/phpunta-web/tools/redes/sp/fonts/'
LOGO=S+'../n3/logo.png'
import sys
NAV=sys.argv[1] if len(sys.argv)>1 else '11'
CSS=f'''<style>
@font-face{{font-family:Jost;font-weight:500;src:url({F}Jost_500Medium.ttf)}}
@font-face{{font-family:Jost;font-weight:600;src:url({F}Jost_600SemiBold.ttf)}}
@font-face{{font-family:Corm;font-weight:600;src:url({F}CormorantGaramond_600SemiBold.ttf)}}
@font-face{{font-family:Corm;font-weight:600;font-style:italic;src:url({F}CormorantGaramond_600SemiBold_Italic.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;font-family:Jost,sans-serif;color:#fff;-webkit-font-smoothing:antialiased;position:relative;background:radial-gradient(ellipse at 50% 38%,#183757 0,#0d1b2a 70%)}}
.c{{position:absolute;left:0;width:1080px;text-align:center}}
.k{{font-size:30px;letter-spacing:.32em;color:#e2c46e;font-weight:600}}
.t{{font-family:Corm;font-weight:600;font-size:104px;line-height:1.02}}
.t i{{color:#e2c46e}}
.s{{font-size:38px;color:#dfe5ee;font-weight:500;line-height:1.4}}
.s b{{color:#e2c46e;font-weight:600}}
.cta{{font-size:32px;color:#e3e7ee;font-weight:500;line-height:1.45}}
.cta b{{color:#e2c46e;font-weight:600}}
.leg{{font-size:22px;letter-spacing:.14em;color:rgba(232,235,240,.6);font-weight:500}}
.pill{{display:inline-block;background:#e2c46e;color:#0d1b2a;font-weight:600;font-size:34px;padding:14px 38px;border-radius:50px}}
</style>'''
def page(b): return f'<!doctype html><html><head><meta charset="utf-8">{CSS}</head><body>{b}</body></html>'
P={}
P['zonas']=page(f'''<div class="c k" style="top:240px">NUEVO EN EL PERFIL</div>
<img src="{S}out/02_carrusel_zonas/s01.jpg" style="position:absolute;left:150px;top:320px;width:780px;border-radius:26px;box-shadow:0 30px 80px rgba(0,0,0,.5);border:3px solid rgba(226,196,110,.6)">
<div class="c s" style="top:1330px">La Península, la Mansa, la Brava,<br>Roosevelt o una casa con parque:<br><b>cuál es la tuya, en 7 placas</b></div>
<div class="c" style="top:1560px"><span class="pill">Mirala completa en el perfil</span></div>
<div class="c leg" style="top:1690px">Reg. MINTUR 2011</div>''')
P['equipo']=page(f'''<img src="{LOGO}" style="position:absolute;left:330px;top:230px;width:420px">
<div class="c k" style="top:360px">ATENCIÓN AL HUÉSPED</div>
<div class="c t" style="top:420px">Quién te recibe<br><i>en Punta del Este</i></div>
<img src="{S}car2/cara1.jpg" style="position:absolute;left:120px;top:740px;width:400px;height:400px;border-radius:50%;border:5px solid #e2c46e;object-fit:cover">
<img src="{S}car2/cara2.jpg" style="position:absolute;left:560px;top:740px;width:400px;height:400px;border-radius:50%;border:5px solid #e2c46e;object-fit:cover">
<div style="position:absolute;left:120px;top:1170px;width:400px;text-align:center;font-family:Corm;font-weight:600;font-size:72px">Xavier</div>
<div style="position:absolute;left:560px;top:1170px;width:400px;text-align:center;font-family:Corm;font-weight:600;font-size:72px">Emiliano</div>
<div style="position:absolute;left:100px;top:1258px;width:440px;text-align:center;font-size:28px;color:#e2c46e;font-weight:600;line-height:1.3">Arquitecto y docente,<br>experto en tecnologías<br>sustentables</div>
<div style="position:absolute;left:540px;top:1258px;width:440px;text-align:center;font-size:28px;color:#e2c46e;font-weight:600;line-height:1.3">Experto en recepción de<br>hotelería de alta gama</div>
<div class="c s" style="top:1420px">Te acompañan antes y durante tu estadía,<br>por WhatsApp y en persona.</div>
<div class="c" style="top:1580px"><span class="pill">Conocelos en el perfil</span></div>
<div class="c leg" style="top:1700px">Reg. MINTUR 2011</div>''')
def ph(src,left,name,pos='50% 50%'):
    return f'''<div style="position:absolute;left:{left}px;top:740px;width:300px;height:400px;border-radius:22px;overflow:hidden;border:3px solid rgba(226,196,110,.55)">
<img src="{src}" style="width:100%;height:100%;object-fit:cover;object-position:{pos}">
<div style="position:absolute;left:0;bottom:0;width:100%;padding:60px 12px 16px;background:linear-gradient(180deg,rgba(13,27,42,0),rgba(13,27,42,.9));font-family:Corm;font-weight:600;font-size:34px;line-height:1.1;text-align:center">{name}</div></div>'''
# Zona segura (regla 5-dic): todo el texto entre y=480 y y=1400.
P['navidad']=page(f'''<div class="c k" style="top:490px">24 AL 27 DE DICIEMBRE</div>
<div class="c t" style="top:545px;font-size:88px">Navidad en <i>Punta del Este</i></div>
{ph(S+'../cal/redemption/g19.jpg',60,'Redemption<br>hasta 14')}
{ph(S+'ult/mouette/g02.jpg',390,'Mouette<br>frente a la Mansa','50% 55%')}
{ph(S+'ult/cap-ferrat/g16.jpg',720,'Cap Ferrat<br>Playa Brava','50% 60%')}
<div class="c s" style="top:1175px">Quedan <b>{NAV} propiedades libres</b><br>para el finde largo</div>
<div class="c cta" style="top:1300px">Reservá en <b>phpunta.uy/reservas</b> · link en la bio</div>
<div class="c leg" style="top:1362px">Reg. MINTUR 2011</div>''')
for k,v in P.items(): open(f'{k}.html','w').write(v)
