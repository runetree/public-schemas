# RTJ v1 file contract

Revision: `rtj-v1-2026-12-10`.

Status: **editable local alpha; pending freeze**. The [contract manifest](../../../rtj/v1/contract.json) and [revision record](../../../rtj/v1/revision.json) identify the current bytes and assessment status. No current freeze record or frozen checksum inventory exists. The prepared `rtj-v1-2026-12-09` freeze claims were premature and have been reconciled to this pending state.

## Normative content

The normative acceptance, interpretation, preservation, normalization and processing-profile rules are in [the semantic specification](candidate.md). The [assessment policy](conformance.md) describes the evidence needed for conformance claims. Schema validation establishes shape and declaration vocabulary; references, inheritance, placement, counts, field values and cross-keyword contradictions additionally require semantic validation. Reader, writer, schema-only and editing capabilities remain distinct.

The two current schemas use the existing `/rtj/v1/` resource identities. Their `$comment` text identifies this editable alpha and pending freeze. The revision introduces no document format-version member and leaves the adopted binary64 Scale-to-Integer multipleOf policy unchanged. Current hashes are in the manifest, [schema inventory](../../../rtj/v1/SHA256SUMS) and [contract inventory](../../../rtj/v1/CONTRACT_SHA256SUMS).

## Changes from `rtj-v1-2026-12-08`

The editable alpha `rtj-v1-2026-12-08` was revised as `rtj-v1-2026-12-10`, because some of these changes alter acceptance and assessments must not attribute the new bytes to the earlier revision. Because `rtj-v1-2026-12-08` was itself revised in place, this list compares against the exact `rtj-v1-2026-12-08` semantic text that preceded these revisions: `candidate.md` SHA-256 `08c8a9524055a40813e4876d449c9697d8afea49d790c65b8bd7a042231d540a`, with schemas `rune-set-schema.json` `66f61ccc8ead1af3746e550ed68c743c564ecdc2bf9812c1cd664516344627aa` and `runetree-schema.json` `41997b3c31cb7949da7292b34fd4e1f63d6c225c117fc90202f0aa518072de3e`. (The 12-08 inventory last recorded `candidate.md` as `e4cc046e…`; the text had changed in place without an inventory refresh.)

Acceptance changes. Some documents and definitions accepted under `rtj-v1-2026-12-08` are rejected:

- User fields of type `rune` and `stave` take no `constraint`; any keyword on them is invalid, in the schema and semantically. The stave length-bound contradiction rule is removed because it can no longer apply.
- Every stored record of a rune with `dataInfo: true` must carry `rtInfo`. Readers reject a record without it and never generate, repair or replace stored record metadata.
- The schemas now enforce the actual-record name exclusions (`__proto__`, `constructor`, `prototype`, `$id`, `rtIdx`, `rtRootBase`) on record metadata `name` directly. The semantic rule is unchanged.

Clarifications that do not change acceptance:

- A rune's `fields` may list 0 or 1 once; readers ignore them and writers never emit them. Repeating any reference, including 0 or 1, remains a duplicate reference.
- Numeric declaration contradictions are evaluated over finite binary64 values, so an interval with distinct endpoints but no representable value inside is empty.
- Concrete `rtIdx0`-style staves carry sequence meaning only under indexed parents.
- Failure classification in assessment reports is best available per implementation; a resource refusal must still never be reported as malformed input.
- The contract now names the all-zero UUID explicitly and lists the permitted JSON value kinds. The `uuid` field type still accepts the all-zero UUID; stored metadata still rejects it.

New editor rules (they apply to the editor capability, not to readers):

- Record metadata in editors: absent or all-zero `rtInfo` on create yields new metadata; on update, the same identity advances only `modified`, a different identity replaces the identity and `created`, and the all-zero identity yields new metadata. A supplied `modified` is never stored. Metadata for runes without `dataInfo` is validated and discarded.
- An all-zero document or RuneSet identity in editor or construction input means "assign a new identity"; readers still reject it.
- Re-indexing under indexed parents is required and changes only a shifted record's stave and metadata `name`; its `modified` is unchanged. Renaming a record is an update of that record.
- An `rtIdxN` append under an indexed parent must not carry `rtInfo`.

## Changes from `rtj-v1-2026-12-07`

The earlier freeze `rtj-v1-2026-12-07` was reopened as the editable alpha `rtj-v1-2026-12-08`. That revision removed legacy field and entity name restrictions; rejects unusable declarations, invalid enum alternatives, empty `constraint` objects and bounded integer, encoding and unique-domain contradictions; tightened stave, key and uniqId patterns; accepts positive safe-integer RuneSet revisions; and defines canonical public output and every default. Some documents accepted under `rtj-v1-2026-12-07` are rejected by this revision.

## Assessment and scope

The current revision is **not assessed for a new freeze**. Focused working-tree checks and existing bounded regression reports apply only to their identified inputs and scope. They do not establish full artifact qualification, independent-language exchange, real-browser qualification or every runtime/platform profile. Exclusions and unexecuted checks are not passes. A package version or schema ID alone does not prove conformance or a format freeze.

Preserve historical artifacts and reports with their original hashes and applicability. Earlier fixture releases, some carrying the prepared December 9 freeze wording, were removed before the freeze; reports that named them keep their recorded hashes as history and do not change the active alpha manifest's status. A later assessment must identify the exact implementation archive, fixture manifest, contract hashes, environment, coverage and limitations. Qualification runs and a future freeze require separate explicit instructions.

## Maintenance

Follow the [v1 maintenance policy](maintenance.md). While this revision is alpha, coordinated corrections may update the current resources and inventories without implying qualification. After a future freeze, preserve its original bytes and evidence and follow the frozen maintenance/versioning process. Local checksums detect drift; they are not signatures. Verifying or assembling resources performs no Git commit/tag/push, remote publication or package release.
