import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


def copy_script(root: Path) -> Path:
    deploy = root / "deploy"
    deploy.mkdir()
    script = deploy / "deploy.sh"
    shutil.copyfile("deploy/deploy.sh", script)
    return script


@pytest.mark.parametrize("tag", ["latest", "sha-short", "sha-" + "g" * 40])
def test_invalid_tag(tmp_path: Path, tag: str) -> None:
    script = copy_script(tmp_path)
    result = subprocess.run(["sh", str(script), tag], capture_output=True, text=True)
    assert result.returncode != 0
    assert "Invalid image tag" in result.stdout


def test_http_url_rejected(tmp_path: Path) -> None:
    script = copy_script(tmp_path)
    (script.parent / ".env").write_text(
        "APP_TAG=sha-" + "1" * 40 + "\nPUBLIC_URL=http://booknest.example\n"
    )
    result = subprocess.run(
        ["sh", str(script), "sha-" + "2" * 40], capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "PUBLIC_URL must use HTTPS" in result.stdout


def wrong_image(*args: object, **kwargs: object) -> str:
    return "unexpected-image\n"


def test_wrong_image_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "check_deployment.py",
            "test-container",
            "expected-image",
            "https://booknest.example",
        ],
    )
    monkeypatch.setattr(subprocess, "check_output", wrong_image)
    with pytest.raises(SystemExit, match="Unexpected container image tag"):
        runpy.run_path("deploy/check_deployment.py", run_name="__main__")
