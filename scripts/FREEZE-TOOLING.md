# Freeze tooling inputs and recovery

The current contract remains editable alpha and pending freeze. These tools do not execute cases, publish, or establish that a report is truthful. A future freeze needs separate authorization and genuine evidence for the selected artifact and exact contract bytes. A bounded report must not be relabeled as full coverage.

Freeze evidence is a neutral **qualification run**: every case in `conformance/fixtures/rtj/v1/cases.json`, plus load, export and reload of every example, run through `conformance/suite` and the implementation's adapter (see `conformance/suite/ADAPTER.md`). Implementation-specific regression runs are not freeze gates; in particular, the runetree-ts editing matrix is TypeScript editor regression evidence, not part of this evidence.

`update-contract.py --freeze INPUT` validates inputs, constructs every output in memory, and verifies the proposed public artifact in a temporary directory before installing records. All validation uses runtime checks that remain active with Python optimization. The public verifier checks the pinned evidence structure without requiring private evidence files to be hosted.

The request has `frozenOn` (canonical YYYY-MM-DD), `adoptedCandidate` (`revision` and an exact path-to-SHA256 `files` map), and `assessment`. Adoption digests must equal the assessed current schema/rule/policy digests. The proposed specification and schema comments must already describe the target frozen revision; tooling will not silently rewrite lifecycle prose.

The assessment requires:

- `contractFiles`: the exact adopted path-to-SHA256 map.
- `limitations`: a nonempty list of explicit nonempty strings, including unqualified environments.
- `artifact`: nonempty `name`, `version`, `path`, and lowercase `sha256` for the exact archive assessed.
- `run`: nonempty `fixtures` (the fixture set's manifest `id`), `checksPath`, `checksSha256`, `reportPath`, `reportSha256`, `profile`, and `environment`; `scope: "full"`, `fullRun: true`, and `exclusionsCountAsPassed: false`.
- Run counters: positive integer `expected`, with `completed` and `passed` equal to it. `caseFailures`, `exampleFailures`, `auditFailures`, `failed`, `refused`, `unsupported`, `excluded`, and `unexecuted` must be integer zero. Boolean counters are rejected.

Evidence paths resolve relative to INPUT. All three evidence files are read and their hashes verified; none is executed or changed. The checks file (`checksPath`) is JSON with the same `fixtures` and a nonempty `checks` array of unique check-ID strings, one for each executed case and example check. The report JSON has the identical `artifact`, `contractFiles`, and `run` (omitting only `reportPath` and `reportSha256` to avoid a self-hash cycle). Its `results` array must cover each check ID exactly once with `{ "id": "case-id", "status": "passed" }`. Existing report formats need an explicit, reviewable evidence adapter if they differ; this schema does not make existing bounded evidence sufficient.

Installation stages all bytes and original backups under `.contract-transaction` on the same filesystem. Replacements use `os.replace`; `freeze.json` is installed last. Ordinary write/replacement errors roll back completed replacements. A rollback failure preserves the transaction directory. Once the outcome is final, the tool writes `completed.json` (installation finished) or `rolled-back.json` (originals restored) inside the directory before removing it. If only that cleanup fails, the tool warns instead of failing, the directory is a finished leftover rather than an interruption, and the next run of the updater removes it; `check-public.py` does not treat it as an interruption. This is recoverable multi-file installation, not a claim of crash-atomic or power-loss-durable filesystem transactions. Read-only verification and updater CLI operations refuse a surviving transaction directory.

A directory without either marker is an interruption. After an interruption, stop writers and preserve a copy of the authority and transaction directory for diagnosis. Never apply the restore steps below to a directory marked `completed.json`: that would roll back a finished installation. If `outputs.json` exists, its entries enumerate affected destinations: restore each available `old/<path>` backup to its destination; remove destinations whose listed path has no old backup. If `outputs.json` is absent, installation had not begun and destination bytes were untouched. Only after restoring the original set should an operator remove `.contract-transaction`, run the offline integrity verifier, and decide whether to retry. Never merely delete a freeze marker or discard the transaction lock to force a retry. Recovery is deliberately manual; the tool does not guess that an interrupted freeze succeeded.

Focused tests use synthetic evidence and failed preparation/transaction fixtures. They neither run fixture cases nor complete a freeze.
