"""Refresh the unfrozen RTJ candidate's checksums and contract manifest locally."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISION = "rtj-v1-candidate-2026-12-07-phase2"
SCHEMAS = ["runetree-schema.json", "rune-set-schema.json"]
CONTRACT_FILES = [*(f"rtj/v1/{name}" for name in SCHEMAS),
                  "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md"]

if __name__ == "__main__":
    target = ROOT / "rtj/v1/contract.json"
    if (ROOT / "rtj/v1/freeze.json").exists() or (ROOT / "rtj/v1/FROZEN_SHA256SUMS").exists():
        raise SystemExit("Cannot rewrite a frozen contract; publish errata or a new format version separately.")
    if target.exists():
        if json.loads(target.read_text(encoding="utf-8"))["status"] != "candidate":
            raise SystemExit("Cannot rewrite a frozen contract")
    hashes = {}
    for name in CONTRACT_FILES:
        data = (ROOT / name).read_bytes()
        assert b"\r" not in data, f"Expected UTF-8/LF: {name}"
        data.decode("utf-8")
        hashes[name] = hashlib.sha256(data).hexdigest()
    manifest = {
        "manifestVersion": 1, "format": "RTJ", "formatVersion": 1,
        "status": "candidate", "revision": REVISION,
        "schemaAuthority": "https://github.com/runetree/public-schemas",
        "semanticSpecification": "spec/rtj/v1/candidate.md",
        "conformancePolicy": "spec/rtj/v1/conformance.md",
        "files": hashes,
    }
    sums = "".join(f"{hashes['rtj/v1/' + name]}  {name}\n" for name in sorted(SCHEMAS))
    (ROOT / "rtj/v1/SHA256SUMS").write_bytes(sums.encode("utf-8"))
    target.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    print("Updated candidate manifest and RTJ schema checksums; no publication performed.")
