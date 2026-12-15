// Offline check of the "Filter stat list by item category" rule.
// Usage: node tools/test-mod-filter.js   (run from the repo root)
const fs=require('fs'),vm=require('vm');
const ui=fs.readFileSync('content-scripts/trade-ui.js','utf8');
const code=ui.slice(ui.indexOf(';(()=>{/* Hides mods in the Add Stat Filter list'));
const ds=JSON.parse(fs.readFileSync('data/tier-datasets/poe2.json','utf8'));
const pool=JSON.parse(fs.readFileSync('data/mod-pools/poe2.json','utf8'));
const mk=ui.indexOf('Uh={poe1:{'),poe2=ui.indexOf('poe2:{weapon:',mk);
const keys=[...ui.slice(poe2+5,ui.indexOf('}}',poe2)).matchAll(/"?([\w.]+)"?:`(\w[\w.]*)`/g)].map(m=>[m[1],m[2]]);
const templates=Object.keys(pool.mods);
const entries=templates.map((t,i)=>({id:'explicit.stat_'+i,text:t,type:'explicit'}));
const opts=templates.map(t=>{const o={closestBox:{style:{}}};o.textContent='explicit '+t;o.querySelector=q=>q==='.mutate-type'?{textContent:'explicit'}:null;o.closest=()=>o.closestBox;return o});
let cat=null,obs=[];
const ctx={document:{documentElement:{getAttribute:k=>k==='data-ptp-tier-category'?cat:null},querySelectorAll:q=>q.includes('multiselect__option')?opts:[]},location:{pathname:'/trade2/x',origin:'https://x'},localStorage:{getItem:()=>null},chrome:{runtime:{getURL:p=>p}},fetch:async u=>({json:async()=>u.includes('mod-pools')?pool:u.includes('tier-datasets')?ds:{result:[{id:'x',entries}]}}),requestAnimationFrame:f=>setTimeout(f,0),MutationObserver:class{constructor(f){obs.push(f)}observe(){}},window:{addEventListener(){}},Promise,Set,Map,Object,Array,String,console};
vm.runInNewContext(code,ctx);
const w=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{await w(200);let bad=0,skipped=[];
 for(const [key,val] of keys){
  cat=key;obs.forEach(f=>f());await w(20);
  const classes=ds.categoryGroups[val]||[val];
  if(!classes.every(c=>Object.values(pool.mods).some(v=>v.split(' ').includes(c)))){skipped.push(key+' (no pool data, left unfiltered)');
    const hid=opts.filter(o=>o.closestBox.style.display==='none').length;
    if(hid&&!/^armour$|^weapon/.test(key)){console.log('UNEXPECTED hiding for',key,hid);bad++}continue}
  let wrong=0;
  templates.forEach((t,i)=>{const should=pool.mods[t].split(' ').some(c=>classes.includes(c));const shown=opts[i].closestBox.style.display!=='none';if(should!==shown){wrong++;if(wrong<4)console.log('  MISMATCH',key,shown?'shown':'hidden','but should be',should?'shown':'hidden',':',t)}});
  console.log((wrong?'FAIL ':'ok   ')+key.padEnd(20)+' shown '+opts.filter(o=>o.closestBox.style.display!=='none').length+'/'+templates.length);bad+=wrong}
 console.log('\nunfiltered (no data):',skipped.join(', '));console.log(bad?'FAILED':'ALL PASSED');process.exit(bad?1:0)})();
