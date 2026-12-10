"""Synthetic evidence/preparation and transactional I/O only: never freeze or run cases."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from freeze_evidence import validate_assessment
spec = importlib.util.spec_from_file_location("updater", SCRIPTS / "update-contract.py")
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class HardeningTests(unittest.TestCase):
    def fixture(self, root):
        def write(name, value):
            data = value if isinstance(value, bytes) else json.dumps(value).encode()
            (root / name).write_bytes(data)
            return hashlib.sha256(data).hexdigest()
        artifact = dict(name="synthetic", version="0-test", path="archive", sha256=write("archive", b"fixture only"))
        corpus = dict(release="synthetic", manifestPath="manifest", manifestSha256=write("manifest", dict(release="synthetic", cases=["a", "b"])),
                      profile="synthetic", environment="unittest", scope="full", fullRun=True, exclusionsCountAsPassed=False,
                      baselineFailures=0, exampleFailures=0, auditFailures=0, failed=0, refused=0, unsupported=0, excluded=0, unexecuted=0,
                      expected=2, completed=2, passed=2)
        hashes = {"contract": "a" * 64}
        report = dict(artifact=artifact, contractFiles=hashes, corpus=copy.deepcopy(corpus), results=[dict(id=k, status="passed") for k in ["a", "b"]])
        corpus.update(reportPath="report", reportSha256=write("report", report))
        return dict(artifact=artifact, corpus=corpus, contractFiles=hashes, limitations=["Synthetic test only"]), hashes

    def test_evidence_and_rejections(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            assessment, hashes = self.fixture(root)
            validate_assessment(assessment, hashes, hashes, root)
            mutations = [lambda a: a.update(artifact={}), lambda a: a.update(limitations=[]),
                         lambda a: a["corpus"].update(fullRun=False), lambda a: a["corpus"].update(scope="bounded"),
                         lambda a: a["corpus"].update(completed=1), lambda a: a["corpus"].update(failed=True),
                         lambda a: a["corpus"].update(excluded=1), lambda a: a["artifact"].update(sha256="0"*64),
                         lambda a: a["corpus"].update(manifestSha256="0"*64), lambda a: a["corpus"].update(reportSha256="0"*64),
                         lambda a: a.update(contractFiles={})]
            for mutation in mutations:
                value = copy.deepcopy(assessment)
                mutation(value)
                with self.subTest(value=value), self.assertRaises(ValueError):
                    validate_assessment(value, hashes, hashes, root)
            for mutation in [lambda r: r["results"][1].update(id="a"), lambda r: r["results"][0].update(status="refused"),
                             lambda r: r.update(artifact={}), lambda r: r["corpus"].update(scope="bounded")]:
                value = copy.deepcopy(assessment)
                report = json.loads((root / "report").read_bytes())
                mutation(report)
                data = json.dumps(report).encode()
                (root / "changed").write_bytes(data)
                value["corpus"].update(reportPath="changed", reportSha256=hashlib.sha256(data).hexdigest())
                with self.assertRaises(ValueError):
                    validate_assessment(value, hashes, hashes, root)

    def test_invalid_preparation_has_no_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in updater.CONTRACT_FILES:
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"fixture\n")
            request = root / "request.json"
            request.write_text(json.dumps(dict(adoptedCandidate=dict(revision=updater.ALPHA_REVISION, files=dict.fromkeys(updater.ADOPTED_FILES, "0"*64)), assessment={})))
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with patch.object(updater, "ROOT", root), self.assertRaises((KeyError, ValueError)):
                updater.prepare_freeze(request)
            self.assertEqual(before, {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_staging_rollback_and_marker_order(self):
        for fail_at in range(1, 5):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "rtj/v1").mkdir(parents=True)
                (root / "a").write_bytes(b"old")
                outputs = {"a": b"new", "b": b"new", "c": b"new", "rtj/v1/freeze.json": b"synthetic marker"}
                original = os.replace
                calls = []
                def replace(src, dst):
                    calls.append(Path(dst).relative_to(root).as_posix())
                    if len(calls) == fail_at:
                        raise OSError("injected")
                    original(src, dst)
                with patch.object(updater, "ROOT", root), patch.object(updater.os, "replace", side_effect=replace), self.assertRaises(OSError):
                    updater.install_outputs(outputs)
                self.assertEqual((root / "a").read_bytes(), b"old")
                self.assertFalse(any((root / name).exists() for name in outputs if name != "a"))
                self.assertFalse((root / ".contract-transaction").exists())
                if fail_at == 4:
                    self.assertEqual(calls[3], "rtj/v1/freeze.json")

    def test_staging_failure_preserves_destination(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").write_bytes(b"old")
            original = Path.write_bytes
            def write(path, data):
                if "new" in path.parts:
                    raise OSError("injected staging failure")
                return original(path, data)
            with patch.object(updater, "ROOT", root), patch.object(Path, "write_bytes", write), self.assertRaises(OSError):
                updater.install_outputs({"a": b"new"})
            self.assertEqual((root / "a").read_bytes(), b"old")
            self.assertFalse((root / ".contract-transaction").exists())

    def test_rollback_failure_preserves_recovery_backups(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").write_bytes(b"old")
            original = os.replace
            count = 0
            def replace(src, dst):
                nonlocal count
                count += 1
                if count >= 2:
                    raise OSError("injected replacement and recovery failure")
                original(src, dst)
            with patch.object(updater, "ROOT", root), patch.object(updater.os, "replace", side_effect=replace), self.assertRaises(OSError):
                updater.install_outputs({"a": b"new", "b": b"new"})
            self.assertEqual((root / ".contract-transaction/old/a").read_bytes(), b"old")
            self.assertTrue((root / ".contract-transaction/outputs.json").is_file())

    def test_cleanup_failure_after_success_is_finished_not_interrupted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").write_bytes(b"old")
            original = updater.shutil.rmtree
            with patch.object(updater, "ROOT", root), patch.object(updater.shutil, "rmtree", side_effect=OSError("injected cleanup failure")):
                updater.install_outputs({"a": b"new"})  # installation succeeded: no exception
            self.assertEqual((root / "a").read_bytes(), b"new")
            self.assertTrue((root / ".contract-transaction/completed.json").is_file())
            with patch.object(updater, "ROOT", root):
                self.assertEqual(updater.transaction_state(), "finished")
                with patch.object(updater.shutil, "rmtree", side_effect=OSError("still locked")), self.assertRaisesRegex(ValueError, "no restore is needed"):
                    updater.require_no_transaction()
                updater.require_no_transaction()  # a later run removes the finished leftover
            self.assertFalse((root / ".contract-transaction").exists())
            self.assertIs(updater.shutil.rmtree, original)

    def test_cleanup_failure_after_rollback_is_finished(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").write_bytes(b"old")
            original = os.replace
            def replace(src, dst):
                if Path(dst).name == "b":
                    raise OSError("injected")
                original(src, dst)
            with patch.object(updater, "ROOT", root), patch.object(updater.os, "replace", side_effect=replace), \
                    patch.object(updater.shutil, "rmtree", side_effect=OSError("injected cleanup failure")), self.assertRaisesRegex(OSError, "injected$"):
                updater.install_outputs({"a": b"new", "b": b"new"})
            self.assertEqual((root / "a").read_bytes(), b"old")
            self.assertTrue((root / ".contract-transaction/rolled-back.json").is_file())
            with patch.object(updater, "ROOT", root):
                self.assertEqual(updater.transaction_state(), "finished")

    def test_unmarked_transaction_still_requires_recovery(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".contract-transaction/old").mkdir(parents=True)
            with patch.object(updater, "ROOT", root):
                self.assertEqual(updater.transaction_state(), "interrupted")
                with self.assertRaisesRegex(ValueError, "Interrupted contract transaction requires recovery"):
                    updater.require_no_transaction()
            self.assertTrue((root / ".contract-transaction/old").is_dir())

    def test_stale_transaction_refuses(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".contract-transaction").mkdir()
            with patch.object(updater, "ROOT", root), self.assertRaises(FileExistsError):
                updater.install_outputs({"a": b"new"})
            self.assertFalse((root / "a").exists())

    def test_optimized_verifier_rejects_drift(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            subprocess.run([sys.executable, str(SCRIPTS / "assemble-public.py"), "--out", str(site)], check=True, capture_output=True)
            target = site / "rtj/v1/runetree-schema.json"
            target.write_bytes(target.read_bytes() + b"\n")
            for flags, env in [(["-O"], os.environ.copy()), ([], dict(os.environ, PYTHONOPTIMIZE="1"))]:
                result = subprocess.run([sys.executable, *flags, str(SCRIPTS / "check-public.py"), "--site", str(site)], env=env, capture_output=True)
                self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
