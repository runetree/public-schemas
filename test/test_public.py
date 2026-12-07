"""Local verifier/assembly regressions only; never deploy or run a corpus."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PublicContractTests(unittest.TestCase):
    def run_check(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/check-public.py"), *map(str, args)],
                              capture_output=True, text=True)

    def assemble(self, output):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/assemble-public.py"), "--out", str(output)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_authority_and_current_core_mirror(self):
        result = self.run_check("--mirror", ROOT.parent / "runetree-ts/src/schema")
        # A package-only checkout need not contain an implementation repository.
        if not (ROOT.parent / "runetree-ts/src/schema").exists():
            result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_assembly_is_explicit_and_rejects_extra_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            self.assemble(site)
            self.assertEqual(len([p for p in site.rglob("*") if p.is_file()]), 12)
            (site / "unexpected.txt").write_text("not approved", encoding="utf-8")
            self.assertNotEqual(self.run_check("--site", site).returncode, 0)

    def test_spec_and_schema_tampering_are_rejected(self):
        for name in ["spec/rtj/v1/candidate.md", "rtj/v1/rune-set-schema.json"]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                site = Path(temporary) / "site"
                self.assemble(site)
                with (site / name).open("ab") as stream:
                    stream.write(b"\n")
                self.assertNotEqual(self.run_check("--site", site).returncode, 0)

    def test_manifest_rejects_downgrade_revision_and_extra_resources(self):
        for mutation in [lambda m: m.update(status="candidate"),
                         lambda m: m.update(revision="unreviewed-revision"),
                         lambda m: m["files"].update({"unapproved.json": "0" * 64})]:
            with tempfile.TemporaryDirectory() as temporary:
                site = Path(temporary) / "site"
                self.assemble(site)
                path = site / "rtj/v1/contract.json"
                manifest = json.loads(path.read_text(encoding="utf-8"))
                mutation(manifest)
                path.write_text(json.dumps(manifest), encoding="utf-8")
                self.assertNotEqual(self.run_check("--site", site).returncode, 0)

    def test_updater_refuses_frozen_and_missing_manifest_without_modifying_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            self.assemble(site)
            (site / "scripts").mkdir()
            shutil.copyfile(ROOT / "scripts/update-contract.py", site / "scripts/update-contract.py")
            before = (site / "rtj/v1/contract.json").read_bytes()
            for optimized in [False, True]:
                args = [sys.executable] + (["-O"] if optimized else []) + [str(site / "scripts/update-contract.py")]
                result = subprocess.run(args, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((site / "rtj/v1/contract.json").read_bytes(), before)
            (site / "rtj/v1/contract.json").unlink()
            result = subprocess.run([sys.executable, str(site / "scripts/update-contract.py")], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((site / "rtj/v1/contract.json").exists())

    def test_mirror_drift_fails_without_repair(self):
        with tempfile.TemporaryDirectory() as temporary:
            mirror = Path(temporary)
            for name in ["runetree-schema.json", "rune-set-schema.json", "SHA256SUMS"]:
                shutil.copyfile(ROOT / "rtj/v1" / name, mirror / name)
            changed = mirror / "rune-set-schema.json"
            changed.write_bytes(changed.read_bytes() + b"\n")
            before = changed.read_bytes()
            self.assertNotEqual(self.run_check("--mirror", mirror).returncode, 0)
            self.assertEqual(changed.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
