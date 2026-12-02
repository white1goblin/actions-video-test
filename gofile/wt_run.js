global.window=global; global.self=global;
Object.defineProperty(globalThis,"navigator",{value:{userAgent:"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36",language:"en-US",languages:["en-US"]},configurable:true});
global.document={cookie:''};
eval(require('fs').readFileSync('wt.js','utf8')+'\n;(async()=>{try{const r=await generateWT(process.argv[2]);console.log(r)}catch(e){console.log("ERR",e.message)}})()');
