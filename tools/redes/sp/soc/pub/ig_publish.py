# Uso: python3 ig_publish.py reel|zonas|equipo [--dry]
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
key=sys.argv[1]; dry='--dry' in sys.argv
t=ptok()
FBPOST={'reel':'146197691913665_122291432498093504','zonas':'146197691913665_122291432204093504','equipo':'146197691913665_122291445920093504'}
FBPH={'zonas':["122291431820093504","122291431964093504","122291432006093504","122291432048093504","122291432090093504","122291432132093504","122291432174093504"],
      'equipo':["122291445740093504", "122291445788093504", "122291445836093504", "122291445878093504"]}
FBREEL='1429573515830187'
REEL_FILE='/home/user/phpunta-web/tools/redes/sp/soc/out/01_reel_redemption.mp4'
if st.get(f'ig_{key}') and not dry: print('YA PUBLICADO', st[f'ig_{key}']); sys.exit(0)
# caption: el aprobado (captions.json) o, si no está, el del post programado de FB
try: cap=json.load(open(D+'captions.json'))['ig'][key]
except Exception:
    m=get(f'{FBPOST[key]}?fields=message',t)['message']
    cap=m.replace('https://phpunta.uy/reservas','phpunta.uy/reservas (link en la bio)')
assert 'Reg. MINTUR 2011' in cap
# no publicar dos veces: mirar lo último publicado en IG
first=cap.split('\n')[0][:40]
for m in get(f'{IG}/media?fields=caption,timestamp,permalink&limit=10').get('data',[]):
    if (m.get('caption') or '').startswith(first) and not dry: print('YA ESTA EN IG', m['permalink']); st[f'ig_{key}']=m['permalink']; save(); sys.exit(0)
def wait(cid):
    for i in range(40):
        s=get(f'{cid}?fields=status_code,status',t)
        if s.get('status_code')=='FINISHED': return
        if s.get('status_code') in ('ERROR','EXPIRED'): print('ERROR container',cid,s); sys.exit(1)
        time.sleep(6)
    print('TIMEOUT container',cid); sys.exit(1)
if key=='reel':
    r=req('POST',f'{IG}/media',{'media_type':'REELS','upload_type':'resumable','share_to_feed':'true','caption':cap,'thumb_offset':'1900'},tok=t)
    cid=r['id']
    if os.path.exists(REEL_FILE):
        u=curl(['-X','POST',f'https://rupload.facebook.com/ig-api-upload/v21.0/{cid}','-H',f'Authorization: OAuth {t}','-H','offset: 0','-H',f'file_size: {os.path.getsize(REEL_FILE)}','--data-binary',f'@{REEL_FILE}'])
    else:
        src=get(f'{FBREEL}?fields=source',t)['source']
        u=curl(['-X','POST',f'https://rupload.facebook.com/ig-api-upload/v21.0/{cid}','-H',f'Authorization: OAuth {t}','-H',f'file_url: {src}'])
    print('upload',u); wait(cid)
else:
    kids=[]
    for pid in FBPH[key]:
        url=get(f'{pid}?fields=images',t)['images'][0]['source']
        r=req('POST',f'{IG}/media',{'image_url':url,'is_carousel_item':'true'},tok=t)
        if 'id' not in r: print('ERROR child',r); sys.exit(1)
        kids.append(r['id'])
    for k in kids: wait(k)
    r=req('POST',f'{IG}/media',{'media_type':'CAROUSEL','children':','.join(kids),'caption':cap},tok=t)
    if 'id' not in r: print('ERROR carousel',r); sys.exit(1)
    cid=r['id']; wait(cid)
if dry: print('DRY OK, container listo sin publicar:',cid); sys.exit(0)
p=req('POST',f'{IG}/media_publish',{'creation_id':cid},tok=t)
if 'id' not in p: print('ERROR publish',p); sys.exit(1)
pl=get(f"{p['id']}?fields=permalink",t).get('permalink')
st[f'ig_{key}']=pl or p['id']; save(); print('PUBLICADO',pl)
