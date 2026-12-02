#!/usr/bin/env python3
"""Publicaciones de redes de PHPunta ya aprobadas por Felipe (calendario de contenidos).
Uso:  python3 tools/redes/publicar.py <accion> [--dry]
  carrusel-ig <zonas|equipo>   publica en Instagram el carrusel (Facebook lo programa Meta)
  historia <zonas|equipo>      publica la Historia en Instagram y Facebook
  historia-navidad             recuenta lo libre 24-27/12, rehace la placa y publica la Historia
  carrusel-navidad             recuenta, rehace las placas y publica en Facebook e Instagram
Todo lo que no sea esta lista se rechaza. --dry arma todo sin publicar."""
import sys,os,subprocess,json
H=os.path.dirname(os.path.abspath(__file__))+'/sp/soc/'
B='https://phpunta-backend-production.up.railway.app'
a=sys.argv[1:]; dry=['--dry'] if '--dry' in a else []; a=[x for x in a if x!='--dry']
def run(cmd,cwd=None,env=None):
    r=subprocess.run(cmd,cwd=cwd,env=env); sys.exit(r.returncode) if r.returncode else None
if a[:1]==['carrusel-ig'] and len(a)==2 and a[1] in ('zonas','equipo'):
    run(['python3',H+'pub/ig_publish.py',a[1]]+dry)
elif a[:1]==['historia'] and len(a)==2 and a[1] in ('zonas','equipo'):
    run(['python3',H+'pub/w1_historia.py',a[1]]+dry)
elif a==['historia-navidad']:
    r=json.loads(subprocess.run(['curl','-s',f'{B}/web/buscar?desde=2026-12-24&hasta=2026-12-27'],capture_output=True,text=True).stdout)['resultados']
    libres=[k for k,v in r.items() if v.get('libre') and v.get('cumple_minimo')]
    print('libres',len(libres))
    falt=[s for s in ('redemption','mouette','cap-ferrat') if s not in libres]
    if falt: print('NO PUBLICAR: se ocupó',falt); sys.exit(2)
    if len(libres)<4: print('NO PUBLICAR: quedan menos de 4'); sys.exit(2)
    run(['python3','mk.py',str(len(libres))],cwd=H+'w1hist')
    o=subprocess.run(['node','shot.js'],cwd=H+'w1hist',capture_output=True,text=True); print(o.stdout.strip()[-200:])
    if 'errors []' not in o.stdout: print('ERROR al dibujar la placa'); sys.exit(1)
    if dry: print('DRY OK historia navidad'); sys.exit(0)
    run(['python3',H+'pub/w1_historia.py','navidad'])
elif a==['carrusel-navidad']:
    run(['python3',H+'pub/nav_publicar.py']+dry)
else:
    print(__doc__); sys.exit(64)
