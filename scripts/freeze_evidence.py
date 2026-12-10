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
    corpus = assessment.get("corpus", {})
    for obj, fields in [(artifact, ["name", "version", "path", "sha256"]),
                        (corpus, ["release", "manifestPath", "manifestSha256", "reportPath", "reportSha256", "profile", "environment"])]:
        require(isinstance(obj, dict), "Evidence identity must be an object")
        require(all(isinstance(obj.get(k), str) and obj[k].strip() for k in fields), "Incomplete evidence identity")
    require(digest(artifact["sha256"]) and digest(corpus["manifestSha256"]) and digest(corpus["reportSha256"]), "Invalid evidence digest")
    require(corpus.get("fullRun") is True and corpus.get("scope") == "full" and corpus.get("exclusionsCountAsPassed") is False, "Full, unexcluded assessment required")
    for key in ["baselineFailures", "exampleFailures", "auditFailures", "failed", "refused", "unsupported", "excluded", "unexecuted"]:
        require(type(corpus.get(key)) is int and corpus[key] == 0, "Nonzero or missing coverage counter: " + key)
    require(type(corpus.get("expected")) is int and corpus["expected"] > 0, "Positive expected count required")
    require(all(type(corpus.get(k)) is int and corpus[k] == corpus["expected"] for k in ["completed", "passed"]), "Incomplete assessment")
    if base is None:
        return  # Public records pin evidence; local evidence need not be hosted.
    def read(path, expected):
        target = Path(base) / path
        require(target.is_file() and not target.is_symlink(), "Missing or symlink evidence: " + path)
        data = target.read_bytes()
        require(hashlib.sha256(data).hexdigest() == expected, "Evidence hash mismatch: " + path)
        return data
    read(artifact["path"], artifact["sha256"])
    manifest = json.loads(read(corpus["manifestPath"], corpus["manifestSha256"]))
    report = json.loads(read(corpus["reportPath"], corpus["reportSha256"]))
    cases = manifest.get("cases")
    require(manifest.get("release") == corpus["release"] and isinstance(cases, list) and len(cases) == corpus["expected"], "Corpus inventory mismatch")
    require(all(isinstance(c, str) and c for c in cases) and len(set(cases)) == len(cases), "Invalid case identities")
    require(report.get("artifact") == artifact and report.get("contractFiles") == assessment["contractFiles"], "Report applicability mismatch")
    require(report.get("corpus") == {k: v for k, v in corpus.items() if k not in {"reportPath", "reportSha256"}}, "Report scope, environment or counters differ")
    results = report.get("results")
    require(isinstance(results, list) and len(results) == len(cases), "Incomplete case results")
    require(all(isinstance(r, dict) and r.get("status") == "passed" and isinstance(r.get("id"), str) for r in results), "Nonpassing case result")
    require(len({r["id"] for r in results}) == len(cases) and {r["id"] for r in results} == set(cases), "Case result inventory mismatch")
