// Historias diarias de propiedades (Instagram y Facebook), 1080x1920. Una foto entera y poco texto, con tres formatos para no repetir:
//   foto     = una línea que cuenta el momento + propiedad, fechas y precio.
//   cuenta   = cuánto sale por persona y por noche con la casa llena.
//   pregunta = una pregunta para que respondan la historia.
// Uso: node historia_dia.js guiones/<guion>.json   (guion = lista; molde: guiones/historias-enero.json)
// Corre la planilla, cotiza en el momento y saltea la que no esté libre. Deja ../media/historias/<id>.jpg y ../cola/<id>.json.
const fs = require('fs'), path = require('path'), { execFile, execFileSync } = require('child_process');
const API = 'https://phpunta-backend-production.up.railway.app', BK = '/home/user/phpunta-backend/';
const L = JSON.parse(fs.readFileSync(process.argv[2])), R = path.join(__dirname, '..');
const curl = u => new Promise((ok, mal) => execFile('curl', ['-sSf', '-m', '30', u], { maxBuffer: 3e7, encoding: 'buffer' }, (e, o) => e ? mal(new Error('sin respuesta de ' + u.slice(0, 70))) : ok(o)));
const usd = n => 'USD ' + String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, '.'), b64 = (b, t) => 'data:' + t + ';base64,' + b.toString('base64');
const M = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const fechas = p => { const [a, b] = [p.desde, p.hasta].map(x => new Date(x + 'T12:00Z')), m = d => M[d.getUTCMonth()]; return `del ${a.getUTCDate()}${m(a) === m(b) ? '' : ' de ' + m(a)} al ${b.getUTCDate()} de ${m(b)}`; };
(async () => {
  console.log(execFileSync('python3', [BK + 'docs/redes/planilla.py', ...new Set(L.map(p => p.slug))]).toString().trim().split('\n').pop());
  const ff = (n, a, w, s) => `@font-face{font-family:${n};font-weight:${w};font-style:${s || 'normal'};src:url(${b64(fs.readFileSync(BK + 'assets/fonts/' + a + '.ttf'), 'font/ttf')})}`;
  const css = ff('C', 'CormorantGaramond_600SemiBold', 600) + ff('C', 'CormorantGaramond_600SemiBold_Italic', 600, 'italic') + ff('J', 'Jost_500Medium', 500) + ff('J', 'Jost_600SemiBold', 600) + `
*{box-sizing:border-box;margin:0}.h{width:1080px;height:1920px;position:relative;overflow:hidden;color:#fff;font:500 42px/1.3 J;text-shadow:0 2px 14px #000a}.f{position:absolute;inset:0;background-size:cover}
.b{position:absolute;left:84px;right:84px;bottom:290px}.a{position:absolute;left:84px;right:84px;top:290px}.k{font:600 30px/1.2 J;letter-spacing:.16em;text-transform:uppercase}.t{font:italic 600 104px/1.02 C;text-wrap:balance}.g{font:600 230px/.9 J;letter-spacing:-.03em}
.p{margin-top:34px;padding-top:28px;border-top:3px solid #e2c46e}.p b{font:600 50px/1.2 J}.r{font-size:30px;margin-top:20px;opacity:.92}`;
  const pie = p => `<div class=p><b>${p.nombre} · ${p.zona}</b><br>${fechas(p)[0].toUpperCase() + fechas(p).slice(1)} · ${p.noches} noches<br>${usd(p.total)} con limpieza, hasta ${p.para} personas<div class=r>phpunta.uy/reservas · Reg. MINTUR 2011</div></div>`;
  const cuerpo = p => p.tipo === 'cuenta'
    ? `<div class=a><div class=k>Con la casa llena</div><div class=g style="margin:26px 0 18px">${usd(p.pp).slice(4)}</div><div style="font:600 48px/1.25 J">dólares por persona<br>y por noche</div></div><div class=b>${pie(p)}</div>`
    : `<div class=b>${p.tipo === 'pregunta' ? `<div class=k style="margin-bottom:22px">Respondenos por acá</div>` : ''}<div class=t>${p.linea}</div>${p.detalle ? `<div style="margin-top:22px">${p.detalle}</div>` : ''}${pie(p)}</div>`;
  await Promise.all(L.map(async p => { try {
    const [c, f] = await Promise.all([curl(`${API}/web/cotizar?slug=${p.slug}&desde=${p.desde}&hasta=${p.hasta}&huespedes=2`), curl(p.foto)]), q = JSON.parse(c);
    if (q.estado !== 'ok') { p.no = 'no está libre o sin precio (' + q.estado + ')'; return; }
    p.noches = Math.round((new Date(p.hasta) - new Date(p.desde)) / 864e5); p.total = q.total; p.pp = q.total / p.noches / p.para; p.img = b64(f, 'image/jpeg');
  } catch (e) { p.no = e.message; } }));
  fs.mkdirSync(path.join(R, 'media/historias'), { recursive: true });
  const b = await require('playwright').chromium.launch();
  await Promise.all(L.filter(p => !p.no).map(async p => {
    const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
    await pg.setContent(`<meta charset=utf8><style>${css}</style><div class=h><div class=f style="background-image:linear-gradient(${p.tipo === 'cuenta' ? '#0d1b2ab8,#0d1b2a40 45%' : '#0000 35%'},#0d1b2ad9 66%,#0d1b2af2),url(${p.img});background-position:${p.centro}"></div>${cuerpo(p)}</div>`);
    await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(150);
    if (await pg.evaluate(() => [...document.querySelectorAll('.b,.a')].some(e => { const r = e.getBoundingClientRect(); return r.top < 250 || r.bottom > 1670 || e.scrollWidth > e.clientWidth; }))) console.log('OJO: se sale de la zona segura', p.id);
    await pg.screenshot({ path: path.join(R, 'media/historias', p.id + '.jpg'), type: 'jpeg', quality: 92 });
    const rg = { slug: p.slug, desde: p.desde, hasta: p.hasta };
    fs.writeFileSync(path.join(R, 'cola', p.id + '.json'), JSON.stringify({ id: p.id, cuando: p.cuando, controles: { planilla: [p.slug], libre: [rg], precios: [{ ...rg, total: p.total, tolerancia_pct: 3 }], si_falla_borrar_fb: [] }, acciones: [{ tipo: 'historia', imagen: `media/historias/${p.id}.jpg` }] }, null, 1));
  }));
  await b.close();
  for (const p of L) console.log(p.id, p.no ? 'SALTEADA: ' + p.no : `${usd(p.total)} · ${usd(p.pp)} por persona y noche`);
})().catch(e => { console.error('FRENADO:', e.message); process.exit(1); });
