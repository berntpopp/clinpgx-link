"""Fetch and authenticate the exact public ClinPGx bundle for release smoke tests."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

RELEASE_TAG = "data-clinpgx-core-8e39f57484efde75"
BASE_URL = f"https://github.com/berntpopp/clinpgx-link/releases/download/{RELEASE_TAG}"
EXPECTED_SNAPSHOT = "sha256:92c85d9827568a9dfbdd93aa4276919a1ca4f630b84d938211e48bec96d2e0e5"
EXPECTED_RUNTIME_DIGEST = "sha256:46c5ff5860bc5ac2b888ba0f41650812213a4a4dac9543a509ceb177e1b3713a"
MANIFEST_SHA256 = "8e30047da1b4462e43f8a41ca985fe329a84810e066cf56655fc6e72becefebc"
ARTIFACT_SHA256 = "1471b6f6cc2fd79fce1b13e6763245d27de8738bff93f2cbcbba5773900e60a8"
ARTIFACT_SIZE = 244_804_233
MAX_ARTIFACT_SIZE = 268_435_456
SOURCE_MANIFEST_SHA256 = "58390bba2e7642110bd807286ab4ff72a770a7ff141319ddde0f30dae7c71294"
EXPANDED_TREE_SHA256 = "ba7d2ca2187d65ed03e6a6c4cc2ea3b2f699d45f15d3e02c424114af7b83198c"
EXPANDED_SIZE = 1_319_558_437
RECORD_COUNT = 625_820
_ALLOWED_REDIRECT_HOSTS = {
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
}


class SmokePreparationError(ValueError):
    """A smoke fixture could not be safely prepared."""


def _download(name: str, target: Path, expected_sha256: str, max_bytes: int) -> None:
    request = Request(f"{BASE_URL}/{name}", headers={"Accept": "application/octet-stream"})  # noqa: S310 - fixed HTTPS host and immutable tag
    try:
        with urlopen(request, timeout=30) as response, target.open("xb") as output:  # noqa: S310 - fixed HTTPS release URL; final redirect host is allowlisted
            final = urlparse(response.geturl())
            if final.scheme != "https" or final.hostname not in _ALLOWED_REDIRECT_HOSTS:
                raise SmokePreparationError("release asset redirected outside the HTTPS allowlist")
            content_length = response.headers.get("Content-Length")
            if content_length is not None and int(content_length) > max_bytes:
                raise SmokePreparationError("release asset exceeds its byte limit")
            digest = hashlib.sha256()
            size = 0
            while chunk := response.read(128 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    raise SmokePreparationError("release asset exceeds its byte limit")
                digest.update(chunk)
                output.write(chunk)
            if digest.hexdigest() != expected_sha256:
                raise SmokePreparationError("release asset digest does not match the source pin")
    except (OSError, ValueError) as exc:
        target.unlink(missing_ok=True)
        if isinstance(exc, SmokePreparationError):
            raise
        raise SmokePreparationError("release asset could not be downloaded safely") from exc


def _validate_manifest(path: Path) -> None:
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise SmokePreparationError("release manifest bytes do not match the source pin")
    try:
        manifest = json.loads(raw)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise SmokePreparationError("release manifest is not valid JSON") from exc
    artifact = manifest.get("artifact", {})
    compatibility = manifest.get("application_compatibility", {})
    schema = manifest.get("schema", {})
    source = manifest.get("dataset", {}).get("source", {})
    if (
        manifest.get("schema_version") != 1
        or manifest.get("dataset", {}).get("release") != RELEASE_TAG
        or source.get("sha256") != SOURCE_MANIFEST_SHA256
        or artifact.get("filename") != "clinpgx-core.tar.zst"
        or artifact.get("sha256") != ARTIFACT_SHA256
        or artifact.get("compressed_size") != ARTIFACT_SIZE
        or artifact.get("max_compressed_size") != MAX_ARTIFACT_SIZE
        or artifact.get("expanded_tree_sha256") != EXPANDED_TREE_SHA256
        or artifact.get("expanded_size") != EXPANDED_SIZE
        or artifact.get("max_expanded_size") != 2_147_483_648
        or artifact.get("member_count") != 4
        or artifact.get("max_members") != 4
        or schema.get("actual") != "1.0.0"
        or schema.get("minimum") != "1.0.0"
        or schema.get("maximum") != "1.0.0"
        or not (compatibility.get("minimum") == compatibility.get("maximum") == "0.1.29")
        or manifest.get("record_counts", {}).get("record") != RECORD_COUNT
        or manifest.get("license", {}).get("redistribution_allowed") is not True
    ):
        raise SmokePreparationError("release manifest identity or compatibility is unexpected")


def prepare(fixture_dir: Path, env_file: Path) -> Path:
    """Download the two fixed release assets and emit bounded smoke-only variables."""
    if not fixture_dir.is_dir() or fixture_dir.is_symlink():
        raise SmokePreparationError("smoke fixture directory is not a real directory")
    if env_file.is_symlink() or not env_file.is_file() or env_file.stat().st_size:
        raise SmokePreparationError("smoke environment output must be an empty regular file")
    final_dir = fixture_dir / "clinpgx-release"
    if final_dir.exists() or final_dir.is_symlink():
        raise SmokePreparationError("ClinPGx release fixture already exists")
    temporary = Path(tempfile.mkdtemp(prefix="clinpgx-release-", dir=fixture_dir))
    try:
        _download(
            "data-release-manifest.json",
            temporary / "data-release-manifest.json",
            MANIFEST_SHA256,
            1024 * 1024,
        )
        _validate_manifest(temporary / "data-release-manifest.json")
        _download(
            "clinpgx-core.tar.zst",
            temporary / "clinpgx-core.tar.zst",
            ARTIFACT_SHA256,
            MAX_ARTIFACT_SIZE,
        )
        if (temporary / "clinpgx-core.tar.zst").stat().st_size != ARTIFACT_SIZE:
            raise SmokePreparationError("release artifact size does not match the source pin")
        for path in temporary.iterdir():
            path.chmod(0o444)
        temporary.chmod(0o555)
        temporary.rename(final_dir)
        env_file.write_text(
            f"CLINPGX_EXPECTED_SNAPSHOT={EXPECTED_SNAPSHOT}\n"
            f"CLINPGX_EXPECTED_RELEASE_TAG={RELEASE_TAG}\n"
            f"CLINPGX_EXPECTED_RUNTIME_DIGEST={EXPECTED_RUNTIME_DIGEST}\n"
            f"CLINPGX_RELEASE_MANIFEST_SHA256={MANIFEST_SHA256}\n"
            f"CLINPGX_RELEASE_ARTIFACT_SHA256={ARTIFACT_SHA256}\n"
            f"CLINPGX_RELEASE_INPUT_DIR={final_dir}\n",
            encoding="ascii",
        )
        return final_dir
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def main() -> None:
    fixture_dir = Path(os.environ["GF_SMOKE_FIXTURE_DIR"])
    env_file = Path(os.environ["GF_SMOKE_ENV_FILE"])
    prepare(fixture_dir, env_file)


if __name__ == "__main__":
    main()
