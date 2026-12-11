"""Inspect the RTJ v1 conformance fixtures: inventory, hashes and references to the live contract.

Never parses fixture cases as RTJ and never runs an implementation.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = "conformance/fixtures/rtj/v1"
VERDICTS = {"accept", "reject", "preserve", "refuse"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contained(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("Expected a relative POSIX path")
    parts = relative.split("/")
    if any(part in {"", ".", ".."} or ":" in part for part in parts):
        raise ValueError("Unsafe fixture path: " + relative)
    current = root.resolve()
    for part in parts:
        current /= part
        if current.is_symlink():
            raise ValueError("Fixture paths cannot use symlinks")
    if not current.is_file() or not current.resolve().is_relative_to(root.resolve()):
        raise ValueError("Missing or escaping file: " + relative)
    return current


def resolves(text, source, locator):
    if source.endswith(".json"):
        value = json.loads(text)
        for key in locator[1:].split("/"):
            key = key.replace("~1", "/").replace("~0", "~")
            if not isinstance(value, dict) or key not in value:
                return False
            value = value[key]
        return True
    return any(line.lstrip("#").strip() == locator for line in text.splitlines() if line.startswith("#"))


def inspect(root=ROOT):
    fixtures = root / FIXTURES
    manifest_path = contained(fixtures, "manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("manifestVersion") != 1 or manifest.get("format") != "RTJ" or manifest.get("formatVersion") != 1:
        raise ValueError("Unsupported fixture manifest")
    for relative, expected in manifest["files"].items():
        if digest(contained(fixtures, relative)) != expected:
            raise ValueError("Fixture file digest mismatch: " + relative)
    paths = list(fixtures.rglob("*"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("Fixtures cannot contain symlinks")
    actual = {p.relative_to(fixtures).as_posix() for p in paths if p.is_file()}
    if actual != set(manifest["files"]) | {"manifest.json"}:
        raise ValueError("Unlisted or missing fixture files")
    example_ids, example_paths = set(), set()
    for example in manifest["examples"]:
        if example["id"] in example_ids or example["path"] in example_paths:
            raise ValueError("Duplicate example")
        example_ids.add(example["id"])
        example_paths.add(example["path"])
        if not example["path"].startswith("examples/") or not example["path"].endswith(".rtj"):
            raise ValueError("Invalid example path")
        if manifest["files"].get(example["path"]) != example["sha256"]:
            raise ValueError("Example is missing its file digest")
    if not example_ids or example_paths != {name for name in manifest["files"] if name.startswith("examples/")}:
        raise ValueError("Example inventory is incomplete")
    if manifest.get("cases", {}).get("path") != "cases.json" or "cases.json" not in manifest["files"]:
        raise ValueError("Expected cases.json in the manifest")
    cases = json.loads(contained(fixtures, "cases.json").read_text(encoding="utf-8"))
    if len(cases["cases"]) != manifest["cases"]["count"]:
        raise ValueError("Case count mismatch")
    revision = json.loads(contained(root, "rtj/v1/revision.json").read_text(encoding="utf-8"))["revision"]
    # A frozen contract keeps the revision of the candidate it adopted; fixtures written for that candidate still apply.
    adopted = None
    if (root / "rtj/v1/freeze.json").is_file():
        adopted = json.loads(contained(root, "rtj/v1/freeze.json").read_text(encoding="utf-8"))["adoptedCandidate"]["revision"]
    if manifest["contractRevision"] != cases["contractRevision"] or cases["contractRevision"] not in {revision, adopted}:
        raise ValueError("Fixtures target %s but the contract is %s%s" % (cases["contractRevision"], revision, " (adopting %s)" % adopted if adopted else ""))
    requirement_ids, sources = set(), {}
    for requirement in cases["requirements"]:
        if requirement["id"] in requirement_ids:
            raise ValueError("Duplicate requirement")
        requirement_ids.add(requirement["id"])
        source = requirement["source"]
        if source not in sources:
            sources[source] = contained(root, source).read_text(encoding="utf-8")
        if not resolves(sources[source], source, requirement["locator"]):
            raise ValueError("Requirement locator not found: %s in %s" % (requirement["locator"], source))
    case_ids, covered = set(), set()
    for entry in cases["cases"]:
        if entry["id"] in case_ids or entry["expected"] not in VERDICTS:
            raise ValueError("Invalid or duplicate case")
        if entry["requirement"] not in requirement_ids:
            raise ValueError("Unknown requirement: " + entry["requirement"])
        case_ids.add(entry["id"])
        covered.add(entry["requirement"])
        for key in ["input", "output"]:
            if key in entry and manifest["files"].get(entry[key]["path"]) != entry[key]["sha256"]:
                raise ValueError("Case fixture digest mismatch: " + entry["id"])
    gaps = sorted(r["id"] for r in cases["requirements"] if r["id"] not in covered and not r.get("gap"))
    if gaps:
        raise ValueError("Requirements without cases: " + ", ".join(gaps))
    return {"passed": True, "kind": "fixture-inspection", "casesExecuted": False, "id": manifest["id"],
            "manifest": str(manifest_path), "sha256": digest(manifest_path), "contractRevision": revision,
            "cases": len(case_ids), "examples": len(example_ids), "files": len(manifest["files"]),
            "requirementSources": sorted(sources)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    arguments = parser.parse_args()
    print(json.dumps(inspect(arguments.root.resolve()), indent=2))
