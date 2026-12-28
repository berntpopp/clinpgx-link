# Data & Provenance

ClinPGx Link aggregates evidence across public pharmacogenomics resources while maintaining
strict source attribution and integrity.

## Upstream Sources

1. **ClinPGx REST API** (`https://api.clinpgx.org/v1`): Real-time lookups for genes, drugs, guidelines, and annotations.
2. **CPIC REST API** (`https://api.cpicpgx.org/v1`): Clinical Pharmacogenetics Implementation Consortium guidelines and dosing recommendations.
3. **ClinPGx Website** (`https://clinpgx.org`): Verified HTML and JSON paths for guidelines, attachments, and citations.
4. **Curated Downloads** (`https://s3.pgkb.org`): 120 download entries captured in the source registry.

## Local Snapshots and Content Store

- **SQLite Dataset Repository**: Read-only local SQLite database indexing snapshot rows with FTS and structured queries.
- **Content Store**: SQLite-backed local cache retaining complete raw bodies, parsed representations, and member bytes. Stored content is addressed by opaque references (`content:<sha256>` or `asset:<sha256>`).
- **Private Permissions**: Cache directories are strictly owned (`0o700`) to protect local data.

## Immutable ClinPGx Core Release

The production snapshot is distributed as the immutable GitHub release
`data-clinpgx-core-8e39f57484efde75`. It contains 15 ClinPGx datasets, 625,820 records,
701 source members, and 3,189,676 memberships under database schema `1.0.0`. Its source
manifest digest is `58390bba2e7642110bd807286ab4ff72a770a7ff141319ddde0f30dae7c71294`;
the published `clinpgx-core.tar.zst` digest is
`1471b6f6cc2fd79fce1b13e6763245d27de8738bff93f2cbcbba5773900e60a8`, and the published
`data-release-manifest.json` digest is
`8e30047da1b4462e43f8a41ca985fe329a84810e066cf56655fc6e72becefebc`. The release also
publishes `validation-report.json` and `SHA256SUMS`; every asset carries a GitHub
build-provenance attestation from `data-release.yml`. `SHA256SUMS` is a convenience, not an
installation prerequisite: installation trusts only the independently pinned digests.
It supersedes `data-clinpgx-core-d91c0c4082f14706` (624,516 records, archives of 2026-11-05).

The release preserves the source archives' notices and records the publisher-policy
discrepancy. The owner's 2026-11-12 authorization covers distribution of this new bundle;
it does not change the underlying source-license classification. Use the native offline
installer and independently pinned manifest/artifact digests described in
[`deployment.md`](deployment.md#production-data-contract). The application and bundle
versions remain independently immutable, and the application release declares the exact
runtime-v1 identity and snapshot ID it can serve.

A manifest's `application_compatibility` is evaluated at patch-tolerant semantic-version
granularity: an application version is admitted when it is `>= minimum` and its
`major.minor` is `<=` the maximum's `major.minor` (a maximum of `0.1.3` admits every
`0.1.x >= minimum`, never `0.2.0`). Patch releases must therefore never change the data
contract; any data-contract change requires a minor bump. The database schema version
(`schema.minimum`/`maximum`/`actual`) remains an exact, strict check.

## Building a Data Release

Data releases are produced only by the in-repository builder, `clinpgx-link data build`
(`make data-release` locally; the manually dispatched `.github/workflows/data-release.yml`
publishes). It downloads the 15 official core archives into a frozen acquisition receipt, or
rebuilds offline from one with `--acquisition`, then builds, packs, installs into a fresh
volume, and verifies the bundle before writing the four release assets. Identical archives,
receipt, authorization, transformation code and SQLite toolchain reproduce the same release
tag, snapshot ID and inner contract files.

The owner's distribution authorization is the reviewed input file
[`release/data-authorization.json`](../release/data-authorization.json): reviewer, date,
quoted decision, and the SHA-256 of the exact upstream `LICENSE.txt` it covers. A changed
upstream notice stops the build until a new authorization is reviewed. Authorization record:

| Date | Reviewer | Scope |
|---|---|---|
| 2026-10-04 | Human user (Codex thread `01a101a5-1039-7ac3-9724-36bfcdbe21be`) | Exact bundle `data-clinpgx-core-cfde21bfec473b35` |
| 2026-11-12 | Repository owner (operator decision) | A new core bundle built from the archives current on 2026-11-12 (notice `7156ee5b…`), published as `data-clinpgx-core-d91c0c4082f14706` |

## Response Modes

Tools accepting `response_mode` offer four levels of granularity:

- `minimal`: Bare identifiers, symbols, and core names.
- `compact` (default): Curated summary fields with provenance and next-command hints.
- `standard`: Expanded attributes and relationships.
- `full`: Complete uncompressed record fields and nested structures.

Compact dataset catalog and description responses retain archive-level limitations,
warnings, and provenance. When more than 16 per-member parse limitations would repeat
in one compact summary, the response reports `unparsed_member_count` and
`member_limitations_paged`; `get_dataset` returns each member's limitation on its
snapshot-bound cursor pages, with the exact member bytes available through its
`content_ref`. The regular response and untrusted-text size limits still apply.

## Timing and Metadata

Every tool result includes standard metadata:
- `_meta.elapsed_ms`: Wall-clock execution time in milliseconds.
- `_meta.timing_scope`: `"tool_boundary"`.
- `source`: Upstream URL, timestamp, SHA-256 digest, and data provider.

## Citation

When using ClinPGx Link, cite the primary ClinPGx / PharmGKB publication:

> Whirl-Carrillo M, et al. An Evidence-Based Framework for Evaluating Pharmacogenomics Knowledge for Personalized Medicine. *Clin Pharmacol Ther.* 2021;110(3):563-572. doi:10.1002/cpt.2350
