// Browser smoke test uses synthetic records + inline synthetic SVG only.
// Never load Review-fast.html, source paths or field candidate images.
const {chromium}=require('playwright');
const fs=require('node:fs'), assert=require('node:assert/strict');
const image='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20" fill="teal"/></svg>');
const fake=Array.from({length:688},(_,i)=>({id:'demo'+i,group_id:'g'+Math.floor(i/2),license:'mock',source:'mock',classes:'',reason:'',decision:'',reviewer:'',path:image}));
const doc=fs.readFileSync('review-fast.template','utf8').replace('DATA_HERE',JSON.stringify(fake))
 .replace('REFERENCES_HERE',JSON.stringify({demo2:[['ref',image]],demo5:[['ref2',image]]}))
 .replace('WARNINGS_HERE','{"demo2":2}');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext(),page=await context.newPage();
  await context.route('**/*',r=>r.fulfill({contentType:'text/html',body:doc}));
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));
  await page.goto('https://review.invalid');
  page.setDefaultTimeout(4000);
  async function at(n){await page.waitForFunction(n=>document.querySelector('#num').value===String(n),n);await page.waitForFunction(()=>document.querySelector('#photo').complete&&document.querySelector('#photo').naturalWidth>0);await page.evaluate(()=>document.querySelector('#photo').decode())}
  async function press(key){await page.keyboard.press(key)}
  async function download(key){const wait=page.waitForEvent('download');await press(key);return fs.readFileSync(await (await wait).path(),'utf8')}
  async function decisions(){return JSON.parse(await download('b'))}
  await at(1);
  const old={decision:'drop',classes:'',reason:'Trùng',reviewer:'old'};
  await page.evaluate(a=>localStorage.setItem('ww688-v3-demo0',JSON.stringify(a)),old);
  await press('Enter');assert.equal(await page.locator('#bar').getAttribute('value'),'0');
  await page.fill('#who','new');await press('Enter');await at(1);
  await press('1');await press('3');
  await press('Enter');await at(2);
  await press('q');await at(3);
  assert.deepEqual((await decisions()).map(d=>[d.id,d.decision,d.classes]),[['demo0','keep','plastic|metal'],['demo1','drop','']]);
  await press('z');await at(2);assert.equal((await decisions()).length,1);
  await press('e');await at(3);assert.equal((await decisions())[1].reason,'Trùng');
  await press('g');await at(4);await press('c');await at(6);
  await press('n');await at(6);await page.fill('#num','3');await press('Enter');await at(3);
  assert.equal(await page.locator('#ref img').count(),1);
  const backup=[{id:'demo0',...old},{id:'demo2',...old},{id:'demo3',decision:'keep',classes:'paper',reason:'yes',reviewer:'old'}];
  await page.setInputFiles('#loadfile',{name:'backup.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(backup))});
  await page.waitForFunction(()=>document.querySelector('#bar').value===4);
  await page.reload();await at(5);
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('ww688-v3-demo0')).reviewer),'old');
  const restored=await decisions();
  assert.deepEqual(restored.map(d=>[d.id,d.decision,d.reviewer]),[['demo0','keep','new'],['demo1','drop','new'],['demo2','drop','old'],['demo3','keep','old']]);
  const csv=await download('x');
  assert(csv.replace(/^\ufeff/,'').startsWith('"id","group_id","license","source","decision","reason","classes","reviewer"'));
  assert.equal(csv.split('\r\n').length,689);
  assert(!csv.includes('data:image'));
  assert.deepEqual(errors,[]);
  console.log('PASS: synthetic keyboard keep/drop, undo, navigation, group/compare, import preserving existing decisions, legacy storage isolated, reload, original CSV schema');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
