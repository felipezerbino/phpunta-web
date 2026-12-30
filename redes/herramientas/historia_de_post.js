// Pasa la portada de un post (1080x1350) a historia (1080x1920) SIN cortarla: estira el cielo hacia arriba y suma abajo un
// degradé navy con el registro. Una historia que no es 9:16 sale cortada a los costados (pasó el 29 y 30-dic).
// Uso: node historia_de_post.js <portada.jpg> <salida.jpg> [px de cielo liso arriba, 200] [izq = registro a la izquierda]
// Sirve si arriba hay cielo o fondo liso. Si no (palmeras, techos), usar la foto original: historia_foto.js
const fs = require('fs'), [, , ent, sal, cielo = 200, lado] = process.argv, C = +cielo;
const img = 'data:image/jpeg;base64,' + fs.readFileSync(ent).toString('base64'), F = '/home/user/phpunta-backend/assets/fonts/Jost_500Medium.ttf';
(async () => {
  const b = await require('playwright').chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.setContent(`<style>@font-face{font-family:J;src:url(data:font/ttf;base64,${fs.readFileSync(F).toString('base64')})}*{margin:0}</style><canvas width=1080 height=1920></canvas><span style="font:28px J">.</span>`);
  await p.evaluate(async ([src, C, izq]) => {
    await document.fonts.load('28px J'); const i = new Image(); i.src = src; await i.decode();
    const T = 330, x = document.querySelector('canvas').getContext('2d'), H = 1350;
    x.imageSmoothingQuality = 'high';
    x.drawImage(i, 0, H - 40, 1080, 40, 0, T + H - 1, 1080, 1920 - T - H + 1);
    x.drawImage(i, 0, 0, 1080, H, 0, T, 1080, H);
    x.drawImage(i, 0, 0, 1080, C, 0, 0, 1080, T + C);
    const g = x.createLinearGradient(0, T + H - 200, 0, 1920); g.addColorStop(0, '#0d1b2a00'); g.addColorStop(.75, '#0d1b2af2'); g.addColorStop(1, '#0d1b2a');
    x.fillStyle = g; x.fillRect(0, T + H - 200, 1080, 1920);
    x.fillStyle = '#ffffffd9'; x.font = '28px J'; x.textAlign = izq ? 'left' : 'center'; x.fillText('Premium Host Punta · Reg. MINTUR 2011', izq ? 90 : 540, 1655);
  }, [img, C, lado === 'izq']);
  await (await p.$('canvas')).screenshot({ path: sal, type: 'jpeg', quality: 93 }); await b.close();
})();
