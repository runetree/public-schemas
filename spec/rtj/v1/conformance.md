# RTJ v1 assessment policy

Assess the [current semantic contract](candidate.md) and schemas identified by the [manifest](../../../rtj/v1/contract.json). Separate static shape, semantic acceptance, schema-only mode, canonical writing, round trips and resource refusals. A shape verdict alone is not semantic conformance.

Record the contract revision/hashes, implementation artifact/version, case identities, processing profile and environment. Cover raw UTF-8/BOM and duplicate decoded members, Unicode, metadata, every type/constraint pairing, numeric boundaries under the unchanged Scale-to-Integer policy, references, inheritance, placement/counts, indexing, schema-only mode and canonical exports.

Preserve meaningful values and record/value-array order. Compare effective rules and canonical output rather than JSON whitespace, object-key order or numeric spelling. Runtime-generated metadata requires pinned clocks/identities for exact comparisons.

Report passed, failed, refused, unsupported, excluded and unexecuted cases separately. Exclusions and unexecuted checks do not count as passes. Classify failures as resource refusal, invalid representation, invalid semantics or unsupported capability as far as the implementation's language and error-handling model allow; record the classification method used. A coarser per-implementation classification is acceptable, but a processing-profile refusal must not be counted as malformed data. A qualification run against the fixtures requires deliberate separate invocation; integrity and manifest checks never execute cases. Current revision metadata states the actual assessment status and must not imply testing that has not been performed.
