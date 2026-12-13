"""CreatorLab portable launcher (PyInstaller entrypoint, Sprint 26.8).

Resolves a writable data dir, points the app at it (SQLite DB, media/,
secrets/, bundled frontend + Piper voices + ffmpeg), starts uvicorn in a
thread, waits for /health, then opens the browser. Also runnable unpackaged:
    python packaging/entry.py [--port 8001] [--no-browser]
"""
import argparse
import os
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path


def _port_free(host: str, port: int) -> bool:
    """True when nothing is listening on host:port (bind probe)."""
    with socket.socket() as sock:
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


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

    if not _port_free(args.host, args.port):
        print(f"ERROR: {args.host}:{args.port} is already in use.", file=sys.stderr)
        print("Another CreatorLab (likely the dev server) is probably running there.")
        print("Stop it with: powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 -Stop")
        print(f"Or run this exe on another port: CreatorLab.exe --port {args.port + 1} --no-browser")
        return 2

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
    healthy = False
    while time.time() < deadline:
        if not thread.is_alive():
            print(
                "ERROR: server thread exited during startup (see log above).",
                file=sys.stderr,
            )
            return 3
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as resp:
                if resp.status == 200:
                    healthy = True
                    break
        except Exception:  # noqa: BLE001 - poll until up or deadline
            time.sleep(0.5)
    if not healthy:
        print("WARNING: backend did not answer /health within 30s", file=sys.stderr)

    if not args.no_browser:
        # Only open the browser once the UI itself answers — a stale dev
        # server on this port would 404 /dashboard (seen in the wild).
        ui_ok = False
        try:
            with urllib.request.urlopen(f"{url}/dashboard", timeout=3) as resp:
                ui_ok = resp.status == 200
        except Exception:  # noqa: BLE001 - reported below
            ui_ok = False
        if ui_ok:
            import webbrowser

            webbrowser.open(f"{url}/dashboard")
        else:
            print(
                "WARNING: /dashboard did not answer — something else may be "
                f"serving on {url}. Open {url}/dashboard manually to check.",
                file=sys.stderr,
            )

    try:
        thread.join()
    except KeyboardInterrupt:
        server.should_exit = True
        thread.join(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
