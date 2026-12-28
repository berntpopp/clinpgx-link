# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.29] - 2026-12-28

### Fixed

- Slim the advertised `shape` JSON Schema on `search_records` and `get_related_records` to a flat `object | null` property and publish the full machine-readable `shaping_contract` under `get_server_capabilities` (#81, Fixes #56).
- Limit the content cache to half of its filesystem. The deployed 64 MiB tmpfs could fill below the configured 512 MiB maximum, after which live reads failed as `internal` and expired entries could no longer be deleted.
- Report a full cache filesystem as `rate_limited` (`content_capacity`) instead of `internal`.
- Keep at most 16 MiB of source bytes decoded in memory. The former bound, the 512 MiB disk cache maximum, could exceed the container memory limit.
- Correct the documented cache defaults.

### Changed

- Pin attested data release `data-clinpgx-core-8e39f57484efde75` (15 datasets, 625,820 records, 701 source members, 3,189,676 memberships, schema `1.0.0`; snapshot `sha256:92c85d98…`, runtime-v1 `sha256:46c5ff58…`, manifest `8e30047d…`, artifact `1471b6f6…`, 244,804,233 bytes).
- Adopt Deploy Contract Standard v1 in `docker/docker-compose.npm.yml` (merge `docker-compose.npm.data.yml` into one standalone file, literal `name: clinpgx-link`, `GF_IMAGE` with `CLINPGX_LINK_IMAGE` fallback, drop single-service internal network).
- Adopt `genefoundry-core` 0.2.1 (installed from a commit-pinned URL), refresh the locked dependencies and bump `github/codeql-action` to v4.39.6.

## [0.1.28] - 2026-12-03

### Changed

- Adopt `genefoundry-core` v0.2.0: apply read-only SQLite performance PRAGMAs (`query_only`, `temp_store=MEMORY`, `cache_size`, 64 MiB `mmap_size`), build-time `finalize_readonly_db()` (`ANALYZE` + `PRAGMA optimize`), and `DataVersionHeaderMiddleware` (`X-GF-Data-Version`).

## [0.1.27] - 2026-12-03

### Changed

- Re-vendored fleet transport and behaviour conformance probes from `genefoundry-router` v0.14.21 (`c38f9b5`), updated `CONTRACT_SHA256`, `CONFORMANCE_SHA256`, and CI fleet-contract pin to match, and hardened Docker and CI workflows.
- Verified upstream ClinPGx dataset unchanged (`data-clinpgx-core-d91c0c4082f14706`).

## [0.1.26] - 2026-11-26

### Fixed

- `search_records` and `get_record` now honour `response_mode` for unprofiled local rows (GTS-REC-BEH-02): their fields stay deferred in every mode, and `response_mode='full'` adds the retained row's `sha256`, `length` and `unit` to the deferred `fields` descriptor, so compact is smaller than full while each row keeps its `record_id` and `member`.

## [0.1.25] - 2026-11-26

### Added

- `get_api_schema`, `get_website_data` and `get_related_records`: `_meta.pagination` carries
  `total_count` (Response-Envelope Standard v1 §5) next to the existing `total`, which is
  unchanged. The other paged tools already reported it.

## [0.1.24] - 2026-11-26

### Fixed

- `get_api_schema`: the `retrieved_at` inside the fenced schema text's `provenance` is UTC with
  `Z` (it ended in `+00:00`). With v0.1.23 (`_meta.data_version`, `_meta.retrieved_at`) the
  result now validates against the Response-Envelope v1.2 schema (#67).
- Tests: every `retrieved_at` anywhere in every envelope the unit suite builds must be RFC 3339
  UTC with `Z`, and `get_api_schema` results are validated against the vendored schema.

## [0.1.23] - 2026-11-26

### Fixed

- `get_api_schema` results carry `_meta.data_version`: `registry-` plus the first 12 hex digits
  of the vendored operation registry's sha256, so the value changes exactly when the registry
  does. `_meta.retrieved_at` of a server-generated result is UTC with `Z`, like a data result.

### Removed

- `get_api_schema` no longer accepts `response_mode`. The argument was ignored: every mode
  returned the same payload. The result no longer echoes it.

### Changed

- Tests: the fleet conformance probes are re-vendored from genefoundry-router v0.14.12.

## [0.1.22] - 2026-11-26

### Added

- Response-Envelope v1.2 provenance (#64): every successful data result carries
  `_meta.data_version`: the immutable data release tag for a result served from the installed
  snapshot (same value as `_meta.release_tag`, which stays), and `live` for a live API or
  website read. `get_server_capabilities`, `get_diagnostics` and `get_api_schema` are outside
  the rule.
- `_meta.source_label` carries the descriptive source label that `_meta.source` used to hold.
- Tests: the envelope JSON Schema (genefoundry-envelope v1.2.0, sha256-pinned) is vendored and
  every envelope the unit suite builds is validated against it.

### Changed

- `_meta.source` of a data result is now the short upstream name: `clinpgx`, or `cpic` for a
  result from the CPIC API. It was a descriptive label such as `ClinPGx local snapshot`.
- `_meta.retrieved_at` of a data result is always UTC with `Z`; a recorded time with another
  offset is converted.

## [0.1.21] - 2026-11-26

### Changed

- Every array-typed tool argument carries an `examples` value showing the list form
  (`pointers`, `include_fields`, `parent_fields`; Tool-Schema Documentation Standard S3) (#62).
- `search_records` and `get_related_records` argument descriptions are tightened so each tool
  definition fits the 1,200-token per-tool budget (Tool-Surface Budget Standard B1). No argument,
  enum or behaviour changed (#62).

## [0.1.20] - 2026-11-21

### Fixed

- Allele star-allele queries match the allele case-insensitively (`TPMT*3A` finds the source's
  `*3a`) and still exactly (`*1` never matches `*10`). A diplotype (`*1/*10`) matches in either
  order, and extra words are matched as text (#57).
- An allele query naming several star alleles (`*1 *10`) returns `invalid_input`
  (`multiple_star_alleles`) with one ready `search_records` call per allele in `next_commands`.

## [0.1.19] - 2026-11-21

### Fixed

- `search_records(entity_type='allele')` reads a star-allele name in `query` (`CYP2D6*10`,
  `TPMT *3A`, `*10`) as that exact allele (optional gene part matched as text) instead of
  rejecting it as `wildcard_query_unsupported`. Other entity types and `search_dataset`
  still reject `*` (#57).

## [0.1.18] - 2026-11-19

### Fixed

- `dependency_event` log lines now keep bounded diagnostics taken before the payload is
  erased: `logger`, `method` and `status_code` (uvicorn access, httpx), and `exception_type` (#54).
- Every MCP tool failure logs `request_failed` with `error_code` and `exception_type`
  (closed vocabularies, never caller values) (#54).

## [0.1.17] - 2026-11-19

### Changed

- `search_records` lead scopes it to pharmacogenomic gene-drug records and states it does not cover drug-drug interactions.

## [0.1.16] - 2026-11-19

### Changed

- Tool descriptions lead with what each tool returns (D1, Tool-Schema Documentation v1.1).

## [0.1.15] - 2026-11-18

### Security

- An unknown JSON-RPC method name is no longer echoed in the METHOD_NOT_FOUND error `data`
  (MCP SDK 2 reflects it verbatim in both protocol eras); a low-level MCP middleware re-raises
  a fixed `-32601` without data. Dependency log records (`mcp.*`, incl. `mcp.server.runner`)
  were already reduced to a payload-free `dependency_event`.

## [0.1.14] - 2026-11-18

### Changed

- Upgrade FastMCP 3.4 → 4.2.2 and MCP SDK 1.x → 2.x (raise floors to `fastmcp>=4.2.2`, `mcp>=2.3.0`; this repo already ran 4.1.8 / 2.3.0); supports the 2026-07-28 sessionless protocol era alongside the legacy handshake.

## [0.1.13] - 2026-11-13

### Changed

- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.17 (`2cd86e3`), picking up the release recovery-path (v0.10.14), validate-config evidence-predicate (v0.10.16), and recovery attestation / GHCR tag-race / partial-rerun fixes (v0.10.17).
- `data-release.yml` publishes behind a dedicated `data-release` environment (owner review, `main` branch only) instead of `release`, so the `release` environment again admits only `v*.*.*` tags, as the fleet control audit requires.

## [0.1.12] - 2026-11-12

### Fixed

- `search_records` with a free-text `query` on an entity type that has no text index (`guideline_annotation`, `label`, `pathway`, `summary_annotation`, `variant_annotation`) returned a generic "outside the supported input contract" (`unsupported_search_source`) that named neither the field nor the fix. It now returns `invalid_input` with subtype `query_unsupported`, `field_errors` naming `query`, a message listing the entity's supported filter keys, and a runnable `filters` example as the first next command, for every `source`. The `query` parameter description names these entity types, since JSON Schema cannot express a per-`entity_type` exclusion that clients honour.
- `clinpgx-link data install` printed a reason-less "installation failed" for every validation error. It now prints the path-free reason, and a group- or world-writable seed directory (or data root) gets its own message with the required modes.

## [0.1.11] - 2026-11-12

### Fixed

- `search_records` and `get_related_records` advertised `shape` with `default: null` on a non-nullable `$ref Shape`, so any proxy that fills advertised defaults (genefoundry-router v0.10.13) sent `"shape": null` and every call without shaping failed with `shape_invalid`. `shape` is now `anyOf [Shape, null]`, and an explicit null returns output byte-identical to omitting it. A guard test walks every tool's input schema and fails if any `default: null` property rejects null.

## [0.1.10] - 2026-11-12

### Changed

- Production data is pinned to `data-clinpgx-core-d91c0c4082f14706`, the first release built and published by `data-release.yml` (github-actions[bot], attested). It is built from the 15 ClinPGx core archives created upstream on 2026-11-05, under the owner authorization of 2026-11-12. It has 624,516 records (previously 453,102): `relationships` +130,287 rows, `occurrences` +37,415, `guidelineAnnotations` +3,353 nested documents, smaller increases elsewhere, and one new `pathways-tsv` member. Schema 1.0.0 is unchanged, so this is a patch release. The upstream `LICENSE.txt` changed only in line wrapping; its wording is identical. New pins: snapshot `sha256:1567392b…`, runtime-v1 `sha256:f04d50ed…`, manifest `2db0287d…`, artifact `6b2fdb4a…` (244,176,059 bytes, under the 256 MiB ceiling).

### Added

- `clinpgx-link data build`: a reproducible, offline data-release builder in the repository, replacing the out-of-repo scripts that produced `data-clinpgx-core-cfde21bfec473b35`. It downloads the 15 core archives (or reuses a frozen acquisition), binds the owner authorization from `release/data-authorization.json` to the exact upstream `LICENSE.txt` digest, and fails loudly on header drift in a profiled member, an exceeded size ceiling, tampered archive bytes, or a credential-shaped value. It emits the four assets (`clinpgx-core.tar.zst`, `data-release-manifest.json`, `validation-report.json`, `SHA256SUMS`). `make data-release` runs it locally; the manually dispatched `data-release.yml` workflow publishes the assets behind the `release` environment with build-provenance attestations.

## [0.1.9] - 2026-11-12

### Added

- Opt-in result shaping on `search_records` and `get_related_records` (#2): one optional `shape` argument with `filter` (AND across keys, OR within; dict values compare by `term`/`name`, lists by any element, case-insensitive), stable `sort` + `order` (missing values last), `fields` projection and `facet` counts. It applies only when sent, over the whole retained live API row list (not one page), and every row keeps its original `row_index`/`source_pointer`. `_meta.shaping` reports the applied ops, `rows_before`/`rows_after`, per-key `filter_matches` and `absent_fields`; `pagination.total_scope` becomes `shaped_retained_response`. Keys are a closed, schema-enumerated set; the shape is cursor-bound; installed-snapshot reads reject it (`shape_requires_api_rows`) and an out-of-contract shape returns `shape_invalid` with the rules spelled out. Without `shape` the output is byte-identical to 0.1.8. This is a patch release because the data contract is unchanged (installed data releases admit `0.1.x`).

## [0.1.8] - 2026-11-12

### Fixed

- `get_diagnostics` no longer advertises `response_mode`: it only echoed the value and changed nothing, so the schema promised behaviour that did not exist. It is zero-mode like the rest of the fleet; `probe_upstream` is unchanged (router#158).

## [0.1.7] - 2026-11-12

### Fixed

- Silent false negative: a ClinPGx `PA` accession passed to a name-mapped filter (e.g. `summary_annotation` `chemical=PA449053` -> `relatedChemicals.name`) returned `success: true` with zero rows. Accessions now route to the captured accession field (`relatedChemicals.accessionId`, `relatedGenes.accessionId`, `accessionId`) where one exists, and are otherwise rejected with `accession_in_name_filter`; names sent to accession-only fields are rejected with `accession_required` (#1, #3).
- `summary_annotation` rows were all `deferred_content` in every non-`full` mode because the profile typed `allelePhenotypes` as an object; live rows carry a list. Compact rows now also carry the annotation `name` and its `PA` `accessionId` (#1, #3).
- `get_related_records.result_type` no longer advertises `literature_annotation`, `vip` and `vip_variant`: the live pair report rejects them for every pair even though the captured OpenAPI enum lists them (#1, #3).
- `dataset_unavailable` (no local snapshot) is no longer `retryable: true`, explains the live alternatives, and an `auto` search that falls through to the missing snapshot names the entity's API filters (#1, #3).
- `get_record(entity_type="haplotype", source="website")` returns the star-allele definition (symbol, function, function source, defining rsIDs) instead of a deferred envelope; website detail routes reject non-`PA` record ids up front (#1, #3).

### Added

- `search_records` `chemical` accepts `name` as an alias; `guideline_annotation` accepts `gene`/`chemical` PA accessions (returns all four CYP2C19/clopidogrel guidelines where the pair report currently returns two); `summary_annotation` accepts `level_of_evidence` (`1A`..`4`, upstream `levelOfEvidence.term`) (#1, #2, #3).
- A `guideline_annotation` pair result now leads its `next_commands` with the complete accession search, because the live pair report currently omits CPIC/DPWG for CYP2C19/clopidogrel (#1).
- Self-describing contract: per-entity filter keys in the `filters` schema, the relationship mode table in `result_type`, `response_mode` deferral semantics, `accession_filter_mapping` / `response_mode_contract` / `gene_chemical_guideline_workflow` in capabilities, and search-friendly descriptions for `get_server_capabilities` and `get_source_content`. Unprofiled rows that `full` would inline carry `recovery_action: retry_with_response_mode_full` (#3).

## [0.1.6] - 2026-11-11

### Security

- fastmcp / fastmcp-slim 4.1.8 (floor raised to >=4.1.2), Authlib 1.9.5 (critical/high), dnspython 2.9.2 (high), joserfc 1.8.0, opentelemetry-api 1.45.2, filelock 4.2.10, virtualenv 21.15.6.

### Changed

- GitHub Actions pins (setup-python, setup-uv, codeql-action) and python:3.14-slim base digest refreshed.

## [0.1.5] - 2026-10-20

### Security

- certifi 2026.10.19: drops emSign root CAs whose intermediate CA keys were compromised (critical).

### Changed

- Unify on Python 3.14 (requires-python, tooling, CI single-version matrix, router reusable workflows v0.10.5); cancel superseded PR runs; Dependabot no longer proposes Python minor jumps.

## [0.1.4] - 2026-10-20

- Security: update mcp to 2.3.0 (resolves the open Dependabot alert for mcp, fixed in 2.2.0) and raise the mcp floor to 2.2.0.
- Changed: consolidate Dependabot PR #11 (mcp 2.1.1 to 2.2.0) into this release.
- Changed: data-release `application_compatibility` is evaluated patch-tolerantly — an application version is admitted when it is `>= minimum` and its `major.minor` does not exceed the maximum's, so 0.1.4 serves the existing `data-clinpgx-core-cfde21bfec473b35` bundle (maximum 0.1.3) without a new data release. Patch releases must never change the data contract; a data-contract change requires a minor bump. Database schema checks remain exact.
- Added: generated `CITATION.cff`.

## [0.1.3] - 2026-10-04

- Bind the production NPM service and offline initializer to the approved immutable ClinPGx snapshot.
- Verify the runtime-v1 identity and exact release manifest/artifact hashes before production startup.
- Initialize the private data volume from the same-image offline installer before the read-only app starts.

## [0.1.2] - 2026-10-03

- Restore production fail-closed runtime mode in the deployed NPM Compose overlay.

## [0.1.1] - 2026-10-03

- Update PyJWT to 2.15.0 and virtualenv to 21.7.13.
- Add CodeQL and dependency-review workflows after security scanning was enabled.
- Refresh the pinned Python 3.14 base image and router v0.9.3 reusable container workflows.


## [0.1.0] - 2026-09-06

- Initial public release of ClinPGx Link: research-only MCP server for public ClinPGx evidence.
- Stateless HTTP MCP server providing tools for genes, drugs, guidelines, variants, and attachments.
- Retained content store and SQLite dataset snapshots with provenance and digest tracking.
- Production multi-stage Docker image and Compose deployment overlays.
- Hardened container runtime with private cache permissions, startup exception masking, and immutable release gates.
