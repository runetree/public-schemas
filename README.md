# RuneTree public schemas
This repository contains the authoritative public schemas, RuneSets,
specification artifacts, conformance fixtures, and reference RTJ resources
for the RuneTree format.

New here, or an agent? Read [WHERE-THINGS-LIVE.md](WHERE-THINGS-LIVE.md) first.

This repository owns the **frozen RTJ v1 contract `rtj-v1-2026-12-12`**. The [specification](spec/rtj/v1/specification.md) links the normative [semantics](spec/rtj/v1/candidate.md), [assessment policy](spec/rtj/v1/conformance.md), and [maintenance policy](spec/rtj/v1/maintenance.md). The adopted Scale-to-Integer multipleOf behavior is unchanged.

Authoritative schemas remain at `rtj/v1/runetree-schema.json` and `rtj/v1/rune-set-schema.json`, with resource IDs under `https://schemas.runetree.dev/rtj/v1/`. Implementations bundle local reviewed copies; builds do not fetch schemas or depend on sibling checkouts.

The [manifest](rtj/v1/contract.json), [revision record](rtj/v1/revision.json), [schema checksums](rtj/v1/SHA256SUMS) and [contract inventory](rtj/v1/CONTRACT_SHA256SUMS) identify the frozen bytes; the freeze record (`rtj/v1/freeze.json`) and frozen inventory (`rtj/v1/FROZEN_SHA256SUMS`) record them with the qualification run that assessed them. The earlier prepared December 9 freeze claims never took effect; historical assessment reports retain their original bytes and applicability.

## Local maintenance

v1 is frozen: its bytes are never rewritten in place. Follow the [maintenance policy](spec/rtj/v1/maintenance.md) for errata and versioning. Verify the bytes and a package mirror:

```sh
python scripts/check-public.py --mirror ../runetree-ts/src/schema
python -m unittest discover -s test -p test_public.py
```

Copy the two authoritative schemas and SHA256SUMS into a package mirror explicitly before checking it. Resources use UTF-8/LF. `update-contract.py` refreshed and then froze (`--freeze INPUT`) the alpha manifest; it never rewrites a frozen one. The verifier checks hashes, offline references, revision consistency, and an optional exact hosting assembly. `assemble-public.py` assembles approved resources locally; it does not deploy.

The freeze inputs, evidence format and recovery rules are described in [scripts/FREEZE-TOOLING.md](scripts/FREEZE-TOOLING.md).

The [conformance fixtures and suite](conformance/README.md) live in this repository. Fixture checks inspect files and hashes and never execute cases. Qualification runs, Git commits/tags/pushes, hosting and npm publication require separate explicit authorization.
