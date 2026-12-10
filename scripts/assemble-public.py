"""Assemble only the approved RTJ public artifact files; does not deploy."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_FILES = ["index.html", "LICENSE", "rtj/v1/runetree-schema.json",
                "rtj/v1/rune-set-schema.json", "rtj/v1/SHA256SUMS", "rtj/v1/contract.json",
                "spec/rtj/v1/candidate.md", "spec/rtj/v1/conformance.md"]
PUBLIC_FILES += ["spec/rtj/v1/specification.md", "spec/rtj/v1/maintenance.md",
                 "rtj/v1/revision.json", "rtj/v1/CONTRACT_SHA256SUMS"]
if (Path(__file__).resolve().parents[1] / "rtj/v1/freeze.json").exists():
    PUBLIC_FILES += ["rtj/v1/freeze.json", "rtj/v1/FROZEN_SHA256SUMS"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    output = parser.parse_args().out.resolve()
    require(not output.exists(), 'Output must be a new directory')
    subprocess.run([sys.executable, str(ROOT / "scripts/check-public.py")], check=True)
    for name in PUBLIC_FILES:
        source, destination = ROOT / name, output / name
        require(not source.is_symlink(), name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    subprocess.run([sys.executable, str(ROOT / "scripts/check-public.py"), "--site", str(output)], check=True)
