// Historia 1080x1920 desde la foto ORIGINAL (no desde la portada del post), con una línea corta abajo.
// Uso: node historia_foto.js <foto.jpg> <salida.jpg> "<rótulo>" "<línea>" [posición horizontal, 50%] ["<texto chico>"]
const fs = require('fs'), [, , foto, sal, k, t, pos = '50%', d = ''] = process.argv, F = '/home/user/phpunta-backend/assets/fonts/';
const b64 = (f, m) => `data:${m};base64,` + fs.readFileSync(f).toString('base64'), ff = (n, a, s) => `@font-face{font-family:${n};font-style:${s};src:url(${b64(F + a + '.ttf', 'font/ttf')})}`;
(async () => {
  const b = await require('playwright').chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.setContent(`<meta charset=utf8><style>${ff('C', 'CormorantGaramond_600SemiBold_Italic', 'italic')}${ff('J', 'Jost_500Medium', 'normal')}*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;position:relative;color:#fff;text-shadow:0 2px 14px #000a;background:linear-gradient(#0000 45%,#0d1b2ad0 74%,#0d1b2af5),url(${b64(foto, 'image/jpeg')}) ${pos} 50%/cover}
.b{position:absolute;left:90px;right:90px;bottom:255px;font:38px/1.35 J}.k{font-size:30px;letter-spacing:.18em;text-transform:uppercase}.t{font:italic 118px/1.02 C;margin:18px 0 22px;text-wrap:balance}.r{font-size:28px;margin-top:34px;opacity:.9}</style><div class=b><div class=k>${k}</div><div class=t>${t}</div>${d}<div class=r>Premium Host Punta · Reg. MINTUR 2011</div></div>`);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
  if (await p.evaluate(() => { const e = document.querySelector('.b'), r = e.getBoundingClientRect(); return r.top < 250 || r.bottom > 1670 || e.scrollWidth > e.clientWidth; })) console.log('OJO: se sale de la zona segura');
  await p.screenshot({ path: sal, type: 'jpeg', quality: 93 }); await b.close();
})();
