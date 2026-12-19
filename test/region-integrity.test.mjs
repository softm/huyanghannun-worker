import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import {normalizeRegion} from '../src/region.mjs';
import {normalize} from '../collectors/standard-csv.mjs';
import {searchCatalog} from '../src/catalog.mjs';
import {addressKey} from '../scripts/national-reconcile.mjs';
import {validateForests} from '../src/schema.mjs';

test('legacy and current province names normalize consistently, preserving source fields',()=>{
 const canonical='전남광주통합특별시';
 for(const r of ['전남','전라남도','광주','광주광역시','광주특별시',canonical]) assert.equal(normalizeRegion(r),canonical);
 const [row]=normalize('휴양림명,시도명,위도,경도,소재지도로명주소,휴양림구분\n숲,전라남도,35,127,전라남도 영암군,공유림');
 assert.equal(row.region,canonical);
 assert.equal(row.sourceRegion,'전라남도');
 assert.equal(row.address,'전라남도 영암군');
 assert.equal(row.managementType,'공유림');
 assert.equal(addressKey('전남 영암군'),addressKey(canonical+' 영암군'));
 const rows=[row,{...row,region:'전라남도'}];
 assert.equal(searchCatalog(rows,new URLSearchParams({region:'전라남도'})).length,2);
 assert.equal(searchCatalog(rows,new URLSearchParams({region:canonical})).length,2);
});

test('committed manifest validates gzip hash, lengths, count and normalized regions',()=>{
 const m=JSON.parse(readFileSync(new URL('../data/manifest.json',import.meta.url)));
 const f=m.files.forests;
 assert.equal(f.path,'versions/'+m.dataVersion+'/forests.json.gz');
 const bytes=readFileSync(new URL('../data/'+f.path,import.meta.url));
 assert.equal(createHash('sha256').update(bytes).digest('hex'),m.dataVersion);
 assert.equal(f.sha256,m.dataVersion);
 assert.equal(bytes.length,f.compressedBytes);
 const raw=gunzipSync(bytes);
 assert.equal(raw.length,f.uncompressedBytes);
 const rows=validateForests(JSON.parse(raw));
 assert.equal(rows.length,m.forestCount);
 for(const r of rows) assert.equal(r.region,normalizeRegion(r.region),r.forestId);
});
