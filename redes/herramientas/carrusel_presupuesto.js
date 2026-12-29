// Carrusel "¿Qué te da tu presupuesto?": misma semana, tres propiedades de precios distintos.
// Uso: node carrusel_presupuesto.js guiones/<guion>.json
// Cotiza EN EL MOMENTO en la central, frena si algo no está libre o se movió más de 3% de lo aprobado, y deja las imágenes en
// ../media/<media>/ y la pieza en ../cola/<id>.json (Instagram + historia). El texto de Facebook queda en ../media/<media>/facebook.txt.
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const API = 'https://phpunta-backend-production.up.railway.app', F = '/home/user/phpunta-backend/assets/fonts/';
const G = JSON.parse(fs.readFileSync(process.argv[2])), R = path.join(__dirname, '..'), OUT = path.join(R, 'media', G.media);
const curl = u => execFileSync('curl', ['-sSf', '-m', '40', u], { maxBuffer: 3e7 });
const usd = n => 'USD ' + String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, '.');
const b64 = (b, t) => 'data:' + t + ';base64,' + b.toString('base64');
(async () => {
  const noches = Math.round((new Date(G.hasta) - new Date(G.desde)) / 864e5), P = G.propiedades;
  for (const p of P) {
    const c = JSON.parse(curl(`${API}/web/cotizar?slug=${p.slug}&desde=${G.desde}&hasta=${G.hasta}&huespedes=2`));
    if (c.estado !== 'ok') throw new Error(p.slug + ' ya no está libre o sin precio: ' + c.estado);
    const a = G.aprobados[p.slug]; if (Math.abs(c.total - a) / a > .03) throw new Error(`${p.slug} pasó de ${a} a ${c.total}: más de 3%`);
    p.total = c.total; p.pp = Math.round(c.total / noches / p.para); p.img = b64(curl(p.foto), 'image/jpeg');
  }
  const min = P.reduce((a, b) => b.pp < a.pp ? b : a), max = Math.max(...P.map(p => p.pp));
  const hoy = new Intl.DateTimeFormat('es', { day: 'numeric', month: 'long', timeZone: 'America/Montevideo' }).format(new Date());
  const ff = (n, a, w, s) => `@font-face{font-family:${n};font-weight:${w};font-style:${s || 'normal'};src:url(${b64(fs.readFileSync(F + a + '.ttf'), 'font/ttf')})}`;
  const css = ff('C', 'CormorantGaramond_600SemiBold', 600) + ff('C', 'CormorantGaramond_600SemiBold_Italic', 600, 'italic') + ff('J', 'Jost_400Regular', 400) + ff('J', 'Jost_500Medium', 500) + ff('J', 'Jost_600SemiBold', 600) + `
*{box-sizing:border-box;margin:0}.l{width:1080px;height:1350px;position:relative;overflow:hidden;background:#0d1b2a;color:#fff;font:400 34px/1.35 J}
.f{position:absolute;inset:0;background-size:cover}.k{font:600 27px/1 J;letter-spacing:.22em;text-transform:uppercase;color:#e2c46e}.t{font:italic 600 92px/1.02 C}
.p .f{bottom:auto;height:830px}.p .b{position:absolute;left:84px;right:84px;top:876px}.p .u{font:600 118px/1 J;margin:20px 0 14px}.p .n{font:italic 600 62px/1 C}.p .n i{font-size:44px;color:#a9bacb}.p .d{margin-top:20px;color:#dfe6ee;font-size:35px}
.r{background:#faf7f0;color:#0d1b2a;padding:150px 84px}.r .k,.k.o{color:#a88a3a}.r .t{margin:26px 0 96px}.r b{font:600 38px/1 J}.r .x{display:flex;align-items:center;gap:26px;margin:18px 0 56px}.r .x i{height:66px;border-radius:8px;background:#dacfb6}.r .x.m i{background:#c9a84c}.r .x span{font:600 50px/1 J}
.z{padding:290px 84px}.z .t{font-size:104px;margin:28px 0 110px}
.h{width:1080px;height:1920px;text-align:center}.h .b{position:absolute;left:80px;right:80px;top:1010px;text-shadow:0 2px 14px #0009}.h .t{font-size:118px;font-style:normal;margin-top:24px}.h .bt{display:inline-block;margin:44px 0 26px;padding:26px 58px;border-radius:60px;background:#dcbb5e;color:#0d1b2a;font:600 46px/1 J;text-shadow:none}`;
  const por = b64(curl(G.portada.foto), 'image/jpeg'), hi = b64(curl(G.historia.foto), 'image/jpeg');
  const foto = (i, c, g) => `<div class=f style="background-image:${g ? g + ',' : ''}url(${i});background-position:${c}"></div>`;
  const L = [
    `<div class=l>${foto(por, G.portada.centro, 'linear-gradient(#0000 56%,#0d1b2ab3 78%,#0d1b2af2 100%)')}<div style="position:absolute;left:84px;right:40px;bottom:120px;text-shadow:0 2px 16px #000b"><div class=k style="color:#fff">Una semana de ${G.mes}</div><div class=t style="margin-top:20px;font-size:90px;white-space:nowrap">¿Qué te da tu presupuesto?</div></div></div>`,
    ...P.map(p => `<div class="l p">${foto(p.img, p.centro)}<div class=b><div class=k>${noches} noches · para ${p.para}</div><div class=u>${usd(p.total)}</div><div class=n style="font-style:italic">${p.nombre} <i>· ${p.zona}</i></div><div class=d>${p.texto}</div></div></div>`),
    `<div class="l r"><div class=k>Por persona y por noche</div><div class=t>La más cara<br>no es la más cara.</div>${P.map(p => `<b>${p.nombre}</b> <span style="color:#676879">· ${p.para} personas</span><div class="x${p === min ? ' m' : ''}"><i style="width:${Math.round(660 * p.pp / max)}px"></i><span>${usd(p.pp)}</span></div>`).join('')}<div style="color:#676879;font-size:32px">Con la casa llena, limpieza incluida.</div></div>`,
    `<div class="l z"><div class=k>${G.fechas}</div><div class=t>Las tres están libres.</div><div style="color:#dfe6ee;font-size:38px">Precios al ${hoy} para esas fechas, con la limpieza incluida. Cambian con la disponibilidad.</div><div style="font:600 48px/1.3 J;margin-top:90px">Reservá directo en phpunta.uy/reservas</div><div style="font-size:40px;margin-top:10px">o por WhatsApp +598 99 716 681</div><div style="position:absolute;bottom:110px;color:#a9bacb;font-size:28px">Premium Host Punta · Reg. MINTUR 2011</div></div>`,
    `<div class="l h">${foto(hi, G.historia.centro, 'linear-gradient(#0000 40%,#0d1b2ad9 66%)')}<div class=b><div class=k>Una semana de ${G.mes}</div><div class=t>3 presupuestos,<br><span style="font-style:italic;color:#e2c46e">3 apartamentos</span></div><div style="font-size:42px;margin-top:30px">${G.fechas[0].toUpperCase() + G.fechas.slice(1)}, las tres libres</div><div class=bt>Mirá el post</div><div style="font-size:38px">Reservá en phpunta.uy</div><div style="font-size:28px;color:#dfe6ee;margin-top:18px">Reg. MINTUR 2011</div></div></div>`];
  fs.mkdirSync(OUT, { recursive: true });
  const b = await require('playwright').chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const nom = [...L.keys()].map(i => i < L.length - 1 ? '0' + (i + 1) + '.jpg' : 'historia.jpg');
  for (let i = 0; i < L.length; i++) {
    await pg.setContent(`<meta charset=utf8><style>${css}</style>${L[i]}`); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(150);
    const mal = await pg.evaluate(() => { const l = document.querySelector('.l'); return l.scrollHeight > l.clientHeight || l.scrollWidth > l.clientWidth; }); if (mal) console.log('OJO: no entra', nom[i]);
    await (await pg.$('.l')).screenshot({ path: path.join(OUT, nom[i]), type: 'jpeg', quality: 93 });
  }
  await b.close();
  const texto = (link, fin) => `¿Qué te da tu presupuesto en Punta? 💭\n\nMisma semana, ${G.fechas}, tres apartamentos:\n\n${P.map(p => `▪️ ${usd(p.total)} · ${p.nombre} (${p.zona}): ${p.texto[0].toLowerCase() + p.texto.slice(1)} Para ${p.para}.${link ? ` phpunta.uy/reservas/${p.slug}/` : ''}`).join('\n')}\n\nCon la casa llena, la más económica por persona es ${min.nombre}: ${usd(min.pp)} por noche.\n\nPrecios al ${hoy}, ${noches} noches con la limpieza incluida. Cambian con la disponibilidad.\n\n${fin}\n\nReg. MINTUR 2011\n${G.etiquetas}`;
  fs.writeFileSync(path.join(OUT, 'facebook.txt'), texto(true, 'Reservá directo: https://phpunta.uy/reservas/'));
  const cola = path.join(R, 'cola', G.id + '.json'), antes = fs.existsSync(cola) ? JSON.parse(fs.readFileSync(cola)) : null, rg = x => ({ slug: x.slug, desde: G.desde, hasta: G.hasta });
  fs.writeFileSync(cola, JSON.stringify({ id: G.id, cuando: G.cuando, fb: antes ? antes.fb : 'Facebook: FALTA programarlo en Meta', controles: { planilla: P.map(p => p.slug), libre: P.map(rg), precios: P.map(p => ({ ...rg(p), total: p.total, tolerancia_pct: 3 })), si_falla_borrar_fb: antes ? antes.controles.si_falla_borrar_fb : [] },
    acciones: [{ tipo: 'ig_carrusel', imagenes: nom.slice(0, -1).map(n => `media/${G.media}/${n}`), texto: texto(false, 'Reservá directo en phpunta.uy/reservas (link en la bio)') }, { tipo: 'historia', imagen: `media/${G.media}/historia.jpg` }] }, null, 1));
  console.log(P.map(p => p.slug + ' ' + p.total + ' (' + p.pp + ')').join(' · ') + '\n' + texto(false, ''));
})().catch(e => { console.error('FRENADO:', e.message); process.exit(1); });
