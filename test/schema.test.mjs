import test from 'node:test';import assert from 'node:assert/strict';import {validateForests,canStay} from '../src/schema.mjs';
const row={forestId:'test',name:'fixture',latitude:37,longitude:127,source:'fixture'};
test('reject empty and duplicate',()=>{assert.throws(()=>validateForests([]));assert.throws(()=>validateForests([row,row]));assert.equal(validateForests([row]).length,1);});
test('same room required',()=>{assert.equal(canStay([{roomId:'a',stayDate:'2026-12-25',status:'AVAILABLE'},{roomId:'b',stayDate:'2026-12-26',status:'AVAILABLE'}],'a',['2026-12-25','2026-12-26']),false);});
