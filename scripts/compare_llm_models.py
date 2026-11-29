"""A/B compare Ollama models for episode script quality (Sprint 26.1).

Generates the same draft-only episode for each seeded series with each model
(provider=ollama, episode_prompt_v3, variant 0) and writes one immutable
experiment record under docs/experiments/EXPERIMENT-XXXX.md with all drafts
side by side. Nothing is persisted to the app DB (draft_only=true).

Usage (repo root, backend running):
    python scripts/compare_llm_models.py llama3.2 qwen2.5:7b
    python scripts/compare_llm_models.py --list            # ollama list instead
    python scripts/compare_llm_models.py --variant 3 qwen2.5:7b
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "http://127.0.0.1:8000"
EXPERIMENTS_DIR = Path(__file__).resolve().parent.parent / "docs" / "experiments"


def _get(path: str) -> dict | list:
    with urllib.request.urlopen(BASE + path) as resp:
        return json.loads(resp.read())


def _post(path: str, payload: dict) -> tuple[int, dict | str]:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read())
        except ValueError:
            return exc.code, exc.read().decode(errors="replace")


def series_slugs() -> dict[int, str]:
    """The three seeded calibration series, keyed by id."""
    creators = {c["slug"]: c["id"] for c in _get("/api/creators")}
    out: dict[int, str] = {}
    for s in _get("/api/series"):
        slug = next(
            (k for k, v in creators.items() if v == s["creator_id"]), f"creator{s['creator_id']}"
        )
        if slug in ("hank", "alex-exe", "willow"):
            out[s["id"]] = slug
    return out


def next_experiment_number() -> int:
    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    numbers = [0]
    for p in EXPERIMENTS_DIR.glob("EXPERIMENT-*.md"):
        m = re.match(r"EXPERIMENT-(\d+)", p.name)
        if m:
            numbers.append(int(m.group(1)))
    return max(numbers) + 1


def run(models: list[str], variant: int, prompt_version: str) -> dict:
    results: dict[str, list[dict]] = {}
    for model in models:
        rows = []
        for series_id, slug in series_slugs().items():
            row: dict = {"series": slug}
            for attempt in (1, 2):  # local models are flaky, not deterministic
                t0 = time.perf_counter()
                status, body = _post(f"/api/series/{series_id}/generate-episode", {
                    "variant": variant,
                    "provider": "ollama",
                    "model": model,
                    "prompt_version": prompt_version,
                    "draft_only": True,
                })
                elapsed = time.perf_counter() - t0
                if status == 502 and attempt == 1:
                    print(f"  {model} / {slug}: parse failed, retrying once")
                    continue
                break
            row["http"] = status
            row["seconds"] = round(elapsed, 1)
            row["attempts"] = attempt
            if isinstance(body, dict) and "draft" in body:
                script = body["draft"]["script"]
                words = len(script.split())
                hook = script.strip().split(". ")[0][:80]
                row.update({
                    "ok": True,
                    "model_reported": body.get("model"),
                    "evaluation": body.get("evaluation_status"),
                    "issues": [i["code"] for i in body.get("issues", [])],
                    "words": words,
                    "premise": body["draft"]["premise"],
                    "script": script,
                })
            else:
                detail = body.get("detail", body) if isinstance(body, dict) else body
                row.update({"ok": False, "error": str(detail)[:300]})
            rows.append(row)
            print(f"  {model} / {slug}: {'ok' if row.get('ok') else 'FAILED'} "
                  f"({row.get('seconds')}s, {row.get('words', '-')} words, "
                  f"{row.get('evaluation', row.get('error', ''))[:60]})"
                  + (" [retried]" if row.get("attempts", 1) > 1 else ""))
        results[model] = rows
    return results


def write_record(results: dict, variant: int, prompt_version: str) -> Path:
    n = next_experiment_number()
    path = EXPERIMENTS_DIR / f"EXPERIMENT-{n:04d}.md"
    now = datetime.now(timezone.utc).isoformat()
    lines = [
        f"# EXPERIMENT-{n:04d} — Ollama model comparison (episode scripts)",
        "",
        f"- date: {now}",
        f"- provider: ollama (local) | prompt_version: {prompt_version} | variant: {variant}",
        "- method: draft_only generate-episode per seeded series (hank/alex-exe/willow);"
        " nothing persisted to the app DB",
        "- decision: human judge picks the winner; winner recorded below after review",
        "",
        "## Summary",
        "",
        "| model | ok | words (h/a/w) | eval | seconds |",
        "|---|---|---|---|---|",
    ]
    for model, rows in results.items():
        words = "/".join(str(r.get("words", "-")) for r in rows)
        evals = ",".join(str(r.get("evaluation", r.get("error", "?"))[:12]) for r in rows)
        secs = ",".join(str(r.get("seconds")) for r in rows)
        oks = sum(1 for r in rows if r.get("ok"))
        lines.append(f"| {model} | {oks}/3 | {words} | {evals} | {secs} |")
    for model, rows in results.items():
        lines += ["", f"## {model}", ""]
        for r in rows:
            lines.append(f"### {r['series']} ({r['seconds']}s)")
            if r.get("ok"):
                lines += [
                    f"- words: {r['words']} | evaluation: {r['evaluation']} "
                    f"| issues: {', '.join(r['issues']) or 'none'}",
                    f"- premise: {r['premise']}",
                    "",
                    "```text",
                    r["script"].strip(),
                    "```",
                    "",
                ]
            else:
                lines += ["- FAILED: " + r["error"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", help="Ollama model names to compare")
    parser.add_argument("--list", action="store_true", help="run `ollama list` and exit")
    parser.add_argument("--variant", type=int, default=0)
    parser.add_argument("--prompt", default="episode_prompt_v3")
    args = parser.parse_args()

    if args.list or not args.models:
        print(subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout)
        if not args.models:
            print("pass model names: python scripts/compare_llm_models.py MODEL [MODEL...]")
            return

    print(f"comparing {args.models} (variant {args.variant}, prompt {args.prompt}) ...")
    results = run(args.models, args.variant, args.prompt)
    path = write_record(results, args.variant, args.prompt)
    print(f"\nexperiment record: {path}")


if __name__ == "__main__":
    main()
