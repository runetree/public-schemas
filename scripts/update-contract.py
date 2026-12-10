"""Refresh or freeze the local RTJ v1 contract; never publish or execute cases.

Without arguments, refresh the hashes of an editable alpha contract. With ``--freeze INPUT``, freeze it once:
write freeze.json, revision.json, contract.json, SHA256SUMS, CONTRACT_SHA256SUMS and FROZEN_SHA256SUMS from the
current bytes and the assessment in INPUT. A frozen contract is never rewritten by this script.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from freeze_evidence import validate_assessment
from datetime import date
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)

ROOT = Path(__file__).resolve().parents[1]
ALPHA_REVISION = "rtj-v1-2026-12-10"
FROZEN_REVISION = "rtj-v1-2026-12-09"
SCHEMAS = ["runetree-schema.json", "rune-set-schema.json"]
CONTRACT_FILES = [*(f"rtj/v1/{name}" for name in SCHEMAS),
                  "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md",
                  "spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md"]
ADOPTED_FILES = [*(f"rtj/v1/{name}" for name in SCHEMAS), "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md"]
PUBLICATION = {"localOnly": True, "gitTagCreated": False, "pushed": False, "hosted": False, "npmPublished": False}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def contract_hashes():
    hashes = {}
    for name in CONTRACT_FILES:
        require(not (ROOT / name).is_symlink(), "Symlink contract input: " + name)
        data = (ROOT / name).read_bytes()
        require(b'\r' not in data, f'Expected UTF-8/LF: {name}')
        data.decode("utf-8")
        hashes[name] = sha(data)
    return hashes


def inventory_outputs(hashes, manifest, frozen):
    outputs = {"rtj/v1/SHA256SUMS": "".join(f"{hashes['rtj/v1/' + name]}  {name}\n" for name in sorted(SCHEMAS)).encode(),
               "rtj/v1/contract.json": encode(manifest)}
    inventory = dict(hashes)
    inventory.update({name: sha(data) for name, data in outputs.items()})
    text = "".join(f"{inventory[name]}  {name}\n" for name in sorted(inventory)).encode()
    outputs["rtj/v1/CONTRACT_SHA256SUMS"] = text
    if frozen:
        outputs["rtj/v1/FROZEN_SHA256SUMS"] = text
    return outputs


TRANSACTION = ".contract-transaction"
# Written inside the transaction directory once its outcome is final; a directory carrying one of them is a
# leftover whose cleanup failed, not an interruption, and holds no bytes that recovery would need.
FINISHED_MARKERS = ("completed.json", "rolled-back.json")


def transaction_state(root=None):
    """'none', 'finished' (cleanup-only leftover) or 'interrupted' (requires manual recovery)."""
    stage = (root or ROOT) / TRANSACTION
    if not stage.exists():
        return "none"
    return "finished" if any((stage / marker).is_file() for marker in FINISHED_MARKERS) else "interrupted"


def require_no_transaction():
    """Remove a finished leftover; refuse an interrupted transaction."""
    state = transaction_state()
    if state == "finished":
        try:
            shutil.rmtree(ROOT / TRANSACTION)
        except OSError as error:
            raise ValueError("A finished contract transaction directory could not be removed; installation or rollback "
                             f"had completed, so no restore is needed. Delete {TRANSACTION} manually. ({error})") from error
        state = transaction_state()
    require(state == "none", "Interrupted contract transaction requires recovery")


def finish_transaction(stage, marker, names):
    """Record the final outcome before cleanup, so a cleanup failure cannot look like an interruption."""
    (stage / marker).write_bytes(encode(sorted(names)))
    try:
        shutil.rmtree(stage)
    except OSError as error:
        print(f"Warning: {TRANSACTION} could not be removed ({error}); it is marked {marker} and the next run removes it.",
              file=sys.stderr)


def install_outputs(outputs):
    """Stage all bytes; on replacement failure restore originals. Marker installed last.

    A surviving .contract-transaction directory without a completed.json or rolled-back.json marker means
    interruption: refuse retries, retain backups, and require operator recovery before any refresh/freeze.
    """
    stage = ROOT / TRANSACTION
    stage.mkdir()  # exclusive lock, including interrupted transactions
    replaced = []
    try:
        for name, data in outputs.items():
            target = ROOT / name
            require(not target.is_symlink(), "Symlink output: " + name)
            for folder in ["new", "old"]:
                (stage / folder / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / "new" / name).write_bytes(data)
            if target.exists():
                (stage / "old" / name).write_bytes(target.read_bytes())
        (stage / "outputs.json").write_bytes(encode(list(outputs)))
        for name in sorted(outputs, key=lambda n: (n == "rtj/v1/freeze.json", n)):
            os.replace(stage / "new" / name, ROOT / name)
            replaced.append(name)
    except BaseException:
        for name in reversed(replaced):
            backup = stage / "old" / name
            if backup.exists():
                restore = stage / "new" / name
                shutil.copyfile(backup, restore)
                os.replace(restore, ROOT / name)
            else:
                (ROOT / name).unlink()
        finish_transaction(stage, "rolled-back.json", replaced)
        raise
    finish_transaction(stage, "completed.json", replaced)


def write_inventories(hashes, manifest, frozen):
    install_outputs(inventory_outputs(hashes, manifest, frozen))


def refresh_alpha(updated_on=None):
    hashes = contract_hashes()
    previous = json.loads((ROOT / "rtj/v1/revision.json").read_text(encoding="utf-8"))
    record = {
        "recordVersion": 1, "format": "RTJ", "formatVersion": 1,
        "status": "local-alpha", "revision": ALPHA_REVISION,
        "updatedOn": updated_on or previous["updatedOn"],
        "files": dict(hashes),
        "assessment": {"status": "not-assessed", "limitations": ["No full artifact or corpus assessment of this revision."]},
        "publication": PUBLICATION,
    }
    record_bytes = encode(record)

    hashes["rtj/v1/revision.json"] = sha(record_bytes)
    manifest = {
        "manifestVersion": 1, "format": "RTJ", "formatVersion": 1,
        "status": "alpha", "revision": ALPHA_REVISION,
        "schemaAuthority": "https://github.com/runetree/public-schemas",
        "semanticSpecification": "spec/rtj/v1/specification.md",
        "semanticRules": "spec/rtj/v1/candidate.md",
        "conformancePolicy": "spec/rtj/v1/conformance.md",
        "maintenancePolicy": "spec/rtj/v1/maintenance.md",
        "revisionRecord": "rtj/v1/revision.json",
        "files": hashes,
    }
    outputs = inventory_outputs(hashes, manifest, frozen=False)
    outputs["rtj/v1/revision.json"] = record_bytes
    install_outputs(outputs)
    print("Updated alpha contract, revision record and integrity inventories; no publication or assessment performed.")


def prepare_freeze(input_path):
    """INPUT: {"frozenOn", "adoptedCandidate": {"revision", "files"}, "assessment"}; the assessment must report a
    zero-failure full corpus run against exactly the bytes being frozen."""
    require_no_transaction()
    request = json.loads(Path(input_path).read_text(encoding="utf-8"))
    hashes = contract_hashes()
    adopted = request["adoptedCandidate"]
    require(adopted['revision'] == ALPHA_REVISION and set(adopted['files']) == set(ADOPTED_FILES), 'Unexpected adopted candidate')
    assessment = request["assessment"]
    corpus = assessment["corpus"]
    require(corpus['fullRun'] is True and corpus['exclusionsCountAsPassed'] is False, 'A full corpus run is required')
    require(corpus['baselineFailures'] == 0 and corpus['exampleFailures'] == 0 and (corpus['auditFailures'] == 0), 'The freeze requires zero corpus failures')
    require(assessment['contractFiles'] == {name: hashes[name] for name in ADOPTED_FILES}, 'The assessment ran against different contract bytes')
    validate_assessment(assessment, hashes, ADOPTED_FILES, Path(input_path).resolve().parent)
    require(adopted["files"] == {name: hashes[name] for name in ADOPTED_FILES}, "Adopted candidate digests differ")
    frozen_on = request["frozenOn"]
    require(isinstance(frozen_on, str) and date.fromisoformat(frozen_on).isoformat() == frozen_on, "Invalid frozenOn date")
    record = {
        "freezeVersion": 1, "format": "RTJ", "formatVersion": 1,
        "revision": FROZEN_REVISION, "status": "frozen-locally", "frozenOn": frozen_on,
        "adoptedCandidate": adopted,
        "frozenFiles": dict(hashes),
        "assessment": assessment,
        "publication": PUBLICATION,
    }
    freeze_bytes = encode(record)

    revision = {
        "recordVersion": 1, "format": "RTJ", "formatVersion": 1,
        "status": "frozen", "revision": FROZEN_REVISION, "updatedOn": frozen_on,
        "files": dict(hashes),
        "assessment": {"status": "assessed", "freezeRecord": "rtj/v1/freeze.json",
                       "artifact": assessment["artifact"], "corpus": corpus,
                       "limitations": assessment["limitations"]},
        "publication": PUBLICATION,
    }
    revision_bytes = encode(revision)

    manifest_files = dict(hashes)
    manifest_files["rtj/v1/revision.json"] = sha(revision_bytes)
    manifest_files["rtj/v1/freeze.json"] = sha(freeze_bytes)
    manifest = {
        "manifestVersion": 1, "format": "RTJ", "formatVersion": 1,
        "status": "frozen", "revision": FROZEN_REVISION, "frozenOn": frozen_on,
        "schemaAuthority": "https://github.com/runetree/public-schemas",
        "semanticSpecification": "spec/rtj/v1/specification.md",
        "semanticRules": "spec/rtj/v1/candidate.md",
        "conformancePolicy": "spec/rtj/v1/conformance.md",
        "maintenancePolicy": "spec/rtj/v1/maintenance.md",
        "revisionRecord": "rtj/v1/revision.json",
        "freezeRecord": "rtj/v1/freeze.json",
        "files": manifest_files,
    }
    outputs = inventory_outputs(manifest_files, manifest, frozen=True)
    outputs.update({"rtj/v1/revision.json": revision_bytes, "rtj/v1/freeze.json": freeze_bytes})
    # Validate the complete proposed public artifact before touching authority files.
    with tempfile.TemporaryDirectory() as temporary:
        site = Path(temporary)
        names = [*CONTRACT_FILES, "index.html", "LICENSE"]
        for name in names:
            destination = site / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((ROOT / name).read_bytes())
        for name, data in outputs.items():
            (site / name).write_bytes(data)
        subprocess.run([sys.executable, str(Path(__file__).with_name("check-public.py")), "--site", str(site)], check=True)
    return outputs


def freeze(input_path):
    outputs = prepare_freeze(input_path)
    install_outputs(outputs)
    print(f"Froze {FROZEN_REVISION}; no publication performed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", metavar="INPUT", help="freeze the contract with the assessment in INPUT")
    parser.add_argument("--updated-on", type=date.fromisoformat, help="date of an alpha-only inventory refresh (YYYY-MM-DD)")
    arguments = parser.parse_args()
    if arguments.freeze and arguments.updated_on:
        parser.error("--updated-on applies only to an alpha inventory refresh")
    require_no_transaction()
    target = ROOT / "rtj/v1/contract.json"
    status = json.loads(target.read_text(encoding="utf-8")).get("status") if target.exists() else None
    if status == "frozen" or (ROOT / "rtj/v1/freeze.json").exists():
        raise SystemExit("The contract is frozen; this script never rewrites it. Follow the maintenance policy instead.")
    if status != "alpha":
        raise SystemExit("Only an existing explicitly alpha contract may be refreshed or frozen.")
    if arguments.freeze:
        freeze(arguments.freeze)
    else:
        refresh_alpha(arguments.updated_on.isoformat() if arguments.updated_on else None)
