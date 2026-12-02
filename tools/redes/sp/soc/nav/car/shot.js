const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});const p=await b.newPage({viewport:{width:1080,height:1350}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
const out=process.argv[2];fs.mkdirSync(out,{recursive:true});
for(const f of fs.readdirSync(__dirname).filter(x=>/^s\d+\.html$/.test(x)).sort()){await p.goto('file://'+__dirname+'/'+f);await p.evaluate(()=>document.fonts.ready);
await p.evaluate(()=>Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>{i.onload=i.onerror=r}))));
await p.screenshot({path:out+'/'+f.replace('.html','.jpg'),type:'jpeg',quality:92});}
console.log('errors',errs);await b.close();})();
