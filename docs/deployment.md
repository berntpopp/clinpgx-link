# ClinPGx-Link Deployment

`clinpgx-link` is deployed as a stateless, read-only HTTP service running FastAPI and FastMCP.
The only supported client transport is **Streamable HTTP** (`/mcp`); there is no stdio transport.

## Quick Local Run

Run locally with Python 3.14+ and uv:

```bash
uv sync --group dev
make dev
```

The unified server listens on `127.0.0.1:8000`:
- REST & Health: `http://127.0.0.1:8000/health`
- Liveness Probe: `http://127.0.0.1:8000/api/live`
- Streamable HTTP MCP: `http://127.0.0.1:8000/mcp`

Check status:

```bash
uv run clinpgx-link health --url http://127.0.0.1:8000
```

## Docker Container Deployment

The container builds a multi-stage, hardened image based on `python:3.14-slim`:
- Runs as non-root user `app:999`.
- Root filesystem is mounted read-only (`read_only: true`).
- All Linux capabilities dropped (`cap_drop: [ALL]`).
- Security options set `no-new-privileges:true`.
- Memory and PIDs bounds enforced.

### Local Container Run

```bash
make docker-build
make docker-up
make docker-url
make docker-logs
make docker-down
```

### Production data contract

Production is bound to the approved immutable ClinPGx core release `data-clinpgx-core-8e39f57484efde75` (schema `1.0.0`, 625,820 records). The selected source set contains 15 official ClinPGx bulk archives retrieved on 2026-12-28; it was built and published by `.github/workflows/data-release.yml`. The public release preserves the archives' original notices and the publisher-policy discrepancy; owner authorization permits this exact distribution but does not reclassify the source terms or assert an independent legal conclusion.

The application release binds the snapshot ID `sha256:92c85d9827568a9dfbdd93aa4276919a1ca4f630b84d938211e48bec96d2e0e5`, runtime-v1 identity `sha256:46c5ff5860bc5ac2b888ba0f41650812213a4a4dac9543a509ceb177e1b3713a`, and separate outer-manifest and compressed-artifact SHA-256 pins. Production startup refuses missing or mismatched data.

The production NPM stack is the standalone `docker/docker-compose.npm.yml` (Deploy Contract Standard v1). The initializer uses the same exact application image as the service, reads only the host seed at `/srv/genefoundry/clinpgx-seed`, and installs `data-release-manifest.json` plus `clinpgx-core.tar.zst` without network access. The application sees the external data volume read-only and is reachable only on the proxy network; Compose does not publish an application port. Both containers run as UID:GID `999:999` with read-only root filesystems, no capabilities, `no-new-privileges`, and resource limits.

Provision the new external data volume before activation. Its root must be a private real directory owned by UID:GID `999:999` with mode `0700`; the native installer rejects any other mode. Stage the two exact public release assets in the fixed seed directory, owned by the operator and immutable at the directory level (`0555`) with each pinned file `0444`. The initializer admits this source directory without requiring same-UID ownership, rejects symlinks and any directory write permission, and authenticates the exact file hashes while reading. Preserve the prior volume and exact prior application/data release tuple for rollback. Install replacements into a distinct candidate volume, validate its runtime identity, then replace the application container; never change the selected generation under a serving app.

The offline command accepts local files only. Its manifest digest and artifact digest are independently pinned controller inputs, not values trusted from a neighboring checksum file:

```text
clinpgx-link data install --manifest /release-input/data-release-manifest.json \
  --manifest-sha256 <independently-verified-manifest-sha256> \
  --artifact /release-input/clinpgx-core.tar.zst --data-root /data
```

The initializer authenticates the exact manifest digest and artifact bytes, then checks the bundle semantics, schema, runtime identity, and destination volume permissions before selecting `current`. At application startup, the three `CLINPGX_EXPECTED_*` pins bind the mounted snapshot, release tag, and runtime identity to that installed bundle. These paths and pins are operator inputs, never MCP parameters.

### Nginx Proxy Manager (NPM) Overlay

For local proxy-stack rendering, use the standalone deployment file and provide the exact release pins, seed, and pre-provisioned external data volume:

```bash
docker compose -f docker/docker-compose.npm.yml --env-file .env.docker up -d
```

The application is a production data-bound service; a missing or incorrect pin prevents startup. The local-development Compose files remain separate and do not provide the production data binding.
