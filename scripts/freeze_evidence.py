"""Freeze evidence validation; files are read, never executed or repaired."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def validate_assessment(assessment, hashes, adopted, base=None):
    require(isinstance(assessment, dict), "Assessment must be an object")
    require(assessment.get("contractFiles") == {name: hashes[name] for name in adopted}, "Assessed contract bytes differ")
    require(isinstance(assessment.get("limitations"), list) and bool(assessment["limitations"])
            and all(isinstance(s, str) and s.strip() for s in assessment["limitations"]), "Explicit limitations required")
    artifact = assessment.get("artifact", {})
    run = assessment.get("run", {})
    for obj, fields in [(artifact, ["name", "version", "path", "sha256"]),
                        (run, ["fixtures", "checksPath", "checksSha256", "reportPath", "reportSha256", "profile", "environment"])]:
        require(isinstance(obj, dict), "Evidence identity must be an object")
        require(all(isinstance(obj.get(k), str) and obj[k].strip() for k in fields), "Incomplete evidence identity")
    require(digest(artifact["sha256"]) and digest(run["checksSha256"]) and digest(run["reportSha256"]), "Invalid evidence digest")
    require(run.get("fullRun") is True and run.get("scope") == "full" and run.get("exclusionsCountAsPassed") is False, "Full, unexcluded assessment required")
    for key in ["caseFailures", "exampleFailures", "auditFailures", "failed", "refused", "unsupported", "excluded", "unexecuted"]:
        require(type(run.get(key)) is int and run[key] == 0, "Nonzero or missing coverage counter: " + key)
    require(type(run.get("expected")) is int and run["expected"] > 0, "Positive expected count required")
    require(all(type(run.get(k)) is int and run[k] == run["expected"] for k in ["completed", "passed"]), "Incomplete assessment")
    if base is None:
        return  # Public records pin evidence; local evidence need not be hosted.
    def read(path, expected):
        target = Path(base) / path
        require(target.is_file() and not target.is_symlink(), "Missing or symlink evidence: " + path)
        data = target.read_bytes()
        require(hashlib.sha256(data).hexdigest() == expected, "Evidence hash mismatch: " + path)
        return data
    read(artifact["path"], artifact["sha256"])
    inventory = json.loads(read(run["checksPath"], run["checksSha256"]))
    report = json.loads(read(run["reportPath"], run["reportSha256"]))
    cases = inventory.get("checks")
    require(inventory.get("fixtures") == run["fixtures"] and isinstance(cases, list) and len(cases) == run["expected"], "Check inventory mismatch")
    require(all(isinstance(c, str) and c for c in cases) and len(set(cases)) == len(cases), "Invalid check identities")
    require(report.get("artifact") == artifact and report.get("contractFiles") == assessment["contractFiles"], "Report applicability mismatch")
    require(report.get("run") == {k: v for k, v in run.items() if k not in {"reportPath", "reportSha256"}}, "Report scope, environment or counters differ")
    results = report.get("results")
    require(isinstance(results, list) and len(results) == len(cases), "Incomplete check results")
    require(all(isinstance(r, dict) and r.get("status") == "passed" and isinstance(r.get("id"), str) for r in results), "Nonpassing check result")
    require(len({r["id"] for r in results}) == len(cases) and {r["id"] for r in results} == set(cases), "Check result inventory mismatch")
