# RTJ v1 maintenance policy

The current [RTJ v1 file contract](specification.md) is the editable local alpha `rtj-v1-2026-12-10`, pending freeze independently of implementation APIs and packaging. Its resource inventory is recorded in the contract manifest, revision record and CONTRACT_SHA256SUMS. There is no current freeze record or frozen inventory. Earlier prepared December 9 freeze wording does not establish a freeze or qualify an implementation.

## Before the next freeze

Coordinate schema, implementation, fixture and documentation corrections while alpha. Until the freeze there is one fixture set, `conformance/fixtures/rtj/v1/`. It targets the active revision, names the contract by revision instead of carrying a copy, and is corrected in place; earlier fixture sets are not kept. Refresh the active schema/contract inventories explicitly and verify package mirrors; a checksum refresh is not an assessment. Preserve archives and reports with their original identities and hashes. Do not relabel an older or bounded assessment as qualification of new working-tree bytes.

The next freeze remains a separate decision after alignment and final artifact assessment. Freeze evidence is a neutral qualification run: every fixture case, plus load, export and reload of every example, through the conformance suite and an implementation's adapter. Implementation-specific regression runs, such as the runetree-ts editing matrix, are not freeze gates. Record exact archive, fixture manifest hash, contract hashes, executed coverage, environment and limitations. Freeze-tool validation and interruption-recovery concerns must be resolved before relying on the tooling. No qualification run, freeze, commit or publication follows automatically from an integrity check.

## After a future freeze

Do not rewrite frozen schemas, adopted semantic prose, assessment policy, release documents, the freeze record or their recorded inventories in place. Preserve their revision identities and hashes. The freeze record pins the hash of the fixture manifest its assessment used; versioned fixture snapshots start there, and later fixture changes form a new identified fixture set instead of editing that one. The freeze process records a frozen inventory; `scripts/update-contract.py` refuses to rewrite a recorded frozen contract. Do not change a historical result's artifact or contract applicability.

Implementation fixes may restore compliance with the existing v1 requirements without changing those requirements. Application RuneSets retain their independent domain revisions. Processing limits remain declared implementation profiles; refusal outside a profile must not be relabeled as malformed RTJ.

## Errata and later revisions

Publish editorial errata separately with dated identity and precise references to the original text. An erratum must not change accepted documents, their interpretation or normalized preservation requirements. Keep original bytes available; a later editorial rendering must identify the frozen source and document its changes.

Changes to acceptance, interpretation, stored representations, field vocabulary or required normalization are format changes. Incompatible changes require a new format version and corresponding schema namespace. An addition that makes an older conforming reader reject newly valid documents is not silently added under the frozen v1 identity.

If an ambiguity affects observable behavior, record it openly as a contract issue and decide the versioning consequence; do not hide the decision in implementation code or a checksum refresh. New assessments identify exact artifacts, contract hashes, case sets, environments and limitations.

## Publication boundary

A local freeze is not remote publication. Git tags, GitHub pushes, hosting deployment and npm publishing remain separate explicit actions. The verification and assembly tools do not perform them. Checksums establish byte consistency against the checked inventory, not publisher authentication or certification.
