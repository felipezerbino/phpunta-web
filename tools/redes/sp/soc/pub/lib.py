import json, subprocess, time, os, sys
G='https://graph.facebook.com/v21.0'; PAGE='146197691913665'; IG='17841461497021482'
D=os.path.dirname(os.path.abspath(__file__))+'/'
SF=D+'state.json'
st=json.load(open(SF)) if os.path.exists(SF) else {}
def save():
    st.pop('ptok',None); json.dump(st,open(SF,'w'),indent=1,ensure_ascii=False)
def curl(args):
    out=subprocess.run(['curl','-sS']+args,capture_output=True,text=True).stdout
    try: return json.loads(out)
    except Exception: return {'raw':out[:500]}
_tok=[]
def ptok():   # el token de la página se pide cada vez y nunca se guarda en disco (el repo se versiona)
    if not _tok: _tok.append(curl([f'{G}/{PAGE}?fields=access_token'])['access_token'])
    return _tok[0]
def req(method,path,params=None,files=None,tok=None):
    url=f'{G}/{path}'
    args=['-X',method,url]
    p=dict(params or {})
    if tok: p['access_token']=tok
    for k,v in p.items():
        if not isinstance(v,str): v=json.dumps(v,ensure_ascii=False)
        args+=['--form-string',f'{k}={v}']
    for k,f in (files or {}).items(): args+=['-F',f'{k}=@{f}']
    return curl(args)
def get(path,tok=None):
    url=f'{G}/{path}'+(('&' if '?' in path else '?')+'access_token='+tok if tok else '')
    return curl([url])
