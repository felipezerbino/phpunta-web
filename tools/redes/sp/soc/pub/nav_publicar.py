# Carrusel Navidad (aprobado por Felipe: "Seguir", 1-dic). Uso: python3 nav_publicar.py [--dry]
# Recuenta lo libre del 24 al 27/12, actualiza placas y texto, y publica en Facebook e Instagram.
import sys,os,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
dry='--dry' in sys.argv
CAR='/home/user/phpunta-web/tools/redes/sp/soc/nav/car/'
B='https://phpunta-backend-production.up.railway.app'
FEAT=['yoo','walmer-lagoon','horizonte','cap-ferrat','redemption']
INFO={'alexander-boulevard':('Alexander Blvr','Roosevelt',4),'artower':('Artower','Playa Brava',4),'chronos':('Chronos 1','Península',4),
      'bravissima6':('Bravissima6','Playa Brava',6),'mouette':('Mouette 3','Playa Mansa',7),'neorama':('Neorama','Playa Mansa',8)}
ZONA={'roosevelt':'Roosevelt','brava':'Playa Brava','mansa':'Playa Mansa','peninsula':'Península','montevideo':'Montevideo'}
if st.get('nav_fb') and st.get('nav_ig') and not dry: print('YA PUBLICADO',st['nav_fb'],st['nav_ig']); sys.exit(0)
r=json.loads(subprocess.run(['curl','-s',f'{B}/web/buscar?desde=2026-12-24&hasta=2026-12-27'],capture_output=True,text=True).stdout)['resultados']
libres=sorted(k for k,v in r.items() if v.get('libre') and v.get('cumple_minimo'))
N=len(libres); faltan=[f for f in FEAT if f not in libres]
print('libres',N,libres)
if faltan: print('NO PUBLICAR: se ocupó',faltan); sys.exit(2)
if N<4: print('NO PUBLICAR: quedan menos de 4'); sys.exit(2)
cat={p['slug']:p for p in json.loads(subprocess.run(['curl','-s',f'{B}/web/catalogo'],capture_output=True,text=True).stdout)['propiedades']}
extras=[]
for s in libres:
    if s in FEAT: continue
    if s in INFO: extras.append(INFO[s])
    else:
        p=cat.get(s,{}); extras.append(((p.get('titulo') or s).split(',')[0],ZONA.get(p.get('barrio'),'Punta del Este'),p.get('huespedes') or ''))
extras.sort(key=lambda x:(x[2] if isinstance(x[2],int) else 99))
subprocess.run(['python3','mk.py',str(N),json.dumps(extras,ensure_ascii=False)],cwd=CAR,check=True)
o=subprocess.run(['node','shot.js',CAR+'out'],cwd=CAR,capture_output=True,text=True,env={**os.environ,'NODE_PATH':CAR+'../../reel1/node_modules:/opt/node-tools/node_modules'})
print(o.stdout.strip()[-200:]); assert "errors []" in o.stdout
C=json.load(open(D+'captions.json'))
def cap(k):
    c=C[k]['navidad'].replace('Quedan 11 propiedades',f'Quedan {N} propiedades')
    c=c.replace('…y 6 más en el carrusel.',f'…y {len(extras)} más en el carrusel.' if extras else '').replace('\n\n\n','\n\n')
    assert 'Reg. MINTUR 2011' in c; return c
print(cap('ig'))
files=[CAR+f'out/s0{i}.jpg' for i in range(1,8)]
if dry: print('DRY OK: placas en',CAR+'out'); sys.exit(0)
t=ptok()
ids=st.setdefault('nav_fbph',[])
if len(ids)<7:
    ids.clear()
    for f in files:
        x=req('POST',f'{PAGE}/photos',{'published':'false'},{'source':f},tok=t)
        if 'id' not in x: print('ERROR foto',x); sys.exit(1)
        ids.append(x['id']); save()
if not st.get('nav_fb'):
    x=req('POST',f'{PAGE}/feed',{'message':cap('fb'),'attached_media':[{'media_fbid':i} for i in ids]},tok=t)
    if 'id' not in x: print('ERROR fb',x); sys.exit(1)
    st['nav_fb']=x['id']; save(); print('FB',x['id'])
if not st.get('nav_ig'):
    first=cap('ig').split('\n')[0][:40]
    for m in get(f'{IG}/media?fields=caption,permalink&limit=10',t).get('data',[]):
        if (m.get('caption') or '').startswith(first): st['nav_ig']=m['permalink']; save(); print('YA EN IG',m['permalink']); sys.exit(0)
    def wait(c):
        for _ in range(40):
            s=get(f'{c}?fields=status_code',t).get('status_code')
            if s=='FINISHED': return
            if s in ('ERROR','EXPIRED'): print('ERROR',c,s); sys.exit(1)
            time.sleep(6)
        print('TIMEOUT'); sys.exit(1)
    kids=[]
    for pid in ids:
        url=get(f'{pid}?fields=images',t)['images'][0]['source']
        x=req('POST',f'{IG}/media',{'image_url':url,'is_carousel_item':'true'},tok=t)
        if 'id' not in x: print('ERROR hijo',x); sys.exit(1)
        kids.append(x['id'])
    for k in kids: wait(k)
    x=req('POST',f'{IG}/media',{'media_type':'CAROUSEL','children':','.join(kids),'caption':cap('ig')},tok=t); cid=x['id']; wait(cid)
    p=req('POST',f'{IG}/media_publish',{'creation_id':cid},tok=t)
    if 'id' not in p: print('ERROR ig',p); sys.exit(1)
    pl=get(f"{p['id']}?fields=permalink",t).get('permalink'); st['nav_ig']=pl or p['id']; save(); print('IG',pl)
