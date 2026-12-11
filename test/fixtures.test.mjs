// SPDX-FileCopyrightText: 2026 Will Rudolph
// SPDX-License-Identifier: Apache-2.0
// Fixture reader and case loading. Synthetic sets plus the repository's own fixture set; no implementation is
// imported and no case is executed. Ported from conformance-rtj test/public-corpus.test.mjs.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {readFixtures,fixtureIdentity} from '../conformance/suite/fixtures.mjs';
import {loadCases} from '../conformance/suite/lib.mjs';
import {currentManifest} from './fixture-paths.mjs';

const digest=bytes=>createHash('sha256').update(bytes).digest('hex');

function synthetic(run){
 const root=mkdtempSync(path.join(tmpdir(),'rtj-fixture-metadata-'));
 const put=(file,bytes)=>{const target=path.join(root,file);mkdirSync(path.dirname(target),{recursive:true});writeFileSync(target,bytes);return digest(readFileSync(target));};
 try{
  const example=put('examples/example.rtj','synthetic bytes; deliberately not valid RTJ'),input=put('fixtures/input.rtj','unexecuted bytes');
  const cases=JSON.stringify({version:1,contractRevision:'synthetic',cases:[{id:'example.accept',expected:'accept',input:{path:'fixtures/input.rtj',sha256:input}}]});
  const files={'examples/example.rtj':example,'fixtures/input.rtj':input,'cases.json':put('cases.json',cases)};
  const manifest={manifestVersion:1,id:'synthetic',format:'RTJ',formatVersion:1,contractRevision:'synthetic',
   cases:{path:'cases.json',count:1},examples:[{id:'example',path:'examples/example.rtj',sha256:example}],files};
  const save=()=>{put('manifest.json',JSON.stringify(manifest));return digest(readFileSync(path.join(root,'manifest.json')));};
  run({root,manifest,save,put});
 }finally{
  assert.ok(path.resolve(root).startsWith(path.resolve(tmpdir())+path.sep) && path.basename(root).startsWith('rtj-fixture-metadata-'));
  rmSync(root,{recursive:true,force:true});
 }
}

test('explicit manifest selection is metadata only, even for non-RTJ fixture bytes',()=>synthetic(({root,save})=>{
 const selected=readFixtures(path.join(root,'manifest.json'),save());
 assert.equal(selected.examples.length,1);assert.equal(selected.manifest.cases.count,1);
 assert.deepEqual(fixtureIdentity(selected),{id:'synthetic',manifest:path.join(root,'manifest.json'),sha256:selected.manifestSha256,
  contractRevision:'synthetic',cases:1,examples:1});
 assert.throws(()=>readFixtures(undefined,undefined),/fixture manifest path/);
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),'0'.repeat(64)),/digest mismatch/);
}));
test('tampered files fail before any implementation is loaded',()=>synthetic(({root,save,put})=>{
 const sha=save();put('examples/example.rtj','changed');
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),sha),/digest mismatch/);
}));
test('an unlisted file cannot enter discovery',()=>synthetic(({root,save,put})=>{
 const sha=save();put('examples/extra.rtj','extra');
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),sha),/Unlisted or missing/);
}));
test('duplicate example IDs and path escapes are rejected',()=>synthetic(({root,manifest,save})=>{
 manifest.examples.push({...manifest.examples[0]});
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),save()),/Duplicate/);
 manifest.examples.pop();manifest.files['../escape.rtj']='0'.repeat(64);
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),save()),/Unsafe fixture path/);
}));
test('case fixture references retain their own pinned digests',()=>synthetic(({root,manifest,put,save})=>{
 const cases=JSON.stringify({version:1,contractRevision:'synthetic',cases:[{id:'example.accept',expected:'accept',input:{path:'fixtures/input.rtj',sha256:'0'.repeat(64)}}]});
 manifest.files['cases.json']=put('cases.json',cases);
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),save()),/Case fixture digest mismatch/);
}));
test('cases and manifest must name the same contract revision and count',()=>synthetic(({root,manifest,save})=>{
 manifest.contractRevision='other';
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),save()),/different contract revisions/);
 manifest.contractRevision='synthetic';manifest.cases.count=2;
 assert.throws(()=>readFixtures(path.join(root,'manifest.json'),save()),/Case count mismatch/);
}));

test('the repository fixture set verifies and its cases load against the live contract',async()=>{
 const selected=readFixtures(currentManifest,digest(readFileSync(currentManifest)));
 assert.equal(selected.examples.length,51);assert.equal(selected.manifest.cases.count,323);
 const context=await loadCases(selected.root);
 assert.equal(context.manifest.cases.length,323);
 assert.equal(context.requirements.size,16);
 assert.deepEqual([...context.inputs.keys()].sort(),['conformance/notes/runetree-multipleof-policy-addendum.md','rtj/v1/rune-set-schema.json',
  'rtj/v1/runetree-schema.json','spec/rtj/v1/candidate.md','spec/rtj/v1/conformance.md']);
 assert.equal(context.inputs.get('rtj/v1/runetree-schema.json'),readFileSync(path.join(context.contractRoot,'rtj/v1/runetree-schema.json'),'utf8'));
});
test('loading refuses fixtures that target another contract revision',async()=>{
 const contractRoot=mkdtempSync(path.join(tmpdir(),'rtj-fixture-metadata-'));
 try{
  mkdirSync(path.join(contractRoot,'rtj/v1'),{recursive:true});writeFileSync(path.join(contractRoot,'rtj/v1/revision.json'),JSON.stringify({revision:'rtj-v1-other'}));
  await assert.rejects(loadCases(path.dirname(currentManifest),{contractRoot}),/Fixtures target rtj-v1-2026-12-10 but the contract is rtj-v1-other/);
  writeFileSync(path.join(contractRoot,'rtj/v1/freeze.json'),JSON.stringify({adoptedCandidate:{revision:'rtj-v1-2026-12-09'}}));
  await assert.rejects(loadCases(path.dirname(currentManifest),{contractRoot}),/but the contract is rtj-v1-other \(adopting rtj-v1-2026-12-09\)/);
 }finally{rmSync(contractRoot,{recursive:true,force:true});}
});
