# RTJ v1 file contract

Revision: `rtj-v1-2026-12-07`.

Status: **frozen locally on 2026-12-07**. No Git tag, remote publication or package release is implied by this status.

## Adopted normative content

This release adopts the exact schema and semantic bytes reviewed and assessed as `rtj-v1-candidate-2026-12-07-phase2`. The [contract manifest](../../../rtj/v1/contract.json), [freeze record](../../../rtj/v1/freeze.json), and [frozen checksum inventory](../../../rtj/v1/FROZEN_SHA256SUMS) identify those bytes and the release documents.

The normative semantic rules are in [the adopted semantic specification](candidate.md). Its candidate heading, revision and preparation notes are retained verbatim as provenance; this release document supersedes only those lifecycle/status notes. No acceptance, interpretation, preservation, normalization or processing-profile rule was changed by adoption. Schema resources remain at the existing `/rtj/v1/` identities, and document instances gain no new format-version member.

The [assessment policy](conformance.md) is adopted with the same preservation of its original bytes and lifecycle notes. Schema validation establishes shape; the adopted semantics define additional requirements. Reader, writer, schema-only and editing capabilities remain distinct.

## Compatibility and scope

The v1 file contract is frozen independently of library package versions. The TypeScript API remains alpha. A package version or use of the schema IDs alone does not prove complete conformance.

The freeze record identifies the exact TypeScript artifact and scoped self-assessment: existing baseline cases mapped to the adopted candidate, public examples/actions, and focused artifact checks. Exclusions are not passes. These results do not establish independent-language exchange, real-browser qualification or every runtime/platform profile.

## Maintenance

Follow the [v1 maintenance policy](maintenance.md). Preserve frozen resource bytes and original evidence. Local checksums detect drift relative to the recorded inventory; they are not signatures or a substitute for a future immutable published tag. No publication action is authorized by running a verifier or assembler.
