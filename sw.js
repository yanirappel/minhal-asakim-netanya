// Offline support.
// Pages: network first (with a short timeout), cached copy when offline or slow.
// Images, icons and fonts: served from cache at once and refreshed in the background.
const CACHE='nac-v52';
// Art is kept between site versions and never fetched twice. Raise the number only when a picture changes.
const ARTC='nac-art-1';
const ART=['hero','fin','hr','ops','dec','wri','av_idle'].map(k=>'./art/'+k+'.webp');
const WRI=['cap','crown','glasses','headphones','scarf'].map(k=>'./art/wr/'+k+'.webp').concat([0,1,2,3,4,5,6].map(k=>'./art/plant/p'+k+'.webp'),['./art/hero_t.webp']);
const CORE=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(Promise.all([caches.open(CACHE).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:'no-cache'})))),caches.open(ARTC).then(c=>Promise.all(ART.concat(WRI).map(u=>c.match(u).then(m=>m||c.add(u)))))]).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE&&k!==ARTC).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const okToCache=(r,res)=>res&&res.ok&&(new URL(r.url).origin===location.origin||/fonts\.(googleapis|gstatic)\.com/.test(r.url));
const put=(r,res)=>{if(okToCache(r,res)){const cp=res.clone();caches.open(CACHE).then(c=>c.put(r,cp))}return res};
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||r.headers.has('range')||r.destination==='video')return;
 if(r.mode==='navigate'){
  e.respondWith(new Promise(resolve=>{let done=false;
   const fallback=()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('./index.html'));
   const t=setTimeout(()=>fallback().then(m=>{if(m&&!done){done=true;resolve(m)}}),1500);
   fetch(r.url.split('#')[0],{cache:'no-cache',credentials:'same-origin'}).then(res=>{clearTimeout(t);put(r,res);if(!done){done=true;resolve(res)}})
    .catch(()=>{clearTimeout(t);fallback().then(m=>{if(!done){done=true;resolve(m||Response.error())}})});
  }));return}
 const sameOrFont=new URL(r.url).origin===location.origin||/fonts\.(googleapis|gstatic)\.com/.test(r.url);
 if(!sameOrFont)return;
 if(new URL(r.url).pathname.includes('/art/')){e.respondWith(caches.open(ARTC).then(c=>c.match(r,{ignoreVary:true}).then(m=>m||fetch(r).then(res=>{if(res.status===200)c.put(r,res.clone());return res}))));return}
 e.respondWith(caches.match(r).then(m=>{const net=fetch(r).then(res=>put(r,res)).catch(()=>m);return m||net}));
});
