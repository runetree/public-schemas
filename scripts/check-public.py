"""Verify public RTJ resources, exact hashes and reference targets entirely offline."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urldefrag, unquote

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--site", type=Path, help="Also enforce the exact published artifact file list")
args = parser.parse_args()
root = args.site.resolve() if args.site else Path(__file__).resolve().parents[1]
if args.site:
    allowed = {
        "index.html", "LICENSE", "rtj/v1/runetree-schema.json",
        "rtj/v1/rune-set-schema.json", "rtj/v1/SHA256SUMS",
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
print("Verified 2 public RTJ schemas, exact checksums, canonical IDs and all reference fragments offline.")
