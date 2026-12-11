# RTJ v1 conformance

This folder holds what an implementation needs to check itself against the RTJ v1 contract. Nothing here is hosted with the schemas; it is published as part of this repository.

| Path | What it is |
| --- | --- |
| `fixtures/rtj/v1/` | The fixtures: `manifest.json` (identity, contract revision, every file's SHA-256), `cases.json` (requirements and the 323 cases with expected verdicts), `fixtures/` (case inputs and expected outputs) and `examples/` (51 example documents) |
| `suite/` | The conformance suite: `fixtures.mjs` verifies the fixture files, `lib.mjs` loads the cases against the live contract, and `ADAPTER.md` defines the adapter an implementation supplies. Node built-ins only |
| `notes/` | The multipleOf cross-library alignment record and the policy addendum cited by the contract |

## How the fixtures relate to the contract

The fixtures do not carry a copy of the contract. Each requirement in `cases.json` names a live file of this repository (`spec/rtj/v1/…` or `rtj/v1/…`) and a heading or JSON pointer inside it. `manifest.json` and `cases.json` name the contract revision they target, and loading refuses them unless `rtj/v1/revision.json` names the same revision.

There is one fixture set. It targets the adopted candidate `rtj-v1-2026-12-10`, which loading accepts for the frozen contract `rtj-v1-2026-12-12`. The freeze record pins the manifest hash its assessment used; later fixture changes produce a new manifest hash and so a new identified fixture set.

## Checks

These inspect files and hashes only. They never execute a case or load an implementation:

```sh
python scripts/check-fixtures.py
node --test test/*.test.mjs
```

Running an implementation against the fixtures is a qualification run, owned by that implementation (for TypeScript, `runetree-ts`). It reads `fixtures/rtj/v1/manifest.json`, verifies it against an exact SHA-256 and reports against that hash.
