"""Local verifier/assembly regressions only; never deploy or execute fixture cases."""
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FROZEN = (ROOT / "rtj/v1/freeze.json").exists()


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

    @unittest.skipIf(FROZEN, "only an editable alpha contract")
    def test_pending_lifecycle_and_landing_links_are_truthful(self):
        manifest = json.loads((ROOT / "rtj/v1/contract.json").read_text(encoding="utf-8"))
        record = json.loads((ROOT / "rtj/v1/revision.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], record["status"]), ("alpha", "local-alpha"))
        self.assertEqual(record["assessment"]["status"], "not-assessed")
        self.assertNotIn("freezeRecord", manifest)
        self.assertNotIn("frozenOn", manifest)
        self.assertFalse((ROOT / "rtj/v1/FROZEN_SHA256SUMS").exists())
        for name in ["README.md", "index.html", "spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md"]:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(manifest["revision"], text, name)
            self.assertIn("pending freeze", text.lower(), name)
            self.assertNotRegex(text, r"\]\([^)]*(?:freeze\.json|FROZEN_SHA256SUMS)\)")
        landing = (ROOT / "index.html").read_text(encoding="utf-8")
        for link in re.findall(r'href="([^"]+)"', landing):
            if "://" not in link:
                self.assertTrue((ROOT / link).is_file(), link)
        core = ROOT.parent / "runetree-ts"
        if core.exists():
            for name in ["AGENTS.md", "README.md", "docs/trees/rtj-format.md", "docs/reference/compatibility.md"]:
                text = (core / name).read_text(encoding="utf-8")
                self.assertIn(manifest["revision"], text, name)
                self.assertIn("pending freeze", text.lower(), name)
                self.assertNotIn("rtj-working-draft-2026-12-05-uuid-v7", text, name)
                self.assertNotIn("rtj-v1-2026-12-09", text, name)
                self.assertNotIn("/rtj/v1/freeze.json)", text, name)

    def test_assembly_is_explicit_and_rejects_extra_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            self.assemble(site)
            self.assertEqual(len([p for p in site.rglob("*") if p.is_file()]), 14 if FROZEN else 12)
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

    def test_manifest_rejects_wrong_status_revision_and_extra_resources(self):
        for mutation in [lambda m: m.update(status="alpha" if FROZEN else "frozen"),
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

    @unittest.skipUnless(FROZEN, "only a frozen contract")
    def test_updater_never_rewrites_a_frozen_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            self.assemble(site)
            (site / "scripts").mkdir()
            shutil.copyfile(ROOT / "scripts/freeze_evidence.py", site / "scripts/freeze_evidence.py")
            shutil.copyfile(ROOT / "scripts/update-contract.py", site / "scripts/update-contract.py")
            before = {p: p.read_bytes() for p in (site / "rtj/v1").iterdir()}
            for args in [[], ["--freeze", str(site / "rtj/v1/freeze.json")]]:
                result = subprocess.run([sys.executable, str(site / "scripts/update-contract.py"), *args], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
            self.assertEqual({p: p.read_bytes() for p in (site / "rtj/v1").iterdir()}, before)

    @unittest.skipIf(FROZEN, "only an editable alpha contract")
    def test_updater_refreshes_only_an_existing_alpha_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary) / "site"
            self.assemble(site)
            (site / "scripts").mkdir()
            shutil.copyfile(ROOT / "scripts/freeze_evidence.py", site / "scripts/freeze_evidence.py")
            shutil.copyfile(ROOT / "scripts/update-contract.py", site / "scripts/update-contract.py")
            updater = [sys.executable, str(site / "scripts/update-contract.py")]
            self.assertEqual(subprocess.run([*updater, "--updated-on", "2026-12-09"], capture_output=True).returncode, 0)
            revision = json.loads((site / "rtj/v1/revision.json").read_text(encoding="utf-8"))
            self.assertEqual(revision["updatedOn"], "2026-12-09")
            (site / "scripts/update-contract.py").unlink()
            shutil.rmtree(site / "scripts")
            self.assertEqual(self.run_check("--site", site).returncode, 0)
            (site / "scripts").mkdir()
            shutil.copyfile(ROOT / "scripts/freeze_evidence.py", site / "scripts/freeze_evidence.py")
            shutil.copyfile(ROOT / "scripts/update-contract.py", site / "scripts/update-contract.py")
            target = site / "rtj/v1/contract.json"
            manifest = json.loads(target.read_text(encoding="utf-8"))
            manifest["status"] = "frozen"
            target.write_text(json.dumps(manifest), encoding="utf-8")
            before = target.read_bytes()
            for command in [updater, [sys.executable, "-O", *updater[1:]]]:
                self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
                self.assertEqual(target.read_bytes(), before)
            target.unlink()
            self.assertNotEqual(subprocess.run(updater, capture_output=True).returncode, 0)
            self.assertFalse(target.exists())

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

    @unittest.skipIf(FROZEN, "only an editable alpha contract")
    def test_alpha_hash_refresh_does_not_legitimize_frozen_lifecycle_claims(self):
        for name in ["rtj/v1/runetree-schema.json", "spec/rtj/v1/specification.md"]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                site = Path(temporary) / "site"
                self.assemble(site)
                target = site / name
                text = target.read_text(encoding="utf-8")
                if name.endswith(".json"):
                    value = json.loads(text)
                    value["$comment"] = "Frozen RTJ v1 contract rtj-v1-2026-12-09."
                    target.write_text(json.dumps(value) + "\n", encoding="utf-8", newline="\n")
                else:
                    target.write_text(text.replace("Status: **editable local alpha; pending freeze**.",
                                                   "Status: **frozen**."), encoding="utf-8", newline="\n")
                scripts = site / "scripts"
                scripts.mkdir()
                updater = scripts / "update-contract.py"
                shutil.copyfile(ROOT / "scripts/freeze_evidence.py", site / "scripts/freeze_evidence.py")
                shutil.copyfile(ROOT / "scripts/update-contract.py", updater)
                refreshed = subprocess.run([sys.executable, str(updater)], capture_output=True, text=True)
                self.assertEqual(refreshed.returncode, 0, refreshed.stdout + refreshed.stderr)
                updater.unlink()
                shutil.rmtree(scripts)
                rejected = self.run_check("--site", site)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertIn("lifecycle" if name.endswith(".json") else "pending freeze", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
