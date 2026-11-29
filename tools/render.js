// usage: node render.js FROM TO   (frame indices, 24 fps), writes frames/f%05d.jpg, skips existing
const { chromium } = require('playwright'); const fs=require('fs');
const FROM=+process.argv[2], TO=+process.argv[3], W=1152, SPP=2;
(async()=>{ fs.mkdirSync('frames',{recursive:true});
 const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const pg=await b.newPage({viewport:{width:1280,height:536}});
 pg.on('pageerror',e=>console.log('ERR',e.message));
 await pg.goto('file://'+process.cwd()+'/../duello.html'); await pg.waitForTimeout(3000);
 await pg.evaluate(()=>{document.getElementById('intro').hidden=true;});
 const t0=Date.now(); let n=0;
 for(let f=FROM;f<=TO;f++){ const fn=`frames/f${String(f).padStart(5,'0')}.jpg`; if(fs.existsSync(fn)) continue;
   const url=await pg.evaluate(([t,s,w])=>__renderOffline(t,s,w),[f/24,SPP,W]);
   fs.writeFileSync(fn,Buffer.from(url.split(',')[1],'base64')); n++;
   if(n%50===0) console.log(`frame ${f} | ${((Date.now()-t0)/n/1000).toFixed(2)} s/frame`); }
 console.log('DONE',FROM,TO,n,'frames',((Date.now()-t0)/1000/60).toFixed(1),'min'); await b.close(); })();
