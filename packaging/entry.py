"""CreatorLab portable launcher (PyInstaller entrypoint, Sprint 26.8).

Resolves a writable data dir, points the app at it (SQLite DB, media/,
secrets/, bundled frontend + Piper voices + ffmpeg), starts uvicorn in a
thread, waits for /health, then opens the browser. Also runnable unpackaged:
    python packaging/entry.py [--port 8001] [--no-browser]
"""
import argparse
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path


def _writable_data_dir(preferred: Path) -> Path:
    """Exe-adjacent CreatorLabData/ when writable, else %LOCALAPPDATA%."""
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        probe = preferred / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return preferred
    except OSError:
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CreatorLab"
        base.mkdir(parents=True, exist_ok=True)
        return base


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CreatorLab portable server")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    frozen = bool(getattr(sys, "frozen", False))
    if frozen:
        exe_dir = Path(sys.executable).resolve().parent
        bundle_root = Path(getattr(sys, "_MEIPASS"))
        frontend_dist = bundle_root / "frontend" / "dist"
        voice_dir = bundle_root / "media" / "voices" / "piper"
        ffmpeg_bin = bundle_root / "ffmpeg" / "bin"
        preferred_data = exe_dir / "CreatorLabData"
    else:
        repo_root = Path(__file__).resolve().parent.parent
        frontend_dist = repo_root / "frontend" / "dist"
        voice_dir = repo_root / "media" / "voices" / "piper"
        ffmpeg_bin = None
        preferred_data = repo_root / "CreatorLabData"
        sys.path.insert(0, str(repo_root / "backend"))

    data_dir = _writable_data_dir(preferred_data)
    os.chdir(data_dir)
    for sub in ("media/generated", "media/approved", "media/published", "secrets"):
        (data_dir / sub).mkdir(parents=True, exist_ok=True)

    os.environ.setdefault(
        "DATABASE_URL", f"sqlite:///{(data_dir / 'creatorlab.db').as_posix()}"
    )
    os.environ["YOUTUBE_REDIRECT_URI"] = (
        f"http://localhost:{args.port}/api/youtube/oauth/callback"
    )
    os.environ["CREATORLAB_SERVE_UI"] = "1"
    os.environ["CREATORLAB_FRONTEND_DIST"] = str(frontend_dist)
    os.environ["CREATORLAB_VOICE_DIR"] = str(voice_dir)
    os.environ["CREATORLAB_PIPER_INPROCESS"] = "1"
    if ffmpeg_bin is not None and ffmpeg_bin.is_dir():
        os.environ["PATH"] = f"{ffmpeg_bin};{os.environ.get('PATH', '')}"

    import uvicorn

    from app.main import app

    url = f"http://{args.host}:{args.port}"
    print(f"CreatorLab data dir: {data_dir}")
    print(f"Frontend dist: {frontend_dist} (exists={frontend_dist.is_dir()})")
    print(f"Serving on {url}  (Ctrl+C to stop)")

    server = uvicorn.Server(
        uvicorn.Config(app, host=args.host, port=args.port, log_level="info")
    )
    thread = threading.Thread(target=server.run, daemon=True, name="creatorlab")
    thread.start()

    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as resp:
                if resp.status == 200:
                    break
        except Exception:  # noqa: BLE001 - poll until up or deadline
            time.sleep(0.5)
    else:
        print("WARNING: backend did not answer /health within 30s", file=sys.stderr)

    if not args.no_browser:
        import webbrowser

        webbrowser.open(f"{url}/dashboard")

    try:
        thread.join()
    except KeyboardInterrupt:
        server.should_exit = True
        thread.join(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
