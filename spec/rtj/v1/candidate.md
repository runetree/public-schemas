# RTJ v1 semantic contract

Revision: `rtj-v1-2026-12-10`.

Status: adopted candidate of the frozen RTJ v1 contract `rtj-v1-2026-12-12`. This is the normative semantic source for RTJ v1. The schema namespace remains `/rtj/v1/`; this revision does not introduce a document formatVersion member.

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

Every stored value is a string, number, boolean, array or object that the rules below permit; no other JSON value is valid. Field values are supported primitives, fixed vectors, or shallow homogeneous primitive collections. Arbitrary nested field objects are not supported; hierarchy uses `branches`. Unknown envelope/definition members and undeclared record fields are invalid. Array order matters for roots, branches, vectors and stored field arrays.

## Metadata

Each `rtInfo` contains exactly `name`, `uniqId`, `created` and `modified`.

| Role | Name | Identity |
| --- | --- | --- |
| Document | Nonempty well-formed Unicode display label; no extension or filesystem-name requirement | Hyphenated UUIDv4 with RFC variant bits |
| RuneSet | ASCII identifier of 4–64 characters, subject to the key restrictions below | Hyphenated UUIDv4 with RFC variant bits |
| Record | Equal to its stave, including the 2–64-character identifier rule | Canonical 22-character unpadded Base64url encoding of UUIDv4 bits with RFC variant bits |

Hyphenated UUID case is accepted and preserved. Compact identity encoding requires zero unused tail bits and the same decoded version/variant restrictions. It is not an arbitrary 128-bit token. Because the version and variant bits are required, the all-zero UUID (`00000000-0000-0000-0000-000000000000`, compact `AAAAAAAAAAAAAAAAAAAAAA`) is never valid stored metadata. Editors give it one meaning in their input; see [Record metadata in editors](#record-metadata-in-editors).

Record `rtInfo.uniqId` uses the compact form only: exactly 22 unpadded Base64url characters encoding all 128 UUIDv4 bits. This is an encoding of the complete identity, not a truncated UUID. A 36-character hyphenated UUID is not a valid stored record identity. Document and RuneSet metadata use the hyphenated form instead. A Rune definition declares `dataInfo`; the optional record metadata belongs to each written record, not to the Rune definition or its stave string.

Writers SHOULD assign distinct metadata `uniqId` identities across the document, its embedded RuneSet and all records carrying `rtInfo`. Applications that copy records should generate fresh identities when the copies represent new records. This is an identity-generation recommendation, not a semantic acceptance requirement: readers validate each supplied identity's representation but are not required to scan for duplicates, reject duplicates or repair them. Duplicate metadata identities alone do not make an otherwise valid document invalid. When an application checks identity equality, compare decoded UUID bits, so hyphenated case and compact versus hyphenated encoding do not disguise the same identity. This recommendation does not impose uniqueness on arbitrary user field values of type `uuid` or `uuid-v7`.

Both timestamps are integer Unix milliseconds in the inclusive range −8,640,000,000,000,000 through +8,640,000,000,000,000, matching `timestamp-ms`. Preserve valid supplied values, including negative times, zero and `modified < created`.

Record metadata policy is determined locally by its rune's `dataInfo`, which defaults to false:

- False or omitted: record `rtInfo` is optional. Validate supplied metadata, then discard it from normalized records and exports.
- True: every stored record of that rune carries `rtInfo`. Readers reject a record without it and preserve valid supplied metadata. Writers always emit it.

Readers never generate, repair or replace stored record metadata, so reading the same bytes always yields the same metadata. Malformed supplied metadata is rejected even when tracking is disabled. Document and RuneSet metadata are always required and do not follow the record discard rule.

### Record metadata in editors

An editor creates and maintains record metadata for runes with `dataInfo: true`. Metadata it creates is valid stored metadata whose `name` is the record's stave, with a new identity and `created` and `modified` set to the time of the edit. Independent editors are not required to generate identical clocks or identities.

Document and RuneSet metadata follow the same convention in editors and construction APIs. Supplied metadata is validated as stored metadata, except that an all-zero identity means "assign a new identity": the editor replaces it with a new hyphenated UUIDv4 before the document or RuneSet is stored or written. Readers never apply this convention; they reject the all-zero identity in document and RuneSet metadata.

Record metadata supplied to an editor is validated as stored metadata, with one exception: the all-zero identity is accepted and means "create new metadata". Its `name` must equal the record's stave. Malformed metadata is rejected, never repaired. For a rune with `dataInfo` false or omitted, valid supplied metadata is discarded.

For a rune with `dataInfo: true`:

| Edit | Supplied `rtInfo` | Result |
| --- | --- | --- |
| Create a record | Absent or all-zero identity | New metadata |
| Create a record | Valid | Stored as supplied |
| Update a record | Absent | Identity and `created` kept; `modified` follows the editor's edit policy. A record that has no metadata receives new metadata |
| Update a record | Same identity as the record | Only `modified` changes, to the time of the update |
| Update a record | Different identity | The supplied identity and `created` replace the record's; `modified` becomes the time of the update |
| Update a record | All-zero identity | New metadata |

A supplied `modified` is validated but never stored on update; `modified` becomes the time of the update. Renaming a record is an update of that record and sets its metadata `name` to the new stave. When ancestors' `modified` values advance is an editor policy.

Re-indexing is required by this contract. Under an indexed parent, every insertion, removal, move or reorder renumbers the remaining children so that their staves stay one contiguous sequence (`rtIdx0`, `rtIdx1`, ...). Re-indexing a record sets its metadata `name` to its new stave and leaves its identity, `created` and `modified` unchanged: the record's data has not been modified. A record that is itself the subject of an edit, such as the record being moved or reordered, follows the update rules above.

The live append convenience `rtIdxN` under an indexed parent assigns the record's stave when it is inserted. A create request that uses it must not carry an `rtInfo` member: editors reject any supplied `rtInfo` object, including one with the all-zero identity, and create new metadata when the rune has `dataInfo: true`. Under a named parent `rtIdxN` is an ordinary literal stave, and the rules above apply to its metadata.

## Keys names and language

Rune names, field keys and staves are 2–64 ASCII characters. The first character is a letter, `_` or `$`; later characters may also include digits and `-`, but the last character cannot be `-`. RuneSet names retain the 4-character minimum. Reserved-name comparisons are case-sensitive. The exact exclusions depend on the role:

| Role | Excluded names in addition to the role's syntax rules |
| --- | --- |
| RuneSet metadata `name` | `__proto__`, `constructor`, `prototype` |
| User Rune definition `name` | `__proto__`, `constructor`, `prototype`, `$id`, `rtIdx`, `rtRootBase`, `stave`, `rune`, `branches`, `rtInfo` |
| User Field definition `key` and Rune `props` keys | All exclusions for user Rune names, plus `toJSON` |
| Actual record `stave` and matching record metadata `name` | `__proto__`, `constructor`, `prototype`, `$id`, `rtIdx`, `rtRootBase` |
| Value of a user field whose type is `stave` | `__proto__`, `constructor`, `prototype`; actual-record placement/indexing exclusions do not apply |
| Primitive object-collection member names | `__proto__`, `constructor`, `prototype`, `toJSON`; these names otherwise use well-formed Unicode rather than identifier syntax |
| Document metadata `name` | No identifier-name exclusions; it is a nonempty well-formed Unicode display label |

The schemas apply each role's exclusions directly, including the actual-record exclusions on record metadata `name`; the requirement that record metadata `name` equal its stave remains a semantic check. These exclusions concern user names, not the required structural members such as a record's `rune` and `stave`. Application names `fields` and `entity` are ordinary names with no legacy restrictions. Unusable user field keys are rejected even on unused declarations. The reserved literal `rtIdx` is distinct from concrete indexed staves such as `rtIdx0` and the live append convenience `rtIdxN`.

Primitive object-collection member names are well-formed Unicode, not staves; they need not match the identifier grammar. Prototype-sensitive names and `toJSON` are excluded from stored object members. These restrictions apply independently of JSON object member ordering.

Language metadata accepts the pinned schema's bounded language-tag grammar, up to 64 characters, or an empty string. The grammar has no grandfathered production: tags that also match the regular language-tag form (for example `art-lojban`) are accepted as ordinary tags; others (`i-default`, `en-GB-oed`) are rejected. No registry lookup is required. Empty or missing language resolves to `en`. Canonical casing uses lowercase language/extension subtags, title-case script and uppercase region. Canonical public exports omit default `en` language on both documents and RuneSets. Other string fields retain exact code points and normalization form. String length constraints count Unicode code points; processing budgets may count UTF-16 code units separately.

## Definitions and graph rules

User rune IDs are contiguous from 1 through the number of declared runes, at most 63. User field IDs are contiguous from 2 through one more than the number of user fields, at most 126 fields. Rune ID 0 is the implicit root; field IDs 0 and 1 are the implicit `rune` and `stave` members. They are not extra user slots. Both members are always present, so a rune's `fields` may list 0 or 1 once: readers ignore those references and writers never emit them. Repeating a reference, including 0 or 1, is a duplicate reference. Reject duplicate identities, duplicate direct references, missing targets, illegal root references and ID gaps. Unsorted valid definitions and reference arrays are accepted.

Each rune declares its own structural options. Omitted values mean `minCount: 0`, `maxCount: 0` (unlimited), and `childKeys: "named"`. Counts are uint32 integers; nonzero maximum must be at least minimum. Count actual child rune IDs separately under every eligible parent, including root membership. Derived rune instances do not satisfy a base rune's count. Required descendants do not create optional ancestors.

Both parent and child permissions must permit a placement. `childKeys` governs the rune's direct children, not its own stave. Root collections remain named. Indexed parents declare one or more child types; all direct children share one contiguous sequence `rtIdx0`, `rtIdx1`, and so on regardless of type. Portable files contain concrete keys. `rtIdxN` is only a live append convenience under indexed parents; under named parents it remains an ordinary literal stave. Concrete staves such as `rtIdx0` likewise carry sequence meaning only under indexed parents: under named parents and among root records they are ordinary literal staves with no ordering or contiguity requirement.

Structural options are not inherited. Fields and props are inherited. Reject inheritance cycles and repeated ancestry, including acyclic diamonds sharing an ancestor. Maximum direct bases and inheritance depth are both 8. Resolve direct base property maps in ascending base-ID order; later bases override earlier collisions, then the rune's own props override inherited values. Input `extendIds` ordering does not select precedence. Inherited field references form a union of the shared field definitions; there is no field-definition override by input base order.

Inheritance diamonds are forbidden, not ignored or silently deduplicated. For example, if B and C each extend A, D must not extend both B and C: D would reach A twice. Reject the entire RuneSet even if D is unused or the shared ancestor declares no fields or props. The same repeated-ancestry rule rejects extending A directly and also extending another base that already extends A. Parent/child placement references (`parentIds`, `childIds`), `dataInfo`, `minCount`, `maxCount` and `childKeys` remain local; only fields and props are inherited.

Reject mandatory-child expansion cycles, even in unused definitions; optional terminating recursion remains valid. An indexed container may be empty only when every permitted child minimum allows it. There are no tuple rules, alternating-type rules or combined child-type counts.

The eight common presets are combinations of optional/required, unlimited/single and named/indexed. They are documentation and builder conveniences, not serialized rule names. The preset matrix is: Rune (0, 0, named), Required Rune (1, 0, named), Single Rune (0, 1, named), Required Single Rune (1, 1, named), List Rune (0, 0, indexed), Required List Rune (1, 0, indexed), Single List Rune (0, 1, indexed), Required Single List Rune (1, 1, indexed), with tuple order (minCount, maxCount, childKeys).

## Field types

The vocabulary has 24 general-purpose types and two system-oriented types, `rune` and `stave`. Applications may use all 26 on user fields. The two system types remain system types there: they take no `constraint`. The type of a user field does not perform reference lookup. A record's actual `rune` and `stave` members additionally obey graph, placement, uniqueness and indexing rules.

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
| `uuid` | Hyphenated RFC-variant UUIDv4, or the all-zero UUID; preserve accepted case |
| `uuid-v7` | Hyphenated UUIDv7 with RFC variant, exactly 36 ASCII characters; preserve accepted case |
| `hex` | Even-length ASCII hexadecimal string, including empty |
| `base64url` | Unpadded URL-safe encoding, zero unused tail bits, length not congruent to 1 modulo 4; includes empty |
| `vec2`, `vec3`, `vec4` | Ordered arrays of exactly 2, 3 or 4 finite binary64 components |
| `ary-bool`, `ary-num`, `ary-safe-int`, `ary-str` | Arrays whose members satisfy the named primitive representation |
| `obj-bool`, `obj-num`, `obj-safe-int`, `obj-str` | Objects whose values satisfy the named primitive representation |
| `rune` | Finite integer; on user fields this is not restricted to 1–63, does not resolve a reference and takes no `constraint` |
| `stave` | String satisfying the key grammar; on user fields it need not identify a record and takes no `constraint` |

UUIDv7 validation checks version/variant representation only. It does not check clock plausibility, uniqueness or referential meaning. The all-zero and all-ones UUIDs, compact forms, other versions/variants, braces, URN prefixes, whitespace and non-string values are invalid for `uuid-v7`.

Raw fields default to `required: false`. Missing optional fields are distinct from present values such as empty string, false, zero or empty collection. A present required or optional value must satisfy the same type and constraint checks. Builders may choose stricter defaults, but those defaults become explicit declarations in files.

## Constraint declaration and evaluation

Unknown keywords and keywords incompatible with the field type are invalid, including on optional and unused declarations. A supplied `constraint` object must contain at least one supported, compatible keyword. Empty `{}` is invalid; omit `constraint` when no rules apply. Vector, `rune` and `stave` fields must omit `constraint`. The full supported keyword matrix is:

| Keyword group | Allowed types | Meaning |
| --- | --- | --- |
| `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf` | Numeric types other than `rune` | Apply to the rounded numeric scalar |
| `minLength`, `maxLength` | String types other than `stave` | Count code points |
| `minItems`, `maxItems`, `uniqueItems` | Primitive array types | Count members; optional member uniqueness |
| `minProperties`, `maxProperties` | Primitive object-collection types | Count properties |
| `enum` | Scalar types other than `rune` and `stave`, and numeric/string primitive collections | Scalar equality or membership of every collection member |
| `const` | Scalar types other than `rune` and `stave` | Scalar equality |

Vector, `rune` and `stave` fields allow no keywords, including `uniqueItems: false`; omit `constraint`. Boolean collections permit no `enum`; no collection or vector permits `const`. Primitive choice values are strings, booleans or finite numbers, never containers. Primitive types remain distinct; signed zeros compare equal. Strings compare exactly, including UUID case. Empty collections satisfy member-wise enum unless count rules forbid emptiness.

Counts/length bounds are nonnegative safe integers. Numeric bounds are finite numbers; `multipleOf` is positive and finite. Enum lists contain 1–64 primitive choices, with string choices at most 64 code points. Every enum choice must satisfy its scalar or collection-member type; every scalar choice must also satisfy all other constraints, including const. Duplicate choices are accepted on input and exported once in first-occurrence order. String constants have at most 256 code points. Rune props contain at most 32 primitive members, with strings at most 256 code points; resolved inherited props obey the same bound. These declaration capacities are distinct from field-value processing budgets.

Reject the following declaration contradictions before examining records:

- Minimum count/length greater than its paired maximum.
- An empty effective numeric interval, including built-in range bounds and exclusivity at equal endpoints. Intervals are evaluated over finite binary64 values: an interval is empty when no finite binary64 value lies inside it (for integer types, no binary64 integer), even when its endpoints differ. For example, exclusive bounds 1 and 1.0000000000000002 leave no value.
- Date/UUID fixed lengths excluded by declared length bounds.
- A constant with the wrong type or violating another constraint.
- Any scalar enum choice not satisfying its type or the other constraints.
- Any collection enum choice with the wrong member type, even when empty collections are otherwise allowed.
- An integer interval with no integer, or an impossible hex/Base64url length window.
- A unique array minimum exceeding its finite member domain (two booleans or the distinct enum choices).

These are bounded checks, not arbitrary satisfiability solving. In particular, declaration validation must not substitute exact-decimal divisibility for the adopted multipleOf evaluator, and a general search for a multiple within an interval is not required. Positive finite divisors remain valid declarations independently of evaluation failures.

### Binary64 numeric procedure

#### Adopted cross-library multipleOf policy

Scale-to-Integer is the established cross-library RTJ policy, adopted on 2026-11-15 and clarified on 2026-11-18. It is not an unresolved TypeScript-specific workaround. The alignment record `conformance/notes/multipleof-cross-library-alignment.md` and the policy addendum beside it, `conformance/notes/runetree-multipleof-policy-addendum.md`, document the decision, rationale and historical TypeScript, C#, Go, Rust, Python and Java reader evidence. That historical evidence applies to its identified fixtures and artifacts; it does not qualify this revision or a new package. The complete normative procedure below is self-contained and takes precedence over historical formatter descriptions.

Parse numbers to finite binary64 using round-to-nearest, ties-to-even. Reject overflow; accept subnormals and underflow. Signed zeros compare equal and serialize as `0`. Bounds compare decoded rounded values.

For `multipleOf`, use the adopted scale-to-integer procedure. A safe integer has magnitude at most 2^53−1:

1. Reject evaluation when the value or divisor is nonfinite, or the divisor is nonpositive.
2. If both operands are safe integers, check their exact integer remainder.
3. For each operand, the fractional digit count is zero for integers and nonzero magnitudes below 10⁻⁶. Otherwise it is the smallest nonnegative k for which a fixed-point decimal with k fractional digits rounds back to that binary64 operand under round-to-nearest, ties-to-even. Let digits be the maximum count of the two operands.
4. Evaluate scale = 10^digits in binary64. Multiply each operand by scale, rounding each product to nearest with ties to even.
5. Round those products to integers, with halfway ties toward positive infinity (1.5 becomes 2; −1.5 becomes −1). Signed zeros compare equal.
6. If either rounded product is not a safe integer, or the rounded divisor is zero, evaluation fails.
7. Accept exactly when the rounded value has zero exact integer remainder modulo the rounded divisor.

This accepts 0.3 with divisor 0.1, rejects 0.31 with divisor 0.1, and intentionally accepts 5e-324 with divisor 1 after rounding to zero. A generic exact-decimal remainder test is not interchangeable with this rule.


This is the adopted cross-library Scale-to-Integer policy, not exact decimal divisibility, native floating-point remainder alone, or a safe-integer-only divisor restriction. Scaling binary64 operands can round; it is not generally exact multiplication. Declaration validity is separate from evaluation: a positive finite divisor, including one outside the safe-integer range, is valid even when evaluation rejects a particular pair because the scaled divisor becomes zero or a scaled operand is unsafe. Input exponent spelling and trailing zeros do not select the digit count; native number-formatter defaults must not replace step 3. Arbitrary-precision implementations must reproduce the procedure's binary64 results rather than substitute exact-decimal arithmetic. Generic JSON Schema validation alone does not evaluate this stored-field rule. Preserve this behavior across implementations.

| Value | Divisor | Verdict | Reason |
| --- | --- | --- | --- |
| `0.3` | `0.1` | accept | Scaled integer remainder is zero |
| `0.31` | `0.1` | reject | Scaled integer remainder is nonzero |
| `5e-324` | `1` | accept | Value rounds to zero |
| `1e-7` | `1` | accept | Value rounds to zero |
| `1e-7` | `1e-7` | reject | Scaled divisor rounds to zero |
| `1e21` | `1` | reject | Scaled value is not a safe integer |

## Schema only mode

A schema-only document uses the ordinary envelope with explicit `data: []`. A consumer selects this validation mode explicitly. Validate the complete representation and RuneSet, including references, declaration restrictions, inheritance and mandatory-child cycles, without requiring root records. Reject nonempty data in this mode.

Ordinary data mode validates required roots and every present record. Empty data is valid there only when the RuneSet permits it. Extracting a schema from populated data requires valid source data. Runtime helpers may instantiate schemas atomically, but transactional APIs are not required to implement a reader.

## Defaults and canonical public output

Canonical output applies to Field, Rune, RuneSet, document and schema-only public exporters. Internal snapshots may retain explicit defaults. Preserve actual data values: false, zero, empty strings and empty primitive collections remain meaningful.

| Member | Omitted meaning | Canonical output |
| --- | --- | --- |
| Document/RuneSet `lang` | `en`; empty string also resolves to `en` | Omit `en`; normalize case otherwise |
| RuneSet `version` | `1`; supplied revisions are integers 1–9007199254740991 | Omit `1` |
| Field `required` | false | Emit only true |
| Field `constraint` | no additional rules | Reject empty input objects; omit if removing no-op keywords leaves none |
| Rune `parentIds` | `[0]`; `[]` and `[0]` mean the same root permission | Omit the root-only default |
| Rune `childIds`, `extendIds` | no children/bases | Omit empty arrays |
| Rune `fields` | implicit system fields 0 and 1 | Omit empty arrays, references to 0 and 1, and redundant inherited references |
| Rune `props` | empty map | Omit empty maps and values equal to inherited props |
| Rune `dataInfo` | false | Emit only true |
| Rune `minCount`, `maxCount` | 0; maximum 0 means unlimited | Omit 0 |
| Rune `childKeys` | named | Emit only indexed |
| Record `branches` | no children | Omit empty arrays |
| Envelope `fields`, `runes`, `data` | Required members | Retain even when empty |

Remove no-op `minLength: 0`, `minItems: 0`, `minProperties: 0`, and `uniqueItems: false` from exported constraints. Deduplicate enum choices without reordering surviving choices. Do not simplify multipleOf or numerical bounds algebraically. Every public export must reload with equivalent effective rules and canonical export must stabilize after one pass.

## Normalized output and preservation

Preserve ordered records and stored field arrays, numeric values under the binary64/signed-zero policy, exact ordinary string values, effective definitions and valid supplied metadata subject to `dataInfo`. The permitted normalizations are:

- Sort definition arrays by ID and set-like reference arrays by numeric ID.
- Omit structural defaults, empty structural arrays/maps, false/default declaration options, redundant inherited field references and own props equal to inherited values where effective rules remain identical.
- Apply language casing/default rules and record metadata policy above.
- Emit canonical document/RuneSet IDs and concrete indexed staves.

Round-trip comparisons use effective rules and these normalizations. JSON object member order, whitespace and numeric spelling are not general file preservation requirements. This contract does not define an exact-byte JSON canonicalization algorithm. Exact-byte hashes of published schema resources are release-integrity checks, not hashes of semantically equivalent RTJ files.

## Resource refusals and implementation capabilities

Schema capacities, vocabulary, structural counts and field rules above are format requirements. Raw-byte buffers, record workload, depth, collection entries, aggregate string storage and processing-node budgets are declared implementation limits. Valid input outside a consumer's processing budget may be refused; that is not evidence that the document is malformed. Assessment reports should distinguish resource refusal, invalid representation, invalid semantics and unsupported capability as far as each implementation's language and error-handling model allow. This classification is best available per implementation: the contract requires no particular error classes, codes, messages, rule IDs or cause structure, and a coarser classification is not by itself a conformance failure. A resource refusal must still never be reported as evidence that valid input is malformed.

Implementations publish their supported processing profiles separately. Its default workload limits and opt-in ceilings are not universal minimum implementation capacities. In particular, its depth ceiling is an implementation profile, not an additional v1 syntax rule. Acceptance claims identify the supported profile and declared limits. Clients should bound input reception before handing a complete buffer to a reader.

Reader, writer, schema-only validator and editor are distinct capabilities. Path APIs, drafts, Results, error wording/rule IDs and expected-schema application policies remain implementation concerns. A representation-only check must not be advertised as full semantic validation. Cross-language exchange and complete candidate qualification require their own evidence.

## Revision and validation boundary

The frozen contract is not revised in place; corrections follow the [maintenance policy](maintenance.md) as errata or a new format version. Identify the exact revision and hashes in assessments. JSON Schema checks static shape and declaration rules, including naming, metadata representation, version range, and type/constraint compatibility. Graph references, inheritance, placement/count execution, required record metadata, field-value validation and cross-keyword contradictions require semantic validation. Integrity checks are not conformance assessments, and publication requires an explicit separate action.
