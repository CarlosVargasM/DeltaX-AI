import test from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';
import {ranking,catalog,series} from '../site-data.mjs';
const read=async p=>JSON.parse(await readFile(new URL('../'+p,import.meta.url),'utf8'));
test('ranking orders the published comparison by error',async()=>{const r=ranking((await read('validation/forecast_territories.json')).summary);assert.ok(r.length>1);for(let i=1;i<r.length;i++)assert.ok(r[i-1].mae<=r[i].mae)});
test('catalogue separates executed models from references',async()=>{const {entries}=await read('registry/models.json'),run=catalog(entries,'','run'),ref=catalog(entries,'','none');assert.equal(run.length+ref.length,entries.length);assert.ok(ref.every(e=>e.validation_status==='not_run'))});
test('forecast follows the history without inventing months',()=>{const s=series({history:[['2026-10',.5],['2026-11',.6]],forecast:{a:{'2026-12':.7,'2027-01':.8},b:{'2026-12':.4}}});assert.deepEqual(s.months,['2026-10','2026-11','2026-12','2027-01']);assert.deepEqual(s.observed,[.5,.6,null,null]);assert.deepEqual(s.models[1].values,[null,.6,.4,null])});
