import json
import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize("runtime_mode_source", ["ambient", "env_file"])
def test_npm_deployment_forces_production_runtime_mode(
    tmp_path: Path, runtime_mode_source: str
) -> None:
    project_root = Path(__file__).parents[2]
    compose_file = project_root / "docker" / "docker-compose.npm.yml"
    image = "ghcr.io/berntpopp/clinpgx-link@sha256:" + "0" * 64
    command = [
        "docker",
        "compose",
        "--project-directory",
        str(project_root),
        "-f",
        str(compose_file),
    ]
    environment = os.environ.copy()
    pin_vars = {
        "CLINPGX_LINK_IMAGE": image,
        "CLINPGX_EXPECTED_SNAPSHOT": "sha256:" + "1" * 64,
        "CLINPGX_EXPECTED_RELEASE_TAG": "data-clinpgx-core-test",
        "CLINPGX_EXPECTED_RUNTIME_DIGEST": "sha256:" + "2" * 64,
        "CLINPGX_RELEASE_MANIFEST_SHA256": "3" * 64,
        "CLINPGX_RELEASE_ARTIFACT_SHA256": "4" * 64,
        "CLINPGX_DATA_VOLUME": "clinpgx_data_test_fixture",
    }
    environment.update(pin_vars)

    if runtime_mode_source == "ambient":
        environment["CLINPGX_RUNTIME_MODE"] = "development"
    else:
        environment.pop("CLINPGX_RUNTIME_MODE", None)
        env_file = tmp_path / ".env"
        env_lines = [f"{k}={v}" for k, v in pin_vars.items()]
        env_lines.insert(0, "CLINPGX_RUNTIME_MODE=development")
        env_file.write_text("\n".join(env_lines) + "\n", encoding="utf-8")
        command.extend(["--env-file", str(env_file)])

    result = subprocess.run(  # noqa: S603 - the command is a fixed local Compose config check.
        [*command, "config", "--format", "json"],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    rendered = json.loads(result.stdout)

    assert (
        rendered["services"]["clinpgx_link"]["environment"]["CLINPGX_RUNTIME_MODE"] == "production"
    )
