import {readFile} from 'node:fs/promises';
import {parseCsv} from '../collectors/standard-csv.mjs';
import {validateForests} from '../src/schema.mjs';

const prefixes = {
  '경기':'경기도','강원':'강원특별자치도','강원도':'강원특별자치도',
  '충북':'충청북도','충남':'충청남도','전북':'전북특별자치도','전라북도':'전북특별자치도',
  '전남':'전남광주통합특별시','전라남도':'전남광주통합특별시',
  '경북':'경상북도','경남':'경상남도','제주':'제주특별자치도','제주도':'제주특별자치도',
  '서울':'서울특별시','인천':'인천광역시','부산':'부산광역시','울산':'울산광역시',
  '대구':'대구광역시','대전':'대전광역시','광주':'광주광역시','세종':'세종특별자치시'
};
const clean = v => String(v ?? '').normalize('NFKC').trim();
export function address(v) {
  const s=clean(v).replace(/^\(\s*\d{5}\s*\)\s*/, '');
  const [region,...rest]=s.split(/\s+/);
  return [(prefixes[region]||region),...rest].join(' ');
}
const compact = v => v.replace(/\s+/g,'');
export const addressKey = v => compact(address(v));
export const phoneKey = v => clean(v).replace(/[^0-9]/g,'');
export const nameKey = v => compact(clean(v)).replace(/^산림청/,'').replace(/^국립/,'').replace(/\([^)]*\)$/,'').replace(/(?:자연휴양림|휴양림)$/,'');
export const codeKey = v => /^\d{1,4}$/.test(clean(v)) ? String(Number(v)) : '';
function pageCode(f) {
  if(f.nationalCode) return codeKey(f.nationalCode);
  const u=clean(f.officialUrl).match(/^(?:https?:\/\/)?(?:www\.)?foresttrip\.go\.kr\/[^#]*[?&]hmpgId=(\d{1,4})(?:[&#]|$)/i);
  return u ? codeKey(u[1]) : '';
}
export async function readRoster(path) {
  const b=await readFile(path);let t;
  try{t=new TextDecoder('utf-8',{fatal:true}).decode(b)}catch{t=new TextDecoder('euc-kr',{fatal:true}).decode(b)}
  const [header,...raw]=parseCsv(t.replace(/^\uFEFF/,''));
  for(const k of ['기관명','기관코드','기관주소','기관전화번호'])if(!header.includes(k))throw Error('Missing '+k);
  const roster=raw.filter(r=>r.some(Boolean)).map(r=>{
    if(r.length!==header.length)throw Error('Invalid national CSV row');
    const n=Object.fromEntries(header.map((k,i)=>[k,clean(r[i])]));
    if(!codeKey(n['기관코드'])||!n['기관명']||!n['기관주소']||!phoneKey(n['기관전화번호']))throw Error('Incomplete national row');
    return n;
  });
  if(roster.length!==48||new Set(roster.map(n=>codeKey(n['기관코드']))).size!==48)throw Error('Unexpected national roster');
  return roster;
}
function evidence(n,f) {
  const sameName=nameKey(n['기관명'])===nameKey(f.name);
  const sameAddress=addressKey(n['기관주소'])===addressKey(f.address);
  const samePhone=!!phoneKey(f.phone)&&phoneKey(n['기관전화번호'])===phoneKey(f.phone);
  const code=pageCode(f), sameCode=!!code&&code===codeKey(n['기관코드']);
  const wrongCode=!!code&&!sameCode;
  return {sameName,sameAddress,samePhone,sameCode,wrongCode};
}
export function compare(roster,forests) {
  const report={matched:[],missing:[],ambiguous:[]};
  const taken=new Set();
  for(const n of roster){
    const potential=forests.map(f=>({forest:f,...evidence(n,f)})).filter(e=>e.sameName||e.sameAddress||e.samePhone||e.sameCode);
    const strong=potential.filter(e=>!e.wrongCode && ((e.sameAddress&&e.samePhone)||(e.sameName&&(e.samePhone||e.sameAddress||e.sameCode))||(e.sameCode&&(e.sameAddress||e.samePhone))));
    if(strong.length===1&&!taken.has(strong[0].forest.forestId)){
      taken.add(strong[0].forest.forestId);
      report.matched.push({national:n,forestId:strong[0].forest.forestId,evidence:strong[0]});
    }else if(strong.length||potential.some(e=>e.samePhone||e.sameAddress||e.sameCode||e.sameName&&e.forest.managementType==='국유림')){
      const sameInstitutionDuplicates=strong.length>1&&strong.every(e=>e.sameCode&&e.sameAddress&&e.samePhone&&Math.abs(e.forest.latitude-strong[0].forest.latitude)<0.00001&&Math.abs(e.forest.longitude-strong[0].forest.longitude)<0.00001);
      report.ambiguous.push({national:n,candidates:potential,reason:sameInstitutionDuplicates?'existing-same-institution-duplicates':'identity-ambiguous'});
    }else{
      // A same-name civil forest in a different location is not the national facility.
      report.missing.push(n);
    }
  }
  return report;
}
export function verifiedSupplement(n,c) {
  const code=codeKey(n['기관코드']);
  if(!c||codeKey(c.code)!==code||addressKey(c.address)!==addressKey(n['기관주소'])||
     phoneKey(c.phone)!==phoneKey(n['기관전화번호'])||
     !(nameKey(c.name)===nameKey(n['기관명']) ||
       (code==='187'&&nameKey(c.name)==='희리산해송'&&nameKey(n['기관명'])==='희리산') ||
       (code==='105'&&nameKey(c.name)==='신불산폭포'&&nameKey(n['기관명'])==='신불산'))) return null;
  const officialUrl='https://www.foresttrip.go.kr/pot/fi/dr/selectDrctnsDtlView.do?hmpgId='+code.padStart(4,'0')+'&menuId=002007';
  if(c.source!==officialUrl && c.source!=='data.go.kr/15041973') return null;
  if(c.crs!=='EPSG:4326' || !Number.isFinite(c.latitude)||!Number.isFinite(c.longitude)) return null;
  const normalizedAddress=address(n['기관주소']);
  const item={forestId:'national:'+code,name:n['기관명'],region:normalizedAddress.split(' ')[0],
    sourceRegion:clean(n['기관주소']).replace(/^\(\s*\d{5}\s*\)\s*/,'').split(/\s+/)[0],
    address:normalizedAddress,latitude:c.latitude,longitude:c.longitude,phone:n['기관전화번호'],
    managementType:'국유림',officialUrl,facilities:null,admissionFee:null,stayAvailable:null,
    capacity:n['최대수용인원']||null,operator:'산림청 국립자연휴양림관리소',area:null,referenceDate:null,
    source:'data.go.kr/15064415',nationalCode:code,coordinateSource:c.source,coordinateCrs:c.crs};
  try {return validateForests([item])[0]}catch{return null}
}
export function mergeSupplements(base,supplements) {
  validateForests(base); if(!Array.isArray(supplements))throw Error('Invalid supplements');
  const out=[...base]; const ids=new Set(base.map(r=>r.forestId));
  for(const s of supplements){
    validateForests([s]);
    if(!/^national:\d+$/.test(s.forestId)||s.forestId!=='national:'+codeKey(s.nationalCode)||!s.coordinateSource)throw Error('Invalid supplement provenance');
    if(ids.has(s.forestId))continue;
    const n={'기관명':s.name,'기관주소':s.address,'기관전화번호':s.phone,'기관코드':s.nationalCode};
    const r=compare([n],out);
    if(r.matched.length)continue;
    if(r.ambiguous.length)throw Error('Supplement collision '+s.forestId);
    if(out.some(f=>Math.abs(f.latitude-s.latitude)<1e-6&&Math.abs(f.longitude-s.longitude)<1e-6))throw Error('Duplicate coordinates '+s.forestId);
    ids.add(s.forestId);out.push(s);
  }
  return validateForests(out);
}
