# RTJ v1 maintenance policy

The [RTJ v1 file contract](specification.md) is frozen independently of implementation APIs and packaging. Its exact resource inventory is recorded in the contract manifest and FROZEN_SHA256SUMS.

## Frozen content

Do not rewrite frozen schemas, adopted semantic prose, assessment policy, release documents, the freeze record or their recorded inventories in place. Preserve their revision identities and hashes. Do not change a historical result's artifact or contract applicability.

Implementation fixes may restore compliance with the existing v1 requirements without changing those requirements. Application RuneSets retain their independent domain revisions. Processing limits remain declared implementation profiles; refusal outside a profile must not be relabeled as malformed RTJ.

## Errata and later revisions

Publish editorial errata separately with dated identity and precise references to the original text. An erratum must not change accepted documents, their interpretation or normalized preservation requirements. Keep original bytes available; a later editorial rendering must identify the frozen source and document its changes.

Changes to acceptance, interpretation, stored representations, field vocabulary or required normalization are format changes. Incompatible changes require a new format version and corresponding schema namespace. An addition that makes an older conforming reader reject newly valid documents is not silently added under the frozen v1 identity.

If an ambiguity affects observable behavior, record it openly as a contract issue and decide the versioning consequence; do not hide the decision in implementation code or a checksum refresh. New assessments identify exact artifacts, contract hashes, case sets, environments and limitations.

## Publication boundary

A local freeze is not remote publication. Git tags, GitHub pushes, hosting deployment and npm publishing remain separate explicit actions. The verification and assembly tools do not perform them. Checksums establish byte consistency against the checked inventory, not publisher authentication or certification.
