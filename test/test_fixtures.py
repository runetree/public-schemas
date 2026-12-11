"""Synthetic fixture-inventory regressions. No RTJ case is parsed or executed."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("check_fixtures", Path(__file__).resolve().parents[1] / "scripts/check-fixtures.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FixtureInventoryTests(unittest.TestCase):
    def fixture(self, root):
        fixtures = root / MODULE.FIXTURES

        def put(base, name, content):
            target = base / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            return hashlib.sha256(content).hexdigest()
        put(root, "rtj/v1/revision.json", json.dumps({"revision": "synthetic"}).encode())
        put(root, "spec/rules.md", b"# Rules\n\ntext\n")
        put(root, "rtj/v1/schema.json", json.dumps({"required": ["a"]}).encode())
        example = put(fixtures, "examples/example.rtj", b"not valid RTJ; never executed")
        input_digest = put(fixtures, "fixtures/input.rtj", b"also not RTJ")
        cases = {"version": 1, "contractRevision": "synthetic",
                 "requirements": [{"id": "rules", "source": "spec/rules.md", "locator": "Rules", "statement": "s"},
                                  {"id": "shape", "source": "rtj/v1/schema.json", "locator": "/required", "statement": "s"}],
                 "cases": [{"id": "synthetic.accept", "requirement": "rules", "expected": "accept",
                            "input": {"path": "fixtures/input.rtj", "sha256": input_digest}},
                           {"id": "synthetic.shape", "requirement": "shape", "expected": "reject",
                            "input": {"path": "fixtures/input.rtj", "sha256": input_digest}}]}
        manifest = {"manifestVersion": 1, "id": "synthetic", "format": "RTJ", "formatVersion": 1,
                    "contractRevision": "synthetic", "cases": {"path": "cases.json", "count": 2},
                    "examples": [{"id": "example", "path": "examples/example.rtj", "sha256": example}],
                    "files": {"examples/example.rtj": example, "fixtures/input.rtj": input_digest}}

        def save():
            manifest["files"]["cases.json"] = put(fixtures, "cases.json", json.dumps(cases).encode())
            put(fixtures, "manifest.json", json.dumps(manifest).encode())
        save()
        return fixtures, manifest, cases, save

    def test_metadata_inspection_never_requires_valid_rtj(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            result = MODULE.inspect(root)
            self.assertTrue(result["passed"])
            self.assertFalse(result["casesExecuted"])
            self.assertEqual((result["cases"], result["examples"]), (2, 1))
            self.assertEqual(result["requirementSources"], ["rtj/v1/schema.json", "spec/rules.md"])

    def test_changed_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixtures, _, _, _ = self.fixture(root)
            (fixtures / "examples/example.rtj").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                MODULE.inspect(root)

    def test_unlisted_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixtures, _, _, _ = self.fixture(root)
            (fixtures / "examples/extra.rtj").write_bytes(b"unlisted")
            with self.assertRaisesRegex(ValueError, "Unlisted"):
                MODULE.inspect(root)

    def test_manifest_and_case_mutations_are_rejected(self):
        mutations = [
            (lambda m, c: m["examples"].append(dict(m["examples"][0])), "Duplicate example"),
            (lambda m, c: m["cases"].update(count=3), "Case count mismatch"),
            (lambda m, c: c["cases"][0].update(requirement="missing"), "Unknown requirement"),
            (lambda m, c: c["cases"].pop(), "Case count mismatch"),
            (lambda m, c: c["cases"][0]["input"].update(sha256="0" * 64), "Case fixture digest mismatch"),
        ]
        for mutation, message in mutations:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                _, manifest, cases, save = self.fixture(root)
                mutation(manifest, cases)
                save()
                with self.assertRaisesRegex(ValueError, message):
                    MODULE.inspect(root)

    def test_uncovered_requirements_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, manifest, cases, save = self.fixture(root)
            cases["cases"].pop()
            manifest["cases"]["count"] = 1
            save()
            with self.assertRaisesRegex(ValueError, "Requirements without cases: shape"):
                MODULE.inspect(root)

    def test_contract_revision_and_locators_follow_the_live_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            (root / "rtj/v1/revision.json").write_text(json.dumps({"revision": "other"}))
            with self.assertRaisesRegex(ValueError, "Fixtures target synthetic but the contract is other"):
                MODULE.inspect(root)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            (root / "rtj/v1/revision.json").write_text(json.dumps({"revision": "frozen-later"}))
            (root / "rtj/v1/freeze.json").write_text(json.dumps({"adoptedCandidate": {"revision": "synthetic"}}))
            self.assertEqual(MODULE.inspect(root)["contractRevision"], "frozen-later")
            (root / "rtj/v1/freeze.json").write_text(json.dumps({"adoptedCandidate": {"revision": "other"}}))
            with self.assertRaisesRegex(ValueError, "contract is frozen-later \\(adopting other\\)"):
                MODULE.inspect(root)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            (root / "spec/rules.md").write_text("# Renamed\n")
            with self.assertRaisesRegex(ValueError, "locator not found: Rules"):
                MODULE.inspect(root)

    def test_relative_paths_cannot_escape_or_use_windows_drives(self):
        with tempfile.TemporaryDirectory() as temporary:
            for value in ["../outside", "C:/outside", "folder\\file", "/absolute", "a/./b"]:
                with self.subTest(value=value), self.assertRaises(ValueError):
                    MODULE.contained(Path(temporary), value)

    def test_repository_fixtures(self):
        result = MODULE.inspect()
        self.assertEqual((result["cases"], result["examples"]), (323, 51))


if __name__ == "__main__":
    unittest.main()
