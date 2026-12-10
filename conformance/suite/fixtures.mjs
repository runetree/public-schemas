// SPDX-FileCopyrightText: 2026 Will Rudolph
// SPDX-License-Identifier: Apache-2.0
// Reads and verifies an RTJ fixture set: metadata and hash inspection only. Importing this module never loads an
// implementation or executes cases. Moved from conformance-rtj runners/public-corpus.mjs.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync,lstatSync,realpathSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
function contained(root, relative) {
  assert.equal(typeof relative, 'string');
  assert.ok(relative && !relative.includes('\\') && relative.split('/').every(p => p && p !== '.' && p !== '..' && !p.includes(':')), 'Unsafe fixture path');
  let current = root;
  for (const part of relative.split('/')) {
    current = path.join(current, part);
    assert.ok(!lstatSync(current).isSymbolicLink(), 'Fixture paths cannot use symlinks');
  }
  assert.ok(lstatSync(current).isFile(), 'Expected fixture file');
  assert.ok(realpathSync(current).startsWith(realpathSync(root) + path.sep), 'Fixture file escapes the fixture set');
  return current;
}
function inventory(root, directory = root) {
  return readdirSync(directory, {withFileTypes: true}).sort((a,b) => a.name.localeCompare(b.name)).flatMap(entry => {
    const file = path.join(directory, entry.name);
    assert.ok(!entry.isSymbolicLink(), 'A fixture set cannot contain symlinks');
    return entry.isDirectory() ? inventory(root, file) : [path.relative(root, file).replaceAll('\\','/')];
  });
}

/** Verify every file of the fixture set named by manifestPath against expectedSha256 and the manifest's digests. */
export function readFixtures(manifestPath, expectedSha256) {
  assert.ok(typeof manifestPath === 'string' && manifestPath, 'Supply the fixture manifest path');
  assert.match(expectedSha256 ?? '', /^[a-f0-9]{64}$/, 'Supply the fixture manifest SHA-256');
  const absolute = path.resolve(manifestPath);
  assert.ok(!lstatSync(absolute).isSymbolicLink(), 'Manifest cannot be a symlink');
  const bytes = readFileSync(absolute);
  assert.equal(sha256(bytes), expectedSha256, 'Fixture manifest digest mismatch');
  const manifest = JSON.parse(bytes), root = path.dirname(absolute);
  assert.ok(!lstatSync(root).isSymbolicLink(),'Fixture root cannot be a symlink');
  assert.equal(manifest.manifestVersion, 1);
  assert.equal(manifest.format, 'RTJ');
  assert.equal(manifest.formatVersion, 1);
  assert.ok(typeof manifest.id === 'string' && manifest.id);
  assert.ok(manifest.files && typeof manifest.files === 'object' && !Array.isArray(manifest.files));
  for (const [file, digest] of Object.entries(manifest.files)) {
    assert.match(digest, /^[a-f0-9]{64}$/);
    assert.equal(sha256(readFileSync(contained(root,file))), digest, 'Fixture file digest mismatch: ' + file);
  }
  assert.deepEqual(inventory(root).sort(), [...Object.keys(manifest.files),path.basename(absolute)].sort(), 'Unlisted or missing fixture files');
  assert.ok(Array.isArray(manifest.examples) && manifest.examples.length, 'No examples in the fixture set');
  const ids = new Set(), paths = new Set();
  const examples = manifest.examples.map(example => {
    assert.ok(typeof example.id === 'string' && example.id && !ids.has(example.id), 'Duplicate example ID');
    assert.ok(!paths.has(example.path), 'Duplicate example path');
    assert.match(example.path, /^examples\/[^/]+\.rtj$/);
    assert.equal(manifest.files[example.path],example.sha256,'Example digest absent from the fixture inventory');
    ids.add(example.id); paths.add(example.path);
    return {...example, absolute: contained(root,example.path)};
  });
  assert.deepEqual([...paths].sort(),Object.keys(manifest.files).filter(f => f.startsWith('examples/')).sort(),'Incomplete example inventory');
  assert.ok(manifest.cases && manifest.cases.path === 'cases.json' && Number.isSafeInteger(manifest.cases.count), 'Expected cases.json in the manifest');
  assert.ok(Object.hasOwn(manifest.files, 'cases.json'), 'cases.json absent from the fixture inventory');
  const casesPath = contained(root, 'cases.json'), cases = JSON.parse(readFileSync(casesPath, 'utf8'));
  assert.equal(cases.contractRevision, manifest.contractRevision, 'Cases and manifest name different contract revisions');
  assert.equal(cases.cases.length, manifest.cases.count, 'Case count mismatch');
  const caseIds = new Set();
  for (const entry of cases.cases) {
    assert.ok(!caseIds.has(entry.id),'Duplicate case ID'); caseIds.add(entry.id);
    assert.ok(['accept','reject','preserve','refuse'].includes(entry.expected),'Unknown expected verdict');
    for (const key of ['input','output']) if(entry[key]) {
      assert.equal(manifest.files[entry[key].path], entry[key].sha256, 'Case fixture digest mismatch: ' + entry.id);
    }
  }
  return {manifest,manifestPath:absolute,manifestSha256:expectedSha256,root,examples,
    examplesDirectory:path.join(root,'examples'),casesPath};
}

/** Short identity of a verified fixture set, for reports. */
export function fixtureIdentity(selection) {
  return {id:selection.manifest.id,manifest:selection.manifestPath,sha256:selection.manifestSha256,
    contractRevision:selection.manifest.contractRevision,cases:selection.manifest.cases.count,
    examples:selection.examples.length};
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const {argumentsOf} = await import('./lib.mjs');
  const options = argumentsOf();
  console.log(JSON.stringify({kind:'fixture-inspection',casesExecuted:false,
    ...fixtureIdentity(readFixtures(options.manifest,options.sha256))},null,2));
}
