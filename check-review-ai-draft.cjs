// Synthetic records and an inline synthetic SVG only. Do not open field images.
const {chromium}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
const image='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><rect width="20" height="20" fill="teal"/></svg>');
const fake=Array.from({length:688},(_,i)=>({id:'demo'+i,group_id:'g'+Math.floor(i/2),license:'mock',source:'mock',classes:'',reason:'',decision:'',reviewer:'',path:image}));
const doc=fs.readFileSync('review-ai-draft.template','utf8').replace('DATA_HERE',JSON.stringify(fake)).replace('REFERENCES_HERE','{}').replace('WARNINGS_HERE','{}');
function table(records){const cols=Object.keys(records[0]);return [cols,...records.map(r=>cols.map(c=>r[c]))].map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')}
const hints=[{candidate_id:'demo0',suggestions_0_25:'plastic|glass',scores_0_25:'{"plastic":0.51,"glass":0.3}',suggestions_0_35:'plastic',scores_0_35:'{"plastic":0.51}',unresolved_0_25:'1',unresolved_0_35:'0',needs_human_review:'true',uncertainty:'uncalibrated',ai_source:'fixture@rev',status:'ok',error:'',inference_seconds:'1'},
{candidate_id:'demo1',suggestions_0_25:'metal',scores_0_25:'{"metal":0.38}',suggestions_0_35:'metal',scores_0_35:'{"metal":0.38}',unresolved_0_25:'0',unresolved_0_35:'0',needs_human_review:'true',uncertainty:'uncalibrated',ai_source:'fixture@rev',status:'ok',error:'',inference_seconds:'1'}];
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext(),page=await context.newPage();
  await context.route('**/*',r=>r.fulfill({contentType:'text/html',body:doc}));
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));
  await page.goto('https://review.invalid');page.setDefaultTimeout(4000);
  async function at(n){await page.waitForFunction(n=>document.querySelector('#num').value===String(n),n);await page.waitForFunction(()=>document.querySelector('#photo').complete&&document.querySelector('#photo').naturalWidth>0);await page.evaluate(()=>document.querySelector('#photo').decode())}
  async function download(key){const w=page.waitForEvent('download');await page.keyboard.press(key);return fs.readFileSync(await (await w).path(),'utf8')}
  async function inputHints(records){await page.setInputFiles('#hintfile',{name:'field-ai-draft.csv',mimeType:'text/csv',buffer:Buffer.from(table(records))})}
  await at(1);await page.evaluate(()=>{localStorage.setItem('ww688-v3-demo0','original');localStorage.setItem('ww688-fast-v1-demo0','fast')});
  await page.fill('#who','reviewer');await page.keyboard.press('Enter');await at(1);
  await inputHints(hints);await page.waitForFunction(()=>document.querySelector('#hintInfo').textContent.includes('fixture@rev'));
  assert.equal(await page.locator('#checks input:checked').count(),0);
  assert.equal(await page.locator('#bar').getAttribute('value'),'0');
  assert.equal(await page.locator('#hintScores .chip').count(),2);
  await page.click('#applyStrict');assert.equal(await page.locator('#checks input:checked').count(),1);
  assert.equal(await page.locator('#bar').getAttribute('value'),'0');
  await page.keyboard.press('Enter');await at(2);
  await page.click('#hideHints');assert.equal(await page.locator('#hintScores .chip').count(),0);
  // Hide after viewing retains exposure, but the human must select a class.
  assert.equal(await page.locator('#checks input:checked').count(),0);
  await page.keyboard.press('3');
  await page.keyboard.press('Enter');await at(3);
  const backup=JSON.parse(await download('b'));
  assert.equal(backup.workflow,'ai_assisted_draft_not_official');
  assert.deepEqual(backup.decisions.map(r=>r.classes),['plastic','metal']);
  const histories=backup.decisions.map(r=>JSON.parse(r.ai_history));
  assert.deepEqual(histories[0][0].applied,['0.35']);
  assert.deepEqual(histories[1][0].applied,[]);
  assert.equal(histories[0][0].model,'fixture@rev');
  const csv=await download('x');
  assert(csv.includes('"review_workflow","ai_assisted","ai_hint_viewed","ai_hint_applied","ai_model","ai_hint_source","ai_hint_history"'));
  assert(csv.includes('ai_assisted_draft_not_official'));
  assert(csv.includes('fixture@rev'));assert(!csv.includes('data:image'));
  assert.equal(csv.split('\r\n').length,689);
  assert.deepEqual(await page.evaluate(()=>[localStorage.getItem('ww688-v3-demo0'),localStorage.getItem('ww688-fast-v1-demo0')]),['original','fast']);
  await page.reload();await at(3);
  assert.equal((JSON.parse(await download('b'))).decisions.length,2);
  await page.evaluate(()=>{for(const k of Object.keys(localStorage))if(k.startsWith('ww688-ai-draft-v1-'))localStorage.removeItem(k)});
  await page.reload();await at(1);
  await page.setInputFiles('#loadfile',{name:'draft.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(backup))});
  await page.waitForFunction(()=>document.querySelector('#bar').value===2);
  assert.equal(JSON.parse(await download('b')).decisions[0].ai_history,backup.decisions[0].ai_history);
  await inputHints([Object.assign({},hints[0],{candidate_id:'unknown'})]);
  await page.waitForFunction(()=>document.querySelector('#message').textContent.includes('Không nạp'));
  assert.deepEqual(errors,[]);
  console.log('PASS: AI CSV import, explicit apply without keep, manual decision, hide preserves exposure, provenance CSV/backup/reload/restore, invalid ID rejected, original and fast namespaces untouched');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
