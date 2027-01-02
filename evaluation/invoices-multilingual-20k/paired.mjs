import fs from 'node:fs';
import {fieldMatches} from './verify.mjs';
function read(path){return fs.readFileSync(path,'utf8').trim().split('\n').map(l=>JSON.parse(l))}
const refs=read('frozen.jsonl'), rows=read('paired.jsonl');
const byHash=new Map(rows.map(x=>[x.sha256,x]));
const fields=JSON.parse(fs.readFileSync('contract.json')).acceptance.fields;
if(refs.length!==20000||fields.length!==5||byHash.size!==rows.length||new Set(refs.map(x=>x.sha256)).size!==20000)throw Error('invalid input');
const output=refs.map(x=>{
 const p=byHash.get(x.sha256);
 if(!p||p.id!==x.id||p.lang!==x.lang||p.tier!==x.tier)throw Error('missing or mismatched '+x.id);
 const record={id:x.id,sha256:x.sha256,series:x.series,lang:x.lang,capture:x.tier,partial:x.traits.partial_payment,vat_footer:x.traits.vat_in_footer,stamp:x.stamp,moved:x.relocated};
 for(const k of ['v1','v2']){
   for(const f of fields)record[k+'_'+f.name]=fieldMatches(f,p[k][f.name],x.reference[f.name]);
   record[k+'_pass']=fields.every(f=>record[k+'_'+f.name]);
 }
 return JSON.stringify(record);
});
fs.writeFileSync('flags-v4.jsonl',output.join('\n')+'\n');
console.log(output.length,'paired');
