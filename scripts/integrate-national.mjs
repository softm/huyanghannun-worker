import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {readRoster,compare,verifiedSupplement,mergeSupplements} from './national-reconcile.mjs';
const manifest=JSON.parse(await readFile('data/manifest.json'));
const bytes=await readFile('data/'+manifest.files.forests.path);
if(createHash('sha256').update(bytes).digest('hex')!==manifest.dataVersion)throw Error('Baseline digest mismatch');
const previous=JSON.parse(gunzipSync(bytes));
if(previous.length!==manifest.forestCount||previous.filter(r=>r.forestId.startsWith('standard:')).length<182)throw Error('Baseline incomplete');
const base=previous.filter(r=>!r.forestId.startsWith('national:'));
const roster=await readRoster('input/national.csv');
const existing=await readFile('data/national-supplements.json','utf8').then(JSON.parse).catch(e=>{if(e.code==='ENOENT')return [];throw e});
const prior=mergeSupplements(base,existing);
if(previous.some(r=>!prior.some(p=>p.forestId===r.forestId&&JSON.stringify(p)===JSON.stringify(r))))throw Error('Previously published record missing');
const report=compare(roster,prior);
const fetched=JSON.parse(await readFile('input/national-coordinates.json'));
const seed=await readFile('data/national-coordinate-evidence.json','utf8').then(JSON.parse).catch(e=>{if(e.code==='ENOENT')return [];throw e});
const reference=await readFile('data/national-directions-reference.json','utf8').then(JSON.parse).catch(e=>{if(e.code==='ENOENT')return [];throw e});
const candidates=[...fetched.filter(r=>r.status==='ok').map(r=>r.record),...reference,...seed];
const next=[...existing];const accepted=[],unresolved=[];
for(const n of report.missing){
  const code=String(Number(n['기관코드']));
  const matches=candidates.filter(c=>String(Number(c.code))===code).map(c=>verifiedSupplement(n,c)).filter(Boolean);
  const unique=new Map(matches.map(r=>[r.latitude+','+r.longitude,r]));
  if(unique.size!==1){unresolved.push({code,name:n['기관명'],reason:unique.size?'conflicting coordinates':'no verified coordinates'});continue;}
  const item=[...unique.values()][0];
  try {
    const merged=mergeSupplements(base,[...next,item]);
    if(!merged.some(r=>r.forestId===item.forestId))throw Error('Already represented');
    next.push(item);accepted.push(item);
  } catch(e) {unresolved.push({code,name:n['기관명'],reason:e.message});}
}
const merged=mergeSupplements(base,next);
if(previous.some(r=>!merged.some(p=>p.forestId===r.forestId&&JSON.stringify(p)===JSON.stringify(r))))throw Error('Previously published record changed');
await mkdir('input',{recursive:true});
await writeFile('input/forests.json',JSON.stringify(base));
await writeFile('input/national-integration.json',JSON.stringify({baseline:previous.length,base:base.length,accepted,unresolved,ambiguous:report.ambiguous,final:merged.length},null,2));
if(accepted.length)await writeFile('data/national-supplements.json',JSON.stringify(next.sort((a,b)=>a.forestId.localeCompare(b.forestId)),null,2)+'\n');
console.log(JSON.stringify({baseline:previous.length,base:base.length,accepted:accepted.map(r=>({id:r.forestId,name:r.name,latitude:r.latitude,longitude:r.longitude})),unresolved,ambiguous:report.ambiguous.length,final:merged.length}));
