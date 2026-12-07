"""Verify public RTJ resources, exact hashes and reference targets entirely offline."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urldefrag, unquote, urlsplit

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
        "rtj/v1/freeze.json", "rtj/v1/FROZEN_SHA256SUMS",
    }
    paths = list(root.rglob("*"))
    assert not any(p.is_symlink() for p in paths), "Published artifacts cannot contain symlinks"
    actual = {p.relative_to(root).as_posix() for p in paths if p.is_file()}
    assert actual == allowed, f"Unexpected published file list: {sorted(actual ^ allowed)}"
directory = root / "rtj" / "v1"
names = {"runetree-schema.json", "rune-set-schema.json"}
expected = {}
for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    digest, name = line.split()
    assert name in names and name not in expected, f"Unexpected or duplicate checksum entry: {name}"
    assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), name
    expected[name] = digest
assert set(expected) == names, "Checksum inventory must cover exactly the two RTJ schemas"

resources = {}
for name in sorted(names):
    data = (directory / name).read_bytes()
    assert b"\r" not in data, f"Expected LF bytes: {name}"
    assert hashlib.sha256(data).hexdigest() == expected[name], f"Checksum mismatch: {name}"
    resource = json.loads(data)
    identity = f"https://schemas.runetree.dev/rtj/v1/{name}"
    assert resource["$id"] == identity, name
    assert b"https://runetree.dev/schema/" not in data, name
    resources[identity] = resource

def verify(value, identity):
    if isinstance(value, dict):
        if "$ref" in value:
            base, fragment = urldefrag(value["$ref"])
            target = resources[base or identity]
            if fragment:
                assert fragment.startswith("/"), fragment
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
assert manifest["manifestVersion"] == 1 and manifest["format"] == "RTJ" and manifest["formatVersion"] == 1
assert manifest["status"] in {"candidate", "frozen"}, "Unknown contract status"
if manifest["status"] == "candidate":
    assert not (directory / "freeze.json").exists() and not (directory / "FROZEN_SHA256SUMS").exists(), "Cannot downgrade a frozen contract"
assert manifest["schemaAuthority"] == "https://github.com/runetree/public-schemas"
assert manifest["semanticSpecification"] == ("spec/rtj/v1/specification.md" if manifest["status"] == "frozen" else "spec/rtj/v1/candidate.md")
assert manifest["conformancePolicy"] == "spec/rtj/v1/conformance.md"
contract_files = {"rtj/v1/runetree-schema.json", "rtj/v1/rune-set-schema.json",
                  "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md"}
if manifest["status"] == "frozen":
    contract_files |= {"spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md", "rtj/v1/freeze.json"}
    assert manifest["adoptedSemanticSpecification"] == "spec/rtj/v1/candidate.md"
    assert manifest["maintenancePolicy"] == "spec/rtj/v1/maintenance.md"
    assert manifest["freezeRecord"] == "rtj/v1/freeze.json"
    freeze = json.loads((root / manifest["freezeRecord"]).read_text(encoding="utf-8"))
    assert freeze["freezeVersion"] == 1 and freeze["format"] == "RTJ" and freeze["formatVersion"] == 1
    assert freeze["status"] == "frozen-locally" and freeze["revision"] == manifest["revision"]
    assert freeze["frozenOn"] == manifest["frozenOn"]
    assert set(freeze["adoptedCandidate"]["files"]) == {
        "rtj/v1/runetree-schema.json", "rtj/v1/rune-set-schema.json", "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md"}
    assert freeze["frozenFiles"] == {name: digest for name, digest in manifest["files"].items() if name != "rtj/v1/freeze.json"}
    for name, digest in freeze["adoptedCandidate"]["files"].items():
        assert manifest["files"][name] == digest, "Assessed bytes changed during adoption"
    assessment = freeze["assessment"]
    assert assessment["corpus"]["baselineFailures"] == 0
    assert assessment["corpus"]["exclusionsCountAsPassed"] is False
    seals = {}
    for line in (directory / "FROZEN_SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split()
        assert name not in seals and re.fullmatch(r"[0-9a-f]{64}", digest), "Invalid frozen checksum entry"
        seals[name] = digest
    assert set(seals) == contract_files | {"rtj/v1/contract.json", "rtj/v1/SHA256SUMS"}, "Frozen inventory mismatch"
    for name, digest in seals.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, f"Frozen bytes changed: {name}"
assert set(manifest["files"]) == contract_files, "Unexpected contract file inventory"
for name, digest in manifest["files"].items():
    source = root / name
    assert not source.is_symlink(), name
    data = source.read_bytes()
    assert b"\r" not in data, name
    data.decode("utf-8")
    assert hashlib.sha256(data).hexdigest() == digest, f"Contract hash mismatch: {name}"
spec = (root / manifest["semanticSpecification"]).read_text(encoding="utf-8")
assert f'Revision: `{manifest["revision"]}`.' in spec, "Manifest/spec revision mismatch"
if manifest["status"] == "frozen":
    adopted = (root / manifest["adoptedSemanticSpecification"]).read_text(encoding="utf-8")
    assert f'Revision: `{freeze["adoptedCandidate"]["revision"]}`.' in adopted
for name in [name for name in contract_files if name.endswith(".md")]:
    for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", (root / name).read_text(encoding="utf-8")):
        if urlsplit(link).scheme:
            continue
        base, _ = urldefrag(link)
        target = ((root / name).parent / unquote(base)).resolve() if base else (root / name).resolve()
        assert target.is_relative_to(root.resolve()) and target.is_file(), f"Missing or external local spec link: {link}"
for mirror in args.mirror:
    for name in sorted(names | {"SHA256SUMS"}):
        assert (mirror / name).read_bytes() == (directory / name).read_bytes(), f"RTJ mirror drift: {mirror / name}"
print(f'Verified RTJ {manifest["status"]} contract hashes, IDs and references offline; requested mirrors match.')
