"""CreatorLab doctor — stdlib-only environment health check (Sprint 26.6).

Run from the repo root:  python scripts/doctor.py [--json]
Exit code 1 when any check FAILs (warnings are non-fatal). No app imports —
safe to run before dependencies are installed.
"""
import argparse
import importlib.util
import json
import shutil
import socket
import sqlite3
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_VOICES = [
    "en_US-lessac-medium",
    "en_US-ryan-medium",
    "en_US-bryce-medium",
    "en_GB-alan-medium",
    "en_US-amy-medium",
    "en_US-joe-medium",
    "en_US-kristin-medium",
]
REQUIRED_MODULES = ["fastapi", "uvicorn", "sqlalchemy", "PIL", "pyttsx3", "edge_tts", "piper"]


def _check(name, status, detail):
    return {"name": name, "status": status, "detail": detail}


def check_python():
    v = sys.version_info
    detail = f"Python {v.major}.{v.minor}.{v.micro}"
    if (v.major, v.minor) >= (3, 12):
        return _check("python", "pass", detail)
    return _check("python", "warn", f"{detail} (project targets 3.12+)")


def check_dependencies():
    missing = [m for m in REQUIRED_MODULES if importlib.util.find_spec(m) is None]
    if missing:
        return _check(
            "dependencies",
            "fail",
            f"missing: {', '.join(missing)} — run: pip install -r backend/requirements.txt",
        )
    return _check("dependencies", "pass", f"all {len(REQUIRED_MODULES)} imports OK")


def check_ffmpeg():
    missing = [x for x in ("ffmpeg", "ffprobe") if shutil.which(x) is None]
    if missing:
        return _check("ffmpeg", "fail", f"not on PATH: {', '.join(missing)}")
    return _check("ffmpeg", "pass", "ffmpeg + ffprobe on PATH")


def check_voices(voice_dir=None):
    voice_dir = Path(voice_dir) if voice_dir else ROOT / "media" / "voices" / "piper"
    missing = [
        n for n in EXPECTED_VOICES if not (voice_dir / f"{n}.onnx").is_file()
    ]
    if missing:
        return _check(
            "piper voices",
            "warn",
            f"missing {len(missing)}/{len(EXPECTED_VOICES)}: {', '.join(missing)} "
            "(download from huggingface.co/rhasspy/piper-voices into media/voices/piper/)",
        )
    return _check("piper voices", "pass", f"all {len(EXPECTED_VOICES)} voice models present")


def check_ollama(base_url="http://localhost:11434"):
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=3) as resp:
            models = {m.get("name", "") for m in json.loads(resp.read().decode()).get("models", [])}
    except Exception as exc:  # noqa: BLE001 - doctor reports, never crashes
        return _check("ollama", "warn", f"unreachable at {base_url} ({exc}); "
                                         "LLM generation will fail until it runs")
    if "llama3.1:8b" in models:
        return _check("ollama", "pass", "llama3.1:8b available")
    return _check_out_ollama_missing(models)


def _check_out_ollama_missing(models):
    return _check(
        "ollama",
        "warn",
        f"llama3.1:8b not pulled (have: {', '.join(sorted(models)[:4]) or 'none'}) — "
        "run: ollama pull llama3.1:8b",
    )


def check_database(db_path=None):
    db_path = Path(db_path) if db_path else ROOT / "creatorlab.db"
    if not db_path.is_file():
        return _check("database", "fail", f"{db_path} not found — seed with: python scripts/seed_creators.py (or start the backend once)")
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        tables = {
            r[0] for r in con.execute("select name from sqlite_master where type='table'")
        }
        needed = {"creators", "episodes", "published_videos", "qa_notes"}
        missing = needed - tables
        if missing:
            return _check("database", "fail", f"missing tables: {', '.join(sorted(missing))} — start the backend once to create schema")
        counts = {
            t: con.execute(f"select count(*) from {t}").fetchone()[0]
            for t in ("creators", "episodes", "published_videos")
        }
        con.close()
    except sqlite3.Error as exc:
        return _check("database", "fail", f"cannot read {db_path}: {exc}")
    return _check(
        "database",
        "pass",
        "creators={creators} episodes={episodes} published={published_videos}".format(**counts),
    )


def check_youtube(root=None):
    root = Path(root) if root else ROOT
    token = root / "secrets" / "youtube_tokens.json"
    if not token.is_file():
        return _check("youtube", "warn", "no OAuth token (secrets/youtube_tokens.json) — uploads disabled until consent")
    # Age heuristic: Testing-mode refresh tokens die ~7 days after consent.
    db_path = root / "creatorlab.db"
    if db_path.is_file():
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            row = con.execute(
                "select last_sync from youtube_accounts order by id desc limit 1"
            ).fetchone()
            con.close()
            if row and row[0]:
                last = datetime.fromisoformat(str(row[0]).replace(" ", "T"))
                if last.tzinfo is None:
                    last = last.replace(tzinfo=timezone.utc)
                age_days = (datetime.now(timezone.utc) - last).total_seconds() / 86400
                if age_days > 6:
                    return _check(
                        "youtube",
                        "warn",
                        f"token last synced {age_days:.0f}d ago — likely expired (Testing-mode 7-day limit); re-consent via /youtube page",
                    )
        except (sqlite3.Error, ValueError):
            pass
    return _check("youtube", "pass", "OAuth token present and recently synced")


def _port_open(port, host="127.0.0.1"):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def check_ports(backend_port=8001, frontend_port=5173):
    states = []
    if _port_open(backend_port):
        states.append(f"backend :{backend_port} running")
    if _port_open(frontend_port):
        states.append(f"frontend :{frontend_port} running")
    if not states:
        return _check("ports", "warn", "nothing running — start with: powershell -File scripts/dev.ps1")
    return _check("ports", "pass", "; ".join(states))


def run_checks():
    return [
        check_python(),
        check_dependencies(),
        check_ffmpeg(),
        check_voices(),
        check_ollama(),
        check_database(),
        check_youtube(),
        check_ports(),
    ]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CreatorLab environment doctor")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = parser.parse_args(argv)
    checks = run_checks()
    if args.json:
        print(json.dumps({"checks": checks}, indent=2))
    else:
        marks = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
        for c in checks:
            print(f"[{marks[c['status']]}] {c['name']:<15} {c['detail']}")
        fails = sum(1 for c in checks if c["status"] == "fail")
        warns = sum(1 for c in checks if c["status"] == "warn")
        print(f"\n{len(checks) - fails - warns} pass, {warns} warn, {fails} fail")
    return 1 if any(c["status"] == "fail" for c in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())
