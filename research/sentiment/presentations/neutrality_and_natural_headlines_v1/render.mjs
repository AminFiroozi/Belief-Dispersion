import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath, pathToFileURL} from 'node:url';

const HERE=path.dirname(fileURLToPath(import.meta.url));
const OUT=path.join(HERE,'output');
const QA=path.join(HERE,'.build');
await fs.mkdir(QA,{recursive:true});
const chrome=spawn('/usr/bin/google-chrome',[
  '--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage',
  '--disable-background-networking','--no-first-run','--no-default-browser-check',
  '--remote-debugging-address=127.0.0.1','--remote-debugging-port=0',
  `--user-data-dir=${path.join(QA,'chrome-profile')}`,'about:blank',
],{stdio:['ignore','ignore','pipe']});
let stderr=''; chrome.stderr.on('data',d=>{stderr+=d.toString()});
let socket;
try{
  let endpoint;
  for(let i=0;i<200;i++){
    endpoint=stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/)?.[1];
    if(endpoint)break;
    if(chrome.exitCode!==null)throw new Error('Chrome exited: '+stderr);
    await new Promise(r=>setTimeout(r,100));
  }
  if(!endpoint)throw new Error('Chrome did not expose a debugging endpoint: '+stderr);
  const parsed=new URL(endpoint);
  const targets=await (await fetch(`http://${parsed.host}/json/list`)).json();
  const target=targets.find(t=>t.type==='page');
  socket=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true})});
  let seq=0;const pending=new Map();
  socket.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const {resolve,reject,timer}=pending.get(m.id);pending.delete(m.id);clearTimeout(timer);m.error?reject(new Error(JSON.stringify(m.error))):resolve(m.result)}});
  function cdp(method,params={}){return new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(new Error('Timeout: '+method))},30000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}))})}
  async function evaluate(expression){const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
  await cdp('Page.enable');
  await cdp('Emulation.setDeviceMetricsOverride',{width:1464,height:898,deviceScaleFactor:1,mobile:false});
  await cdp('Page.navigate',{url:pathToFileURL(path.join(OUT,'presentation.html')).href});
  for(let i=0;i<200;i++){if(await evaluate('Boolean(window.deckReady)'))break;await new Promise(r=>setTimeout(r,50))}
  if(!await evaluate('Boolean(window.deckReady)'))throw new Error('Deck JavaScript did not initialize');
  await evaluate('document.fonts.ready.then(()=>true)');
  const n=await evaluate('window.deckData.length');
  const evidence=[];
  for(let i=0;i<n;i++){
    await evaluate(`show(${i})`);
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const layout=await evaluate(`(()=>{const s=document.querySelector('.slide.active');const c=s.querySelector('.content');const take=c.querySelector('.takeaway');const limit=take?take.getBoundingClientRect().top-10:c.getBoundingClientRect().bottom;const problems=[];for(const e of c.children){if(e===take)continue;const r=e.getBoundingClientRect();if(r.bottom>limit+1)problems.push({tag:e.tagName,bottom:r.bottom,limit,text:e.textContent.slice(0,90)})}const overflow=[...s.querySelectorAll('p,h1,h3,td,th,blockquote,.bar-label')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.textContent.slice(0,70));const b=document.querySelector('#stage').getBoundingClientRect();return{title:s.querySelector('h1').textContent,problems,horizontalOverflow:overflow,clip:{x:b.x,y:b.y,width:b.width,height:b.height,scale:1},images:[...s.querySelectorAll('img')].map(e=>({loaded:e.complete&&e.naturalWidth>0,width:e.naturalWidth}))}})()`);
    const shot=await cdp('Page.captureScreenshot',{format:'png',clip:layout.clip});
    await fs.writeFile(path.join(QA,`slide-${String(i+1).padStart(2,'0')}.png`),Buffer.from(shot.data,'base64'));
    evidence.push({slide:i+1,...layout});
  }
  await evaluate('show(0)');
  await evaluate("document.querySelector('#next').click()");
  const next=await evaluate("document.querySelector('#counter').textContent");
  await evaluate("document.querySelector('#note-button').click()");
  const notes=await evaluate("document.querySelector('#notes').open && document.querySelector('#notes-body').textContent.length>20");
  await evaluate("document.querySelector('#notes').close()");
  await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowRight',code:'ArrowRight'});
  await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'ArrowRight',code:'ArrowRight'});
  const keyboard=await evaluate("document.querySelector('#counter').textContent==='3 / 24'");
  await evaluate("show(21);document.querySelector('.slide.active .evidence').click()");
  const figureZoom=await evaluate("document.querySelector('#figure-dialog').open && document.querySelector('#figure-dialog img').naturalWidth>1400");
  await evaluate("document.querySelector('#figure-dialog').close();document.querySelector('#slide-jump').value='23';document.querySelector('#slide-jump').dispatchEvent(new Event('change'))");
  const jump=await evaluate("document.querySelector('#next').disabled && document.querySelector('#counter').textContent==='24 / 24'");
  await evaluate('show(1)');
  await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await evaluate('fit()');
  await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  const mobile=await evaluate("(()=>{const r=document.querySelector('#controls').getBoundingClientRect();const s=document.querySelector('#stage').getBoundingClientRect();return{controlsFit:r.left>=0&&r.right<=innerWidth+1,slideFits:s.left>=0&&s.right<=innerWidth+1,counter:document.querySelector('#counter').textContent}})()");
  const mobileShot=await cdp('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(QA,'mobile.png'),Buffer.from(mobileShot.data,'base64'));
  await cdp('Emulation.setDeviceMetricsOverride',{width:1464,height:898,deviceScaleFactor:1,mobile:false});
  await evaluate('fit();show(0)');
  const issues=evidence.filter(s=>s.problems.length||s.horizontalOverflow.length||s.images.some(i=>!i.loaded));
  await fs.writeFile(path.join(QA,'layout-review.json'),JSON.stringify({slides:n,issues,evidence,controls:{next,notes,keyboard,figureZoom,jump,mobile}},null,2));
  await evaluate("document.title='News sentiment beyond the mean';document.querySelectorAll('.slide').forEach(s=>s.removeAttribute('aria-hidden'))");
  const pdf=await cdp('Page.printToPDF',{printBackground:true,preferCSSPageSize:true,displayHeaderFooter:false,transferMode:'ReturnAsBase64'});
  await fs.writeFile(path.join(OUT,'presentation.pdf'),Buffer.from(pdf.data,'base64'));
  console.log(JSON.stringify({slides:n,issues:issues.map(i=>({slide:i.slide,problems:i.problems,overflow:i.horizontalOverflow})),controls:{next,notes,keyboard,figureZoom,jump,mobile},pdf:path.join(OUT,'presentation.pdf')},null,2));
}finally{
  await fs.writeFile(path.join(QA,'chrome-stderr.log'),stderr);
  if(socket)socket.close();
  if(chrome.exitCode===null)await new Promise(resolve=>{const timer=setTimeout(()=>{if(chrome.exitCode===null)chrome.kill('SIGKILL');resolve()},3000);chrome.once('exit',()=>{clearTimeout(timer);resolve()});chrome.kill('SIGTERM')});
}
