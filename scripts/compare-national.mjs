import {readFile,writeFile} from 'node:fs/promises';
import {readRoster,compare} from './national-reconcile.mjs';
const roster=await readRoster(process.argv[2]);
const forests=JSON.parse(await readFile('input/forests.json'));
const report=compare(roster,forests);
await writeFile('input/national-comparison.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({matched:report.matched.length,missing:report.missing.length,ambiguous:report.ambiguous.length,coveredExistingDuplicates:report.ambiguous.filter(r=>r.reason==="existing-same-institution-duplicates").length,missingNames:report.missing.map(n=>n['기관명']),ambiguousNames:report.ambiguous.map(n=>n.national['기관명'])}));
