# Uso: python3 w1_historia.py reel|zonas|equipo|navidad [--dry]
import sys,os,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
key=sys.argv[1]; dry='--dry' in sys.argv
t=ptok()
SOC='/home/user/phpunta-web/tools/redes/sp/soc/'
FILES={'reel':SOC+'out/01_reel_redemption.mp4','zonas':SOC+'w1hist/zonas.jpg','equipo':SOC+'w1hist/equipo.jpg','navidad':SOC+'w1hist/navidad.jpg'}
f=FILES[key]; video=f.endswith('.mp4')
if st.get(f'h1_{key}_ig') and st.get(f'h1_{key}_fb') and not dry: print('YA PUBLICADA',key); sys.exit(0)
def wait(c):
    for _ in range(60):
        s=get(f'{c}?fields=status_code,status',t)
        if s.get('status_code')=='FINISHED': return
        if s.get('status_code') in ('ERROR','EXPIRED'): print('ERROR',s); sys.exit(1)
        time.sleep(5)
    print('TIMEOUT'); sys.exit(1)
# --- Instagram
if not st.get(f'h1_{key}_ig'):
    if video:
        r=req('POST',f'{IG}/media',{'media_type':'STORIES','upload_type':'resumable'},tok=t); c=r['id']
        u=curl(['-X','POST',f'https://rupload.facebook.com/ig-api-upload/v21.0/{c}','-H',f'Authorization: OAuth {t}','-H','offset: 0','-H',f'file_size: {os.path.getsize(f)}','--data-binary',f'@{f}'])
        print('upload',u)
    else:
        r=req('POST',f'{PAGE}/photos',{'published':'false'},{'source':f},tok=t); pid=r['id']
        if not dry: st[f'h1_{key}_ph']=pid; save()
        src=get(f'{pid}?fields=images',t)['images'][0]['source']
        r=req('POST',f'{IG}/media',{'media_type':'STORIES','image_url':src},tok=t); c=r['id']
    wait(c)
    if dry: print('DRY OK IG contenedor',c)
    else:
        r=req('POST',f'{IG}/media_publish',{'creation_id':c},tok=t)
        if 'id' not in r: print('ERROR ig',r); sys.exit(1)
        st[f'h1_{key}_ig']=r['id']; save(); print('IG',r['id'])
# --- Facebook
if not dry and not st.get(f'h1_{key}_fb'):
    if video:
        r=req('POST',f'{PAGE}/video_stories',{'upload_phase':'start'},tok=t); v=r['video_id']
        u=curl(['-X','POST',f'https://rupload.facebook.com/video-upload/v21.0/{v}','-H',f'Authorization: OAuth {t}','-H','offset: 0','-H',f'file_size: {os.path.getsize(f)}','--data-binary',f'@{f}'])
        print('upload fb',u)
        r=req('POST',f'{PAGE}/video_stories',{'upload_phase':'finish','video_id':v},tok=t)
    else:
        pid=st.get(f'h1_{key}_ph') or req('POST',f'{PAGE}/photos',{'published':'false'},{'source':f},tok=t)['id']
        r=req('POST',f'{PAGE}/photo_stories',{'photo_id':pid},tok=t)
    if not r.get('success'): print('ERROR fb',r); sys.exit(1)
    st[f'h1_{key}_fb']=r.get('post_id') or 'ok'; save(); print('FB',r)
