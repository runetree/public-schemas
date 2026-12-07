# RTJ v1 semantic contract candidate

Revision: `rtj-v1-candidate-2026-12-07-phase2`.

This candidate consolidates the agreed Phase 2 semantics from revision `rtj-working-draft-2026-12-05-uuid-v7` and the adopted numeric and RTJ BOM policies. This repository is the authoritative editable source for the RTJ schemas and this semantic candidate. It is not a frozen release. The canonical resource IDs remain unchanged; artifact assessment and the freeze declaration are separate steps.

## Contract layers

An RTJ document carries its RuneSet and records in UTF-8 JSON. JSON Schemas define representation shape and declaration vocabulary. This document adds semantic acceptance, preservation and normalized-output rules. A JSON Schema verdict alone does not establish semantic RTJ validity.

Format version, semantic revision, schema resource identity, implementation package version and application `runeSet.version` are separate identities. The TypeScript API can change independently of the v1 file contract. No `formatVersion` instance property is introduced.

## Raw representation and identities

The document envelope contains exactly `$id`, `rtInfo`, `runeSet`, `data`, and optional `lang`. The RuneSet contains `$id`, `rtInfo`, `fields`, `runes`, and optional `version` and `lang`. Required envelope members must be present, including explicit empty arrays. Readers resolve schema resources locally; network retrieval is not required.

Canonical identifiers are:

- Document: `https://schemas.runetree.dev/rtj/v1/runetree-schema.json`
- Embedded or standalone RuneSet: `https://schemas.runetree.dev/rtj/v1/rune-set-schema.json`

Reject missing, old, unknown and mixed schema identities. Alias conversion is outside the contract.

Readers accept zero or one UTF-8 BOM at byte offset zero, or one initial U+FEFF in already-decoded text. Reject repeated BOMs and BOMs after whitespace. Preserve U+FEFF within strings. Writers emit no leading BOM. Reject malformed UTF-8, invalid JSON grammar, duplicate decoded object member names and unpaired surrogates. Duplicate detection includes equivalent escaped member spellings.

Stored values do not include `null`. Field values are supported primitives, fixed vectors, or shallow homogeneous primitive collections. Arbitrary nested field objects are not supported; hierarchy uses `branches`. Unknown envelope/definition members and undeclared record fields are invalid. Array order matters for roots, branches, vectors and stored field arrays.

## Metadata

Each `rtInfo` contains exactly `name`, `uniqId`, `created` and `modified`.

| Role | Name | Identity |
| --- | --- | --- |
| Document | Nonempty well-formed Unicode display label; no extension or filesystem-name requirement | Non-nil hyphenated UUIDv4 with RFC variant bits |
| RuneSet | ASCII identifier of 4–64 characters, subject to the key restrictions below | Non-nil hyphenated UUIDv4 with RFC variant bits |
| Record | Equal to its stave, including the 2–64-character identifier rule | Non-nil canonical 22-character unpadded Base64url encoding of UUIDv4 bits with RFC variant bits |

Hyphenated UUID case is accepted and preserved. Compact identity encoding requires zero unused tail bits and the same decoded version/variant restrictions. It is not an arbitrary 128-bit token. Nil identities are not portable stored metadata; runtime placeholder initialization is a separate API convenience.

Both timestamps are integer Unix milliseconds in the inclusive range −8,640,000,000,000,000 through +8,640,000,000,000,000, matching `timestamp-ms`. Preserve valid supplied values, including negative times, zero and `modified < created`. There is no project-creation-date cutoff.

Record metadata policy is determined locally by its rune's `dataInfo`, which defaults to false:

- False or omitted: validate supplied metadata, then discard it from normalized records and exports.
- True: preserve valid supplied metadata. Missing optional metadata remains valid.

An editable runtime may generate omitted tracked-record metadata. Such generation is not required of every reader. Generated metadata must itself be valid, and later loads preserve it when supplied. Independent implementations are not required to generate identical clocks or random identities. Malformed supplied metadata must never be repaired or ignored merely because tracking is disabled. Document and RuneSet metadata do not follow the record discard rule.

## Keys names and language

Rune names, field keys and staves are 2–64 ASCII characters. The first character is a letter, `_` or `$`; later characters may also include digits and `-`, but the last character cannot be `-`. `__proto__`, `constructor` and `prototype` are reserved. System record/definition names additionally reserve `$id`, `rtIdx`, `rtRootBase`, `stave`, `rune`, `branches` and `rtInfo` where those names conflict with their structural roles. Field members `fields` and `entity` are also excluded by the portable record-field policy. RuneSet names retain the 4-character minimum.

Primitive object-collection member names are well-formed Unicode, not staves; they need not match the identifier grammar. Prototype-sensitive names and `toJSON` are excluded from stored object members. These restrictions apply independently of JSON object member ordering.

Language metadata accepts the pinned schema's bounded language-tag grammar, up to 64 characters, or an empty string. Grandfathered tags are excluded and no registry lookup is required. Empty or missing language resolves to `en`. Canonical casing uses lowercase language/extension subtags, title-case script and uppercase region. Export may omit default RuneSet language; the TypeScript document exporter emits its effective language. Other string fields retain exact code points and normalization form. String length constraints count Unicode code points; processing budgets may count UTF-16 code units separately.

## Definitions and graph rules

User rune IDs are contiguous from 1 through the number of declared runes, at most 63. User field IDs are contiguous from 2 through one more than the number of user fields, at most 126 fields. Rune ID 0 is the implicit root; field IDs 0 and 1 are the implicit `rune` and `stave` members. They are not extra user slots. Reject duplicate identities, duplicate direct references, missing targets, illegal root references and ID gaps. Unsorted valid definitions and reference arrays are accepted.

Each rune declares its own structural options. Omitted values mean `minCount: 0`, `maxCount: 0` (unlimited), and `childKeys: "named"`. Counts are uint32 integers; nonzero maximum must be at least minimum. Count actual child rune IDs separately under every eligible parent, including root membership. Derived rune instances do not satisfy a base rune's count. Required descendants do not create optional ancestors.

Both parent and child permissions must permit a placement. `childKeys` governs the rune's direct children, not its own stave. Root collections remain named. Indexed parents declare one or more child types; all direct children share one contiguous sequence `rtIdx0`, `rtIdx1`, and so on regardless of type. Portable files contain concrete keys. `rtIdxN` is only a live append convenience under indexed parents; under named parents it remains an ordinary literal stave.

Structural options are not inherited. Fields and props are inherited. Reject inheritance cycles and repeated ancestry, including acyclic diamonds sharing an ancestor. Maximum direct bases and inheritance depth are both 8. Resolve direct base property maps in ascending base-ID order; later bases override earlier collisions, then the rune's own props override inherited values. Input `extendIds` ordering does not select precedence. Inherited field references form a union of the shared field definitions; there is no field-definition override by input base order.

Reject mandatory-child expansion cycles, even in unused definitions; optional terminating recursion remains valid. An indexed container may be empty only when every permitted child minimum allows it. There are no tuple rules, alternating-type rules or combined child-type counts.

The eight common presets are combinations of optional/required, unlimited/single and named/indexed. They are documentation and builder conveniences, not serialized rule names. The preset matrix is: Rune (0, 0, named), Required Rune (1, 0, named), Single Rune (0, 1, named), Required Single Rune (1, 1, named), List Rune (0, 0, indexed), Required List Rune (1, 0, indexed), Single List Rune (0, 1, indexed), Required Single List Rune (1, 1, indexed), with tuple order (minCount, maxCount, childKeys).

## Field types

The vocabulary has 24 general-purpose types and two system-oriented types. Applications may use all 26 on user fields. The type of a user field does not perform reference lookup. A record's actual `rune` and `stave` members additionally obey graph, placement, uniqueness and indexing rules.

| Type | Stored value |
| --- | --- |
| `bool` | Boolean |
| `numb` | Finite binary64 number |
| `int32` | Integer from −2,147,483,648 through 2,147,483,647 |
| `uint32` | Integer from 0 through 4,294,967,295 |
| `safe-int` | Integer from −9,007,199,254,740,991 through 9,007,199,254,740,991 |
| `enum-int` | Finite integer selected from a required nonempty integer `enum` |
| `timestamp-ms` | Integer in the metadata timestamp range above |
| `str` | Well-formed Unicode string |
| `date` | Ten ASCII characters `YYYY-MM-DD`, years 0001–9999, valid proleptic Gregorian day/leap year |
| `uuid` | Hyphenated RFC-variant UUIDv4 or nil; preserve accepted case |
| `uuid-v7` | Hyphenated UUIDv7 with RFC variant, exactly 36 ASCII characters; preserve accepted case |
| `hex` | Even-length ASCII hexadecimal string, including empty |
| `base64url` | Unpadded URL-safe encoding, zero unused tail bits, length not congruent to 1 modulo 4; includes empty |
| `vec2`, `vec3`, `vec4` | Ordered arrays of exactly 2, 3 or 4 finite binary64 components |
| `ary-bool`, `ary-num`, `ary-safe-int`, `ary-str` | Arrays whose members satisfy the named primitive representation |
| `obj-bool`, `obj-num`, `obj-safe-int`, `obj-str` | Objects whose values satisfy the named primitive representation |
| `rune` | Finite integer; on user fields this is not restricted to 1–63 and does not resolve a reference |
| `stave` | String satisfying the key grammar; on user fields it need not identify a record |

UUIDv7 validation checks version/variant representation only. It does not check clock plausibility, uniqueness or referential meaning. Nil, max, compact forms, other versions/variants, braces, URN prefixes, whitespace and non-string values are invalid for `uuid-v7`.

Raw fields default to `required: false`. Missing optional fields are distinct from present values such as empty string, false, zero or empty collection. A present required or optional value must satisfy the same type and constraint checks. Builders may choose stricter defaults, but those defaults become explicit declarations in files.

## Constraint declaration and evaluation

Unknown keywords and keywords incompatible with the field type are invalid, including on optional and unused declarations. An absent constraint and `{}` have the same validation effect. The full supported keyword matrix is:

| Keyword group | Allowed types | Meaning |
| --- | --- | --- |
| `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf` | Numeric types, including user `rune` | Apply to the rounded numeric scalar |
| `minLength`, `maxLength` | String types, including user `stave` | Count code points |
| `minItems`, `maxItems`, `uniqueItems` | Primitive array types | Count members; optional member uniqueness |
| `minProperties`, `maxProperties` | Primitive object-collection types | Count properties |
| `enum` | Scalar types and numeric/string primitive collections | Scalar equality or membership of every collection member |
| `const` | Scalar types only | Scalar equality |

Vectors allow no keywords, including `uniqueItems: false`; omit constraints or use `{}`. Boolean collections permit no `enum`; no collection or vector permits `const`. Primitive choice values are strings, booleans or finite numbers, never null or containers. Primitive types remain distinct; signed zeros compare equal. Strings compare exactly, including UUID case. Empty collections satisfy member-wise enum unless count rules forbid emptiness.

Counts/length bounds are nonnegative safe integers. Numeric bounds are finite numbers; `multipleOf` is positive and finite. Enum lists contain 1–64 primitive choices, with string choices at most 64 code points. Repeated choices do not change membership semantics. String constants have at most 256 code points. Rune props contain at most 32 primitive members, with strings at most 256 code points; resolved inherited props obey the same bound. These declaration capacities are distinct from field-value processing budgets.

Reject the following declaration contradictions before examining records:

- Minimum count/length greater than its paired maximum.
- An empty effective numeric interval, including built-in range bounds and exclusivity at equal endpoints.
- Date/UUID fixed lengths excluded by declared length bounds.
- A constant with the wrong type or violating another constraint.
- A scalar enum with no choice satisfying its type and other constraints.
- A collection enum with no correctly typed member when the declaration requires a nonempty collection.

These are explicit checks, not a requirement to solve arbitrary satisfiability. An integer interval containing no integers, a `multipleOf` interval with no accepted value, an odd-only `hex` length window, or a `base64url` length window with no representation may remain a valid declaration with no possible present value. Individual values still fail validation. Optional declarations are not silently widened or repaired.

### Binary64 numeric procedure

Parse numbers to finite binary64 using round-to-nearest, ties-to-even. Reject overflow; accept subnormals and underflow. Signed zeros compare equal and serialize as `0`. Bounds compare decoded rounded values.

For `multipleOf`, use the adopted scale-to-integer procedure:

1. Reject evaluation when the value or divisor is nonfinite, or the divisor is nonpositive.
2. If both operands are safe integers, check their exact integer remainder.
3. For each operand, the fractional digit count is zero for integers and nonzero magnitudes below 10⁻⁶. Otherwise it is the smallest nonnegative k for which a fixed-point decimal with k fractional digits rounds back to that binary64 operand under round-to-nearest, ties-to-even. Let digits be the maximum count of the two operands.
4. Evaluate scale = 10^digits in binary64. Multiply each operand by scale, rounding each product to nearest with ties to even.
5. Round those products to integers, with halfway ties toward positive infinity.
6. If either rounded product is not a safe integer, or the rounded divisor is zero, evaluation fails.
7. Accept exactly when the rounded value has zero exact integer remainder modulo the rounded divisor.

This accepts 0.3 with divisor 0.1, rejects 0.31 with divisor 0.1, and intentionally accepts 5e-324 with divisor 1 after rounding to zero. A generic exact-decimal remainder test is not interchangeable with this rule.

## Schema only mode

A schema-only document uses the ordinary envelope with explicit `data: []`. A consumer selects this validation mode explicitly. Validate the complete representation and RuneSet, including references, declaration restrictions, inheritance and mandatory-child cycles, without requiring root records. Reject nonempty data in this mode.

Ordinary data mode validates required roots and every present record. Empty data is valid there only when the RuneSet permits it. Extracting a schema from populated data requires valid source data. Runtime helpers may instantiate schemas atomically, but transactional APIs are not required to implement a reader.

## Normalized output and preservation

Preserve ordered records and stored field arrays, numeric values under the binary64/signed-zero policy, exact ordinary string values, effective definitions and valid supplied metadata subject to `dataInfo`. The permitted normalizations are:

- Sort definition arrays by ID and set-like reference arrays by numeric ID.
- Omit structural defaults, empty structural arrays/maps, false/default declaration options, redundant inherited field references and own props equal to inherited values where effective rules remain identical.
- Apply language casing/default rules and record metadata policy above.
- Emit canonical document/RuneSet IDs and concrete indexed staves.

Round-trip comparisons use effective rules and these normalizations. JSON object member order, whitespace and numeric spelling are not general file preservation requirements. This contract does not define an exact-byte JSON canonicalization algorithm. Exact-byte hashes of published schema resources are release-integrity checks, not hashes of semantically equivalent RTJ files.

## Resource refusals and implementation capabilities

Schema capacities, vocabulary, structural counts and field rules above are format requirements. Raw-byte buffers, record workload, depth, collection entries, aggregate string storage and processing-node budgets are declared implementation limits. Valid input outside a consumer's processing budget may be refused; that is not evidence that the document is malformed. Resource refusal, invalid representation, invalid semantics and unsupported capability must be distinguishable in assessment reports, without requiring particular error classes or codes.

Implementations publish their supported processing profiles separately. Its default workload limits and opt-in ceilings are not universal minimum implementation capacities. In particular, its depth ceiling is an implementation profile, not an additional v1 syntax rule. Acceptance claims identify the supported profile and declared limits. Clients should bound input reception before handing a complete buffer to a reader.

Reader, writer, schema-only validator and editor are distinct capabilities. Path APIs, drafts, Results, error wording/rule IDs, runtime placeholder generation and expected-schema application policies remain implementation concerns. A representation-only check must not be advertised as full semantic validation. Cross-language exchange and complete candidate qualification require their own evidence.

## Release boundary

Before freeze, use this candidate revision explicitly in assessments. The accompanying contract manifest identifies the public sources; later assessment must identify the exact contract, schema hashes, cases and implementation artifact. Existing reports retain their original identities and scope. After freeze, incompatible acceptance or interpretation changes require a new format version; editorial errata cannot silently change v1 semantics.
