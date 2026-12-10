"""Verify public RTJ resources, exact hashes and reference targets entirely offline."""
import argparse
import hashlib
import json
from freeze_evidence import validate_assessment
import re
from pathlib import Path
from urllib.parse import urldefrag, unquote, urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--site", type=Path, help="Also enforce the exact published artifact file list")
parser.add_argument("--mirror", type=Path, action="append", default=[], help="Read-only comparison with a bundled RTJ schema directory")
args = parser.parse_args()
root = args.site.resolve() if args.site else Path(__file__).resolve().parents[1]
if args.site:
    allowed = {
        "index.html", "LICENSE", "rtj/v1/runetree-schema.json",
        "rtj/v1/rune-set-schema.json", "rtj/v1/SHA256SUMS",
        "rtj/v1/contract.json", "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md",
        "spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md",
        "rtj/v1/revision.json", "rtj/v1/CONTRACT_SHA256SUMS",
    } | ({"rtj/v1/freeze.json", "rtj/v1/FROZEN_SHA256SUMS"} if (root / "rtj/v1/freeze.json").exists() else set())
    paths = list(root.rglob("*"))
    require(not any((p.is_symlink() for p in paths)), 'Published artifacts cannot contain symlinks')
    actual = {p.relative_to(root).as_posix() for p in paths if p.is_file()}
    require(actual == allowed, f'Unexpected published file list: {sorted(actual ^ allowed)}')
_stage = root / ".contract-transaction"
# A leftover marked finished (completed.json / rolled-back.json) only failed cleanup; anything else is an interruption.
require(not _stage.exists() or any((_stage / m).is_file() for m in ("completed.json", "rolled-back.json")),
        "Interrupted contract transaction requires recovery")
directory = root / "rtj" / "v1"
names = {"runetree-schema.json", "rune-set-schema.json"}
expected = {}
for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    digest, name = line.split()
    require(name in names and name not in expected, f'Unexpected or duplicate checksum entry: {name}')
    require(len(digest) == 64 and all((c in '0123456789abcdef' for c in digest)), name)
    expected[name] = digest
require(set(expected) == names, 'Checksum inventory must cover exactly the two RTJ schemas')

resources = {}
for name in sorted(names):
    data = (directory / name).read_bytes()
    require(b'\r' not in data, f'Expected LF bytes: {name}')
    require(hashlib.sha256(data).hexdigest() == expected[name], f'Checksum mismatch: {name}')
    resource = json.loads(data)
    identity = f"https://schemas.runetree.dev/rtj/v1/{name}"
    require(resource['$id'] == identity, name)
    require(b'https://runetree.dev/schema/' not in data, name)
    resources[identity] = resource

def verify(value, identity):
    if isinstance(value, dict):
        if "$ref" in value:
            base, fragment = urldefrag(value["$ref"])
            target = resources[base or identity]
            if fragment:
                require(fragment.startswith('/'), fragment)
                for token in unquote(fragment)[1:].split("/"):
                    token = token.replace("~1", "/").replace("~0", "~")
                    target = target[int(token)] if isinstance(target, list) else target[token]
        for child in value.values():
            verify(child, identity)
    elif isinstance(value, list):
        for child in value:
            verify(child, identity)

for identity, resource in resources.items():
    verify(resource, identity)

manifest = json.loads((directory / "contract.json").read_text(encoding="utf-8"))
require(manifest['manifestVersion'] == 1 and manifest['format'] == 'RTJ' and (manifest['formatVersion'] == 1), 'Invalid contract record')
require(manifest['status'] in {'alpha', 'frozen'}, 'Unknown contract status')
frozen = manifest["status"] == "frozen"
if not frozen:
    require(not (directory / 'freeze.json').exists() and (not (directory / 'FROZEN_SHA256SUMS').exists()), 'Cannot downgrade a frozen contract')
require(manifest['schemaAuthority'] == 'https://github.com/runetree/public-schemas', 'Invalid contract record')
require(manifest['semanticSpecification'] == 'spec/rtj/v1/specification.md', 'Invalid contract record')
require(manifest['semanticRules'] == 'spec/rtj/v1/candidate.md', 'Invalid contract record')
require(manifest['conformancePolicy'] == 'spec/rtj/v1/conformance.md', 'Invalid contract record')
require(manifest['maintenancePolicy'] == 'spec/rtj/v1/maintenance.md', 'Invalid contract record')
require(manifest['revisionRecord'] == 'rtj/v1/revision.json', 'Invalid contract record')
contract_files = {"rtj/v1/runetree-schema.json", "rtj/v1/rune-set-schema.json",
                  "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md",
                  "spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md", "rtj/v1/revision.json"}
if frozen:
    contract_files |= {"rtj/v1/freeze.json"}
    require(manifest['freezeRecord'] == 'rtj/v1/freeze.json' and re.fullmatch('\\d{4}-\\d{2}-\\d{2}', manifest['frozenOn']), 'Invalid contract record')
require(set(manifest['files']) == contract_files, 'Unexpected contract file inventory')
record = json.loads((root / manifest["revisionRecord"]).read_text(encoding="utf-8"))
require(record['recordVersion'] == 1 and record['format'] == 'RTJ' and (record['formatVersion'] == 1), 'Invalid contract record')
require(record['revision'] == manifest['revision'], 'Invalid contract record')
record_files = {name: digest for name, digest in manifest["files"].items() if name not in {"rtj/v1/revision.json", "rtj/v1/freeze.json"}}
require(record['files'] == record_files, 'Invalid contract record')
if frozen:
    require(record['status'] == 'frozen' and record['updatedOn'] == manifest['frozenOn'], 'Invalid contract record')
    require(record['assessment']['status'] == 'assessed' and record['assessment']['limitations'], 'Invalid contract record')
    freeze = json.loads((root / manifest["freezeRecord"]).read_text(encoding="utf-8"))
    require(freeze['freezeVersion'] == 1 and freeze['format'] == 'RTJ' and (freeze['formatVersion'] == 1), 'Invalid contract record')
    require(freeze['status'] == 'frozen-locally' and freeze['revision'] == manifest['revision'], 'Invalid contract record')
    require(freeze['frozenOn'] == manifest['frozenOn'], 'Invalid contract record')
    require(freeze['frozenFiles'] == record_files, 'Freeze record does not match the manifest digests')
    require(set(freeze['adoptedCandidate']['files']) == {'rtj/v1/runetree-schema.json', 'rtj/v1/rune-set-schema.json', 'spec/rtj/v1/candidate.md', 'spec/rtj/v1/conformance.md'}, 'Invalid contract record')
    assessment = freeze["assessment"]
    require(assessment['contractFiles'] == {name: freeze['frozenFiles'][name] for name in freeze['adoptedCandidate']['files']}, 'Assessed bytes differ from the frozen bytes')
    validate_assessment(assessment, freeze["frozenFiles"], freeze["adoptedCandidate"]["files"])
    require(freeze["adoptedCandidate"]["files"] == assessment["contractFiles"], "Adopted digests differ")
    corpus = assessment["corpus"]
    require(corpus['fullRun'] is True and corpus['exclusionsCountAsPassed'] is False, 'Invalid contract record')
    require(corpus['baselineFailures'] == 0 and corpus['exampleFailures'] == 0 and (corpus['auditFailures'] == 0), 'Invalid contract record')
    require(record['assessment']['corpus'] == corpus and record['assessment']['artifact'] == assessment['artifact'], 'Invalid contract record')
else:
    require(record['status'] == 'local-alpha', 'Invalid contract record')
    require(record['assessment']['status'] == 'not-assessed' and record['assessment']['limitations'], 'Invalid contract record')


def read_inventory(name):
    inventory = {}
    for line in (directory / name).read_text(encoding="utf-8").splitlines():
        digest, entry = line.split()
        require(entry not in inventory and re.fullmatch('[0-9a-f]{64}', digest), f'Invalid {name} entry')
        inventory[entry] = digest
    require(set(inventory) == contract_files | {'rtj/v1/contract.json', 'rtj/v1/SHA256SUMS'}, f'{name} inventory mismatch')
    for entry, digest in inventory.items():
        changed = "Frozen bytes changed" if name == "FROZEN_SHA256SUMS" else "Contract bytes changed"
        require(hashlib.sha256((root / entry).read_bytes()).hexdigest() == digest, f'{changed}: {entry}')


read_inventory("CONTRACT_SHA256SUMS")
if frozen:
    read_inventory("FROZEN_SHA256SUMS")
for name, digest in manifest["files"].items():
    source = root / name
    require(not source.is_symlink(), name)
    data = source.read_bytes()
    require(b'\r' not in data, name)
    data.decode("utf-8")
    require(hashlib.sha256(data).hexdigest() == digest, f'Contract hash mismatch: {name}')
spec = (root / manifest["semanticSpecification"]).read_text(encoding="utf-8")
require(f"Revision: `{manifest['revision']}`." in spec, 'Manifest/spec revision mismatch')
if not frozen:
    require('Status: **editable local alpha; pending freeze**.' in spec, 'Alpha specification must state pending freeze')
    for resource in resources.values():
        comment = resource.get("$comment", "")
        require(manifest['revision'] in comment and 'pending freeze' in comment and ('Editable alpha' in comment), 'Alpha schema lifecycle comment mismatch')
if frozen:
    require("pending freeze" not in spec.lower() and "frozen" in spec.lower(), "Frozen specification lifecycle mismatch")
    for resource in resources.values():
        comment = resource.get("$comment", "")
        require(manifest["revision"] in comment and "frozen" in comment.lower() and "pending freeze" not in comment.lower(), "Frozen schema lifecycle mismatch")
rules = (root / manifest["semanticRules"]).read_text(encoding="utf-8")
adopted_revision = freeze["adoptedCandidate"]["revision"] if frozen else manifest["revision"]
require(f'Revision: `{adopted_revision}`.' in rules, 'Semantic rules revision mismatch')
for name in [name for name in contract_files if name.endswith(".md")]:
    for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", (root / name).read_text(encoding="utf-8")):
        if urlsplit(link).scheme:
            continue
        base, _ = urldefrag(link)
        target = ((root / name).parent / unquote(base)).resolve() if base else (root / name).resolve()
        require(target.is_relative_to(root.resolve()) and target.is_file(), f'Missing or external local spec link: {link}')
for mirror in args.mirror:
    for name in sorted(names | {"SHA256SUMS"}):
        require((mirror / name).read_bytes() == (directory / name).read_bytes(), f'RTJ mirror drift: {mirror / name}')
print(f'Verified RTJ {manifest["status"]} contract hashes, IDs and references offline; requested mirrors match.')
