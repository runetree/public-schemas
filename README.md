# RuneTree public schemas

This repository owns the authoritative **RTJ v1 file contract, frozen locally on 2026-12-07** as `rtj-v1-2026-12-07`. The freeze is independent of library APIs and package versions. No Git tag, push, hosting deployment or npm publication has been performed by the local freeze.

GitHub Pages serves the approved files at `schemas.runetree.dev` only after an authorized deployment:

- `/rtj/v1/runetree-schema.json`
- `/rtj/v1/rune-set-schema.json`
- `/rtj/v1/SHA256SUMS`
- `/rtj/v1/contract.json`
- `/spec/rtj/v1/candidate.md`
- `/spec/rtj/v1/conformance.md`
- `/spec/rtj/v1/specification.md`
- `/spec/rtj/v1/maintenance.md`
- `/rtj/v1/freeze.json`
- `/rtj/v1/FROZEN_SHA256SUMS`

The [v1 release specification](spec/rtj/v1/specification.md) adopts the exact assessed [semantic source](spec/rtj/v1/candidate.md) and [assessment policy](spec/rtj/v1/conformance.md) without changing their bytes. Their older candidate labels remain provenance; the release specification supersedes those status notes. The [manifest](rtj/v1/contract.json), [freeze record](rtj/v1/freeze.json) and [frozen inventory](rtj/v1/FROZEN_SHA256SUMS) identify the release and assessment scope.

Implementations bundle reviewed schema copies for offline use. Their builds must not depend on a sibling authoring checkout or fetch schemas over the network. Historical evidence retains its original revision and applicability. The recorded TypeScript results are scoped self-assessment, not certification or independent-language interoperability evidence.

## Local maintenance

Frozen resources use UTF-8 with LF and must not be rewritten in place. Follow the [maintenance policy](spec/rtj/v1/maintenance.md): separate editorial errata, preserve original bytes, and use a new format version for incompatible changes. `python scripts/check-public.py` verifies the manifest, adoption hashes and frozen inventory. The former candidate updater refuses to modify a frozen contract, including when its manifest is missing. Checksums are not signatures; no Git release tag is created by local verification.

Check an implementation's bundled copies without modifying them:

```sh
python scripts/check-public.py --mirror ../runetree-ts/src/schema
```

Only the two schemas and their checksum inventory belong in that mirror. Copy approved bytes explicitly when adopting a change; do not regenerate schemas from implementation behavior. Run verifier regressions with `python -m unittest discover -s test`.
