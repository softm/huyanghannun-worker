import test from 'node:test';
import assert from 'node:assert/strict';
import {compare,verifiedSupplement,mergeSupplements,addressKey} from '../scripts/national-reconcile.mjs';
const roster={기관명:'유명산 자연휴양림',기관코드:'101',기관주소:'(12473 )경기 가평군 설악면 유명산길 79-53',기관전화번호:'031-589-5487'};
const coord={code:'0101',name:'산림청 국립유명산자연휴양림',address:'경기도 가평군 설악면 유명산길 79-53',phone:'031-589-5487',latitude:37.593195,longitude:127.49145051,crs:'EPSG:4326',source:'https://www.foresttrip.go.kr/pot/fi/dr/selectDrctnsDtlView.do?hmpgId=0101&menuId=002007'};
const base={forestId:'standard:original',name:'다른숲',region:'경기도',address:'경기 가평군 다른길 1',phone:'031-555-7777',latitude:37.6,longitude:127.5,source:'data.go.kr/15013111',facilities:'숲속의집',admissionFee:'1000',stayAvailable:'Y',capacity:'200',operator:'관리기관'};
test('normalize postal code and province abbreviation',()=>assert.equal(addressKey(roster.기관주소),addressKey(coord.address)));
test('official marker requires code, name, full address, phone and WGS84',()=>{
 const result=verifiedSupplement(roster,coord);assert.equal(result.forestId,'national:101');assert.equal(result.latitude,37.593195);
 for(const bad of [{code:'102'},{phone:'031-555-7777'},{address:'경기 가평군 다른길 1'},{name:'다른숲'},{crs:'EPSG:5179'},{latitude:127}])assert.equal(verifiedSupplement(roster,{...coord,...bad}),null);
});
test('preserves every original field and blocks duplicate supplement IDs',()=>{
 const n=verifiedSupplement(roster,coord);const out=mergeSupplements([base],[n,n]);assert.deepEqual(out,[base,n]);
});
test('same phone and address confirm alias, duplicate candidates remain ambiguous',()=>{
 const f={...base,name:'유명산 별칭',address:coord.address,phone:coord.phone};assert.equal(compare([roster],[f]).matched.length,1);
 assert.equal(compare([roster],[f,{...f,forestId:'other'}]).ambiguous.length,1);
});
test('same name but remote public forest is not national duplicate',()=>{
 const f={...base,name:'유명산자연휴양림',managementType:'공유림'};assert.equal(compare([roster],[f]).missing.length,1);
});
test('different official institution code blocks merge',()=>{
 const f={...base,name:'유명산자연휴양림',address:coord.address,phone:coord.phone,officialUrl:'https://www.foresttrip.go.kr/indvz/main.do?hmpgId=0102'};
 assert.equal(compare([roster],[f]).ambiguous.length,1);assert.throws(()=>mergeSupplements([f],[verifiedSupplement(roster,coord)]),/collision/);
});
