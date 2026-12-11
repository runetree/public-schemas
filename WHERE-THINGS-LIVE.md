# Where things live

One page for people and agents: read this first. It says where each RTJ piece lives, what the words mean, and which checks are safe to run.

## Repositories

| Repository | Owns | Does not own |
| --- | --- | --- |
| `public-schemas` (this one) | The RTJ v1 contract (spec, JSON Schemas, inventories), the conformance fixtures, the neutral conformance suite, and contract tooling. Implementation-neutral. | Any implementation, its adapter or its qualification drivers |
| `runetree-ts` | The TypeScript library `runetree`, its TypeScript adapter, editing harness and qualification drivers, and its qualification evidence (`evidence/qualification/`) | The contract or fixtures; it reads them from an adjacent `../public-schemas` checkout |
| `runetree-ts-utils` | Optional helpers (`runetree-utils`), including the code-first builder | Contract or fixtures |
| `conformance-rtj` | Retired. Its parts in use moved here (fixtures, suite, notes) and to runetree-ts (TypeScript adapter and editing harness, `test/qualification/`); nothing reads it | Anything new |

## This repository

| Path | What it is |
| --- | --- |
| `spec/rtj/v1/` | The contract text: `specification.md` (start here), `candidate.md` (semantic rules), `conformance.md` (assessment policy), `maintenance.md` |
| `rtj/v1/` | Published JSON Schemas and the contract inventories (`contract.json`, `revision.json`, `SHA256SUMS`, `CONTRACT_SHA256SUMS`); the only hosted part |
| `conformance/fixtures/rtj/v1/` | The fixtures: `manifest.json`, `cases.json` (323 cases with expected verdicts), `fixtures/` (case inputs and outputs), `examples/` (51 documents) |
| `conformance/suite/` | The conformance suite: `fixtures.mjs` (verify fixture files), `lib.mjs` (`loadCases` against the live contract), `ADAPTER.md` (what an implementation supplies) |
| `conformance/notes/` | The multipleOf cross-library alignment record and policy addendum the contract cites |
| `scripts/` | `check-public.py`, `check-fixtures.py`, `update-contract.py`, `assemble-public.py`, `freeze_evidence.py`, `FREEZE-TOOLING.md` |
| `test/` | Python tests (`python -m unittest discover -s test`) and Node tests (`node --test test/*.test.mjs`) |

There is one fixture set. It names the contract revision it targets (the adopted candidate `rtj-v1-2026-12-10`) instead of carrying a copy of the contract. The freeze record pins the fixture manifest hash its assessment used; later fixture changes produce a new manifest hash, never a change to the frozen contract.

## Words

| Term | Meaning |
| --- | --- |
| **fixtures** | RTJ inputs, expected verdicts and expected outputs (`conformance/fixtures/`) |
| **conformance suite** | The neutral code that reads the fixtures and checks an implementation's verdicts through an adapter (`conformance/suite/`) |
| **adapter** | The module an implementation supplies so the suite can call it |
| **qualification run** | One execution of an exact implementation archive against the fixtures, producing evidence |
| **bounded run** / **matrix run** | runetree-ts's ~600-check regression run and its exhaustive per-target editing run. The matrix is TypeScript editor regression, not a contract freeze gate |
| **cases** | The case list in `cases.json`; not a location |

"Corpus" is a retired word for the fixtures and their runs. It survives only in historical records. runetree-ts runs are `qualify:bounded`, `qualify:matrix` and `qualify:matrix:all`; `fixtures:check` there runs `check-fixtures.py` here.

## What is safe to run

Safe at any time (they read files and hashes, never execute cases or load an implementation):

```sh
python scripts/check-public.py --mirror ../runetree-ts/src/schema
python scripts/check-fixtures.py
python -m unittest discover -s test
node --test test/*.test.mjs
```

Needs explicit instruction: qualification runs (bounded or matrix), `update-contract.py`, a freeze, Git commits, tags or pushes, hosting and npm publication. Matrix runs take hours: the owner runs them; agents prepare the exact commands instead.

## Changing the contract

Edit `spec/rtj/v1/` or `rtj/v1/*.json`, then run `python scripts/update-contract.py` to refresh the inventories, copy the two schemas and `SHA256SUMS` into `../runetree-ts/src/schema`, and run `check-public.py --mirror`. A changed rule usually needs a fixture case in `conformance/fixtures/rtj/v1/` too; after editing fixtures, update their SHA-256 entries in `manifest.json` and `cases.json` by hand (no tool does this yet) and run `check-fixtures.py`.
