# Conformance adapter

An implementation runs the RTJ fixture cases through an **adapter**: a module it supplies that turns one case into one observed verdict. The suite reads and verifies the fixtures; the adapter calls the implementation. The suite never imports an implementation, and an implementation's adapter never edits suite files.

## Interface

```js
import {readFixtures} from "./fixtures.mjs";
import {loadCases} from "./lib.mjs";

const fixtures = readFixtures(manifestPath, manifestSha256);   // verifies every fixture byte
const context = await loadCases(fixtures.root);                // cases, requirements, contract inputs, verifyFile
const adapter = createAdapter(implementation, context);         // supplied by the implementation
for (const entry of context.manifest.cases) {
  const {actual} = adapter.assess(entry);                       // must equal entry.expected
}
```

`createAdapter(implementation, context)` returns an object with `assess(entry)`. `context` is the value of `loadCases`: `manifest` (the case list), `requirements` (by ID), `inputs` (the live contract's schemas and text, by requirement source, for example `rtj/v1/runetree-schema.json`) and `verifyFile(path, sha256)`, which returns a fixture's verified bytes.

`assess(entry)` returns `{actual, ...details}`. A case passes only when `actual` equals `entry.expected`:

| `actual` | Meaning |
| --- | --- |
| `accept` | The input is valid for the case's layer and profile |
| `reject` | The input is invalid RTJ (malformed or semantically invalid) |
| `refuse` | The input was declined by a declared processing limit (`entry.limits`); never reported as `reject` |
| `preserve` | Export equals the expected output (`entry.output`) and re-export after reload is identical |
| `error`, `different` | The implementation or adapter failed, or output differed; never counted as a pass or a rejection |

Add diagnostic fields (`code`, `detail`, `stage`) freely; the suite compares only `actual`.

## Layers and profiles

`entry.layer` says what is checked; `entry.profile` says which reading mode applies.

| Layer | Check |
| --- | --- |
| `parse` | Strict UTF-8 JSON text rules (duplicate members, unpaired surrogates) |
| `raw-parse` | The implementation's raw-bytes reader, including BOM and UTF-8 handling |
| `schema` | The contract JSON Schema from `context.inputs`; shape only, not semantic validity |
| `semantic` | Full reading under the profile |
| `round-trip` | `preserve` cases: canonical export and stable re-export |
| `processing` | Behaviour under `entry.limits` (`refuse` when a limit is exceeded) |
| `edit` | An editor operation on a loaded document (see below) |
| `detachment` | An exported value does not share state with the implementation's handle |
| `stored-value` | A stored field value is preserved exactly through export and reload |

| Profile | Reading mode |
| --- | --- |
| `portable` | Ordinary data-document reader |
| `schema-only` | Schema-only document mode (`data: []`) |
| `extract` | Extracting a schema-only document from a populated document |
| `instantiate` | Creating a data document from a schema-only document and initial records |
| `normalized` | Canonical-output comparison |

## Edit operations

An `edit` case's input is `{document, method, args}`. `method` names an editor operation from the contract's editor vocabulary, never a name that exists only in one implementation's API. The adapter maps the operation onto its implementation and reports the verdict; a rejected edit must leave the committed document unchanged. Current fixtures use `deleteBranch`. New edit operations are added to the fixtures with a contract-level name first, then each adapter maps them.

## Not in the suite

Implementation-specific qualification (an implementation's own editing harness, API regression or packaging checks) lives with that implementation and reads the fixtures through `fixtures.mjs`.
