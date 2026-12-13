"""Sprint 26.6 — scripts/doctor.py environment health check."""
import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

_DOCTOR_PATH = Path(__file__).resolve().parents[2] / "scripts" / "doctor.py"
_spec = importlib.util.spec_from_file_location("creatorlab_doctor", _DOCTOR_PATH)
doctor = importlib.util.module_from_spec(_spec)
sys.modules["creatorlab_doctor"] = doctor
_spec.loader.exec_module(doctor)


def test_check_voices_missing_and_present(tmp_path):
    result = doctor.check_voices(tmp_path)
    assert result["status"] == "warn"
    assert "missing" in result["detail"]

    for name in doctor.EXPECTED_VOICES:
        (tmp_path / f"{name}.onnx").write_bytes(b"x")
    result = doctor.check_voices(tmp_path)
    assert result["status"] == "pass"


def test_check_database_schema_states(tmp_path):
    db = tmp_path / "test.db"
    con = sqlite3.connect(db)
    con.execute("create table creators (id integer)")
    con.commit()
    con.close()
    result = doctor.check_database(db)
    assert result["status"] == "fail"
    assert "missing tables" in result["detail"]

    con = sqlite3.connect(db)
    for table in ("episodes", "published_videos", "qa_notes"):
        con.execute(f"create table {table} (id integer)")
    con.commit()
    con.close()
    result = doctor.check_database(db)
    assert result["status"] == "pass"
    assert "creators=0" in result["detail"]


def test_run_checks_shape():
    checks = doctor.run_checks()
    names = {c["name"] for c in checks}
    assert names == {
        "python",
        "dependencies",
        "ffmpeg",
        "piper voices",
        "ollama",
        "database",
        "youtube",
        "ports",
    }
    assert all(c["status"] in ("pass", "warn", "fail") for c in checks)
    assert all(c["detail"] for c in checks)


@pytest.mark.parametrize("missing", [False])
def test_check_ffmpeg_returns_status(missing):
    result = doctor.check_ffmpeg()
    assert result["name"] == "ffmpeg"
    assert result["status"] in ("pass", "fail")
