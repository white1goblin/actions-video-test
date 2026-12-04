// node render.mjs outdir a b  (frames inclusive)
import { chromium } from 'playwright';import http from 'http';import fs from 'fs';import path from 'path';
const [,,outdir,A,B,OW='1080',OSS='']=process.argv;const OH=Math.round(+OW*16/9);const QS=`?w=${OW}&h=${OH}`+(OSS?`&ss=${OSS}`:'');fs.mkdirSync(outdir,{recursive:true});const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'web');
const MIME={'.js':'text/javascript','.html':'text/html','.ttf':'font/ttf','.png':'image/png'};
const srv=http.createServer((q,s)=>{const p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(p)){s.writeHead(404);return s.end();}s.writeHead(200,{'Content-Type':MIME[path.extname(p)]||'text/html'});fs.createReadStream(p).pipe(s);}).listen(0);
await new Promise(r=>srv.on('listening',r));
const b=await chromium.launch({args:['--disable-gpu','--js-flags=--max-old-space-size=4096']});const pg=await b.newPage({viewport:{width:+OW,height:OH}});
pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.goto(`http://localhost:${srv.address().port}/index.html${QS}`);await pg.waitForFunction(()=>window.ready||window.err,null,{timeout:120000});
const err=await pg.evaluate(()=>window.err);if(err){console.log('ERR',err);process.exit(1);}
const t0=Date.now();let n=0;
for(let f=+A;f<=+B;f++){const fn=path.join(outdir,`f${String(f).padStart(5,'0')}.jpg`);if(fs.existsSync(fn))continue;
 const d=await pg.evaluate((f)=>{window.renderAt(f);return document.getElementById('c').toDataURL('image/jpeg',0.97);},f);
 fs.writeFileSync(fn,Buffer.from(d.split(',')[1],'base64'));n++;}
console.log(`done ${n} frames ${((Date.now()-t0)/Math.max(1,n)/1000).toFixed(3)} s/frame`);await b.close();srv.close();
