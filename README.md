# RuneTree public schemas

New here, or an agent? Read [WHERE-THINGS-LIVE.md](WHERE-THINGS-LIVE.md) first.

This repository owns the **RTJ v1 editable local alpha `rtj-v1-2026-12-10`, pending freeze**. The [specification](spec/rtj/v1/specification.md) links the normative [semantics](spec/rtj/v1/candidate.md), [assessment policy](spec/rtj/v1/conformance.md), and [maintenance policy](spec/rtj/v1/maintenance.md). The adopted Scale-to-Integer multipleOf behavior is unchanged.

Authoritative schemas remain at `rtj/v1/runetree-schema.json` and `rtj/v1/rune-set-schema.json`, with resource IDs under `https://schemas.runetree.dev/rtj/v1/`. Implementations bundle local reviewed copies; builds do not fetch schemas or depend on sibling checkouts.

The [manifest](rtj/v1/contract.json), [revision record](rtj/v1/revision.json), [schema checksums](rtj/v1/SHA256SUMS) and [contract inventory](rtj/v1/CONTRACT_SHA256SUMS) identify the current bytes. Assessment remains `not-assessed` for a new freeze. No current freeze record or frozen inventory exists. Prepared December 9 freeze claims were premature; historical assessment reports retain their original bytes and applicability.

## Local maintenance

v1 remains pending freeze. Follow the [maintenance policy](spec/rtj/v1/maintenance.md) for coordinated alpha corrections and future freeze requirements. Verify current bytes and a package mirror:

```sh
python scripts/check-public.py --mirror ../runetree-ts/src/schema
python -m unittest discover -s test -p test_public.py
```

Copy the two authoritative schemas and SHA256SUMS into a package mirror explicitly before checking it. Resources use UTF-8/LF. `update-contract.py` refreshes or freezes (`--freeze INPUT`) only an alpha manifest and never rewrites a frozen one. The verifier checks hashes, offline references, revision consistency, and an optional exact hosting assembly. `assemble-public.py` assembles approved resources locally; it does not deploy.

For an authorized alpha-only refresh, `python scripts/update-contract.py --updated-on YYYY-MM-DD` records the reconciliation date while preserving the alpha revision and not-assessed status. Omitting the date retains the existing update date. A refresh does not create freeze records, execute cases or qualify an artifact. Freeze-tool validation/recovery issues remain pre-freeze work.

The [conformance fixtures and suite](conformance/README.md) live in this repository. Fixture checks inspect files and hashes and never execute cases. Qualification runs, Git commits/tags/pushes, hosting and npm publication require separate explicit authorization.
