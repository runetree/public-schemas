# RTJ v1 maintenance policy

The [RTJ v1 file contract](specification.md) is frozen as `rtj-v1-2026-12-12`, adopting the alpha candidate `rtj-v1-2026-12-10`, independently of implementation APIs and packaging. Its resource inventory is recorded in the contract manifest, revision record, CONTRACT_SHA256SUMS, the frozen inventory FROZEN_SHA256SUMS and the freeze record. Earlier prepared December 9 freeze wording did not establish a freeze or qualify an implementation.

## Frozen bytes

Do not rewrite frozen schemas, adopted semantic prose, assessment policy, release documents, the freeze record or their recorded inventories in place. Preserve their revision identities and hashes. `scripts/update-contract.py` refuses to rewrite a recorded frozen contract. Do not change a historical result's artifact or contract applicability. Preserve archives and reports with their original identities and hashes, and do not relabel an older or bounded assessment as qualification of other bytes.

The freeze is assessed by a neutral qualification run: every fixture case, plus load, export and reload of every example, through the conformance suite and an implementation's adapter, against one exact archive. Implementation-specific regression runs, such as the runetree-ts editing matrix, are not freeze evidence. The freeze record pins the archive, fixture manifest hash, contract hashes, executed coverage, environment and limitations. No qualification run, commit or publication follows automatically from an integrity check.

## Fixtures

The freeze record pins the hash of the fixture manifest its assessment used; versioned fixture snapshots start there. The fixtures name the adopted candidate revision `rtj-v1-2026-12-10`, which fixture readers accept for the frozen contract. Later fixture changes produce a new manifest hash and so a new identified fixture set; they never change the frozen contract, and every assessment names the manifest hash it used.

Implementation fixes may restore compliance with the existing v1 requirements without changing those requirements. Application RuneSets retain their independent domain revisions. Processing limits remain declared implementation profiles; refusal outside a profile must not be relabeled as malformed RTJ.

## Errata and later revisions

Publish editorial errata separately with dated identity and precise references to the original text. An erratum must not change accepted documents, their interpretation or normalized preservation requirements. Keep original bytes available; a later editorial rendering must identify the frozen source and document its changes.

Changes to acceptance, interpretation, stored representations, field vocabulary or required normalization are format changes. Incompatible changes require a new format version and corresponding schema namespace. An addition that makes an older conforming reader reject newly valid documents is not silently added under the frozen v1 identity.

If an ambiguity affects observable behavior, record it openly as a contract issue and decide the versioning consequence; do not hide the decision in implementation code or a checksum refresh. New assessments identify exact artifacts, contract hashes, case sets, environments and limitations.

## Publication boundary

A local freeze is not remote publication. Git tags, GitHub pushes, hosting deployment and npm publishing remain separate explicit actions. The verification and assembly tools do not perform them. Checksums establish byte consistency against the checked inventory, not publisher authentication or certification.
