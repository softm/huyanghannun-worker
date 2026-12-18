import test from 'node:test';import assert from 'node:assert/strict';import {normalize} from '../collectors/standard-csv.mjs';
const h='휴양림명,시도명,위도,경도,소재지도로명주소,휴양림전화번호,데이터기준일자\n';
test('newer record wins independent of order',()=>{const a='숲,경기,37,127,주소,111,2025-01-01',b='숲,경기,37,127,주소,222,2026-01-01';for(const pair of [[a,b],[b,a]]){const rows=normalize(h+pair.join('\n'));assert.equal(rows.length,1);assert.equal(rows[0].phone,'222');}});
test('same-date conflicting record fails',()=>assert.throws(()=>normalize(h+'숲,경기,37,127,주소,111,2026-01-01\n숲,경기,37,127,주소,222,2026-01-01'),/Unresolved duplicate/));
test('coordinate conflict fails',()=>assert.throws(()=>normalize(h+'숲,경기,37,127,주소,111,2025-01-01\n숲,경기,38,127,주소,222,2026-01-01'),/Location or classification conflict/));
