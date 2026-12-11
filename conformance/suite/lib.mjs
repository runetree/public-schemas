// SPDX-FileCopyrightText: 2026 Will Rudolph
// SPDX-License-Identifier: Apache-2.0
// Case loading shared by implementations' qualification drivers. Moved from conformance-rtj runners/lib.mjs,
// keeping only what current drivers use (loadCases, sha256, readJson, argumentsOf).
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {existsSync,readFileSync,realpathSync} from 'node:fs';
import path from 'node:path';

export const sha256=bytes=>createHash('sha256').update(bytes).digest('hex');
export const readJson=async file=>JSON.parse(await readFile(file,'utf8'));
export function argumentsOf(argv=process.argv.slice(2)){
 const options={};for(let i=0;i<argv.length;i+=2){assert.ok(argv[i].startsWith('--')&&argv[i+1]&&!argv[i+1].startsWith('--'),'Expected --option value');assert.ok(!Object.hasOwn(options,argv[i].slice(2)),'Duplicate option');options[argv[i].slice(2)]=argv[i+1];}return options;
}

/**
 * Load and verify cases.json from a fixture directory (conformance/fixtures/rtj/v1). Requirement sources are read
 * from the live contract files under contractRoot (default: the repository root four levels up), whose
 * rtj/v1/revision.json must name the cases' contractRevision, or, once frozen, rtj/v1/freeze.json its adopted candidate. Returns those source texts as inputs (by requirement
 * source; implementations validate schema-layer cases against the JSON ones), the requirements, and verifyFile for
 * fixture bytes.
 */
export async function loadCases(directory,{contractRoot}={}){
 const root=path.resolve(directory),contract=path.resolve(contractRoot??path.join(root,'../../../..')),manifest=await readJson(path.join(root,'cases.json'));
 assert.equal(manifest.version,1);
 const revision=await readJson(path.join(contract,'rtj/v1/revision.json')),freezeRecord=path.join(contract,'rtj/v1/freeze.json');
 // A frozen contract keeps the revision of the candidate it adopted; fixtures written for that candidate still apply.
 const adopted=existsSync(freezeRecord)?(await readJson(freezeRecord)).adoptedCandidate?.revision:undefined;
 assert.ok([revision.revision,adopted].includes(manifest.contractRevision),'Fixtures target '+manifest.contractRevision+' but the contract is '+revision.revision+(adopted?' (adopting '+adopted+')':''));
 const within=(base,file)=>{assert.equal(typeof file,'string');assert.ok(!path.isAbsolute(file));const target=realpathSync(path.resolve(base,file));assert.ok(target.startsWith(realpathSync(base)+path.sep),'Path escapes its root: '+file);return target;};
 const verifyFile=(file,digest)=>{assert.match(digest,/^[a-f0-9]{64}$/);const bytes=readFileSync(within(root,file));assert.equal(sha256(bytes),digest,'Digest mismatch: '+file);return bytes;};
 const inputs=new Map();for(const r of manifest.requirements)if(!inputs.has(r.source))inputs.set(r.source,readFileSync(within(contract,r.source),'utf8'));
 const requirements=new Map();for(const r of manifest.requirements){assert.ok(!requirements.has(r.id));assert.ok(r.statement?.trim());const text=inputs.get(r.source);if(r.source.endsWith('.json')){let value=JSON.parse(text);for(const key of r.locator.slice(1).split('/')){const decoded=key.replaceAll('~1','/').replaceAll('~0','~');assert.ok(value&&Object.hasOwn(value,decoded),'Missing locator '+r.locator+' in '+r.source);value=value[decoded];}}else assert.ok(text.split(/\r?\n/).some(line=>line.replace(/^#+ /,'').trimEnd()===r.locator),'Missing heading '+r.locator+' in '+r.source);requirements.set(r.id,r);}
 const seen=new Set(),covered=new Set();
 for(const c of manifest.cases){assert.match(c.id,/^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)+$/);assert.ok(!seen.has(c.id)&&requirements.has(c.requirement));seen.add(c.id);covered.add(c.requirement);assert.ok(['accept','reject','preserve','refuse'].includes(c.expected));assert.ok(['parse','raw-parse','schema','semantic','round-trip','processing','edit','detachment','stored-value'].includes(c.layer));assert.equal(c.comparison,c.expected==='preserve'?'normalized':'verdict');verifyFile(c.input.path,c.input.sha256);if(c.output)verifyFile(c.output.path,c.output.sha256);if(c.expected==='preserve')assert.ok(c.output);if(c.expected==='refuse')assert.ok(c.limits);}
 for(const r of requirements.values())assert.ok(covered.has(r.id)||r.gap?.trim(),'Missing coverage '+r.id);
 return {root,contractRoot:contract,manifest,inputs,requirements,verifyFile};
}
