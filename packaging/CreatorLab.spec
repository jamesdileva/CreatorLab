# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the CreatorLab onedir bundle (Sprint 26.8).

Build from the repo root:  python -m PyInstaller --noconfirm --clean packaging/CreatorLab.spec
Bundles: backend app, built frontend (frontend/dist), cast Piper voices
(ryan/alan/amy + configs), staged ffmpeg/ffprobe + DLLs (packaging/stage/,
created by build_exe.ps1). Output: packaging/dist/CreatorLab/.
"""
import os

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))


def _p(*parts):
    return os.path.join(ROOT, *parts)


datas = [
    (_p("frontend", "dist"), "frontend/dist"),
    # prompt templates are read from disk at runtime (ai/prompts registry)
    (_p("backend", "app", "ai", "prompts"), "app/ai/prompts"),
    (_p("media", "voices", "piper", "en_US-ryan-medium.onnx"), "media/voices/piper"),
    (_p("media", "voices", "piper", "en_US-ryan-medium.onnx.json"), "media/voices/piper"),
    (_p("media", "voices", "piper", "en_GB-alan-medium.onnx"), "media/voices/piper"),
    (_p("media", "voices", "piper", "en_GB-alan-medium.onnx.json"), "media/voices/piper"),
    (_p("media", "voices", "piper", "en_US-amy-medium.onnx"), "media/voices/piper"),
    (_p("media", "voices", "piper", "en_US-amy-medium.onnx.json"), "media/voices/piper"),
]

# First-run seed (stage/seed/: db copy + render finals), staged by build_exe.ps1
_stage_seed = _p("packaging", "stage", "seed")
if os.path.isdir(_stage_seed):
    datas.append((_stage_seed, "seed"))
# bundled for the entrypoint's seed-if-empty fallback
datas.append((_p("scripts", "seed_creators.py"), "scripts"))

binaries = []
_stage_ffmpeg = _p("packaging", "stage", "ffmpeg", "bin")
if os.path.isdir(_stage_ffmpeg):
    for _f in sorted(os.listdir(_stage_ffmpeg)):
        binaries.append((os.path.join(_stage_ffmpeg, _f), "ffmpeg/bin"))

hiddenimports = collect_submodules("uvicorn") + [
    "sqlalchemy.dialects.sqlite",
    "PIL.Image",
    "PIL.ImageDraw",
    "PIL.ImageFont",
    "edge_tts",
    "aiohttp",
    "piper",
    "piper.voice",
    "piper.config",
    "piper_tts",
    "piper_tts.voice",
    "piper_tts.config",
]
try:
    _pip_datas, _pip_bins, _pip_hidden = collect_all("piper_tts")
    datas += _pip_datas
    binaries += _pip_bins
    hiddenimports += _pip_hidden
except Exception as _exc:  # noqa: BLE001 - spec must not die on optional collect
    print(f"collect_all(piper_tts) skipped: {_exc}")

a = Analysis(
    [_p("packaging", "entry.py")],
    pathex=[_p("backend")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        # safety net if analysis runs against a polluted environment
        "torch",
        "tensorflow",
        "pandas",
        "polars",
        "pyarrow",
        "cv2",
        "transformers",
        "sklearn",
        "altair",
        "yt_dlp",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CreatorLab",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="CreatorLab",
)
