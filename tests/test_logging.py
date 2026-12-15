import json
import subprocess
import sys
from pathlib import Path


def emit(path: Path, event: str, level: str = "INFO") -> str:
    code = "import sys, structlog; from app_logging import configure_logging; configure_logging(sys.argv[2], sys.argv[1]); structlog.get_logger(sys.argv[3]).info(sys.argv[4])"
    return subprocess.run(
        [sys.executable, "-c", code, str(path), level, "booknest", event],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def test_file_survives_process_restart(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "app.jsonl"
    first = json.loads(emit(path, "before-restart"))
    second = json.loads(emit(path, "after-restart"))
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert records == [first, second]
    assert [record["event"] for record in records] == [
        "before-restart",
        "after-restart",
    ]
    assert all(record["level"] == "info" for record in records)
    assert all(record["timestamp"].endswith("Z") for record in records)


def test_level_filters_stdout_and_file(tmp_path: Path) -> None:
    path = tmp_path / "app.jsonl"
    assert emit(path, "filtered-info", "ERROR") == ""
    assert path.read_text() == ""


def test_rotation(tmp_path: Path) -> None:
    path = tmp_path / "app.jsonl"
    code = "import logging, sys, structlog; from logging.handlers import RotatingFileHandler; from app_logging import configure_logging; configure_logging(sys.argv[2], sys.argv[1]); h = next(x for x in logging.getLogger(sys.argv[3]).handlers if isinstance(x, RotatingFileHandler)); assert h.maxBytes == 10 * 1024 * 1024 and h.backupCount == 4; h.maxBytes = 256; [structlog.get_logger(sys.argv[3]).info(sys.argv[4], index=i) for i in range(20)]"
    result = subprocess.run(
        [sys.executable, "-c", code, str(path), "INFO", "booknest", "rotation"],
        check=True,
        capture_output=True,
        text=True,
    )
    files = list(tmp_path.glob("app.jsonl*"))
    assert len(files) == 5
    records = [
        json.loads(line) for file in files for line in file.read_text().splitlines()
    ]
    assert any(record["index"] == 19 for record in records)
    assert not any(record["index"] == 0 for record in records)
    assert len(result.stdout.splitlines()) == 20
