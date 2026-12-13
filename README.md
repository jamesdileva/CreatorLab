# CreatorLab — Creator Reality Lab

Experimental AI creator ecosystem.

> Hypothesis: a simulated audience helps persistent fictional AI creators make
> better content for real human audiences, and real-world results calibrate
> the simulation.

Loop: Creator → idea → simulated audience (25 viewers) → ranking →
human approval → YouTube Short → analytics → reality-gap → calibration.

See `docs/architecture.md`, `docs/implementation-guide.md`, `docs/sprint-roadmap.md`.

## Quickstart

```powershell
# backend (port 8000)
pip install -r backend/requirements.txt
uvicorn app.main:app --reload --app-dir backend
# GET http://localhost:8000/health -> {"status":"ok"}

# seed Hank + Alex.exe (SQLite proto; Postgres via DATABASE_URL)
python scripts/seed_creators.py
# GET http://localhost:8000/api/creators

# frontend (port 5173)
npm --prefix frontend install
npm --prefix frontend run dev
# open http://localhost:5173/dashboard

# tests
python -m pytest backend/tests -v
```

Copy `.env.example` to `.env` and fill in values. Never commit `.env`.

## Run it (one command, Sprint 26.6 packaging)

```powershell
# from the repo root — backend (:8001) + frontend (:5173) against creatorlab.db
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 -Stop   # tear down

python scripts/doctor.py   # what's broken/missing? (deps, ffmpeg, voices, Ollama, DB, YouTube token, ports)
```

Notes:
- Backend defaults to **8001** in the launcher (8000 is often taken by other local
  dev servers); pass `-BackendPort 8000` to override. The launcher sets
  `DATABASE_URL` (SQLite), `YOUTUBE_REDIRECT_URI`, and `frontend/.env.local`
  (`VITE_API_URL`) consistently — manual runs must match all three.
- While testing, jot issues on the **`/qa` page** (tagged to an episode/creator,
  exportable as markdown) instead of keeping them in chat.
- Metrics ladder: `python scripts/collect_metrics.py` snapshots due YouTube
  videos on demand (the backend scheduler also sweeps every 15 min when
  `ENABLE_SCHEDULER` is set).

## Portable exe (Sprint 26.8, optional)

```powershell
powershell -ExecutionPolicy Bypass -File packaging/build_exe.ps1
# -> packaging/dist/CreatorLab/CreatorLab.exe (~815 MB, onedir bundle)
```

Double-click `CreatorLab.exe`: it creates `CreatorLabData/` next to itself
(SQLite DB, media, secrets), serves API + UI on `http://localhost:8001`
(browser auto-opens), and bundles the frontend, FFmpeg, and the three cast
Piper voices (Hank=ryan, Alex.exe=alan, Willow=amy). Crash/
Jessica voices and real-LLM script generation (Ollama + llama3.1:8b) stay
external; without Ollama the app runs on the deterministic stub. Flags:
`CreatorLab.exe --port 8002 --no-browser`. The bundle dir is gitignored —
build artifacts are never committed; `packaging/CreatorLab.spec` is the
reproducible recipe.

## MVP scope

- 2 fictional creators: Hank, Alex.exe (see `docs/creator-specs/`)
- Phase 12 expansion: Willow (12.1), Crash (12.2), Jessica (12.3)
- Versioned creator prompts (`creator_prompt_v1`, frozen) + `LLMProvider` abstraction
- Structured creator memory (canon/events/jokes) injected into generation
- YouTube Shorts, original episodic content
- 25-viewer synthetic audience, ranking before absolute prediction
- Human approval required for all publishes
- Reality-gap: Spearman/Kendall/top-k/directional accuracy

## Safety

No artificial engagement, no impersonation, no autonomous publishing in MVP.
Official YouTube Data API first. See `AGENTS.md`.
