import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize(("mode", "status"), [("dev", 200), ("prod", 404)])
def test_openapi_modes(mode: str, status: int) -> None:
    code = "import json, sys; from pathlib import Path; from fastapi.testclient import TestClient; from main import app; assert app.openapi() == json.loads(Path(sys.argv[2]).read_text()); client = TestClient(app); assert [client.get(path).status_code for path in sys.argv[3:]] == [int(sys.argv[1])] * 3"
    env = dict(
        os.environ,
        APP_ENV=mode,
        DATABASE_URL="postgresql://snapshot@127.0.0.1:1/snapshot",
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(status),
            "docs/openapi.json",
            "/docs",
            "/redoc",
            "/openapi.json",
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
