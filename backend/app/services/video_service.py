"""Simple video renderer — first real video artifacts (roadmap Sprint 5.1).

Storytelling first, not photorealism: character cards + offline TTS voice +
SRT captions + FFmpeg Ken Burns assembly into a 9:16 Short. Every
intermediate artifact is kept for debugging (guide §11).

Character visuals come from the Sprint 5.2 identity renderer.
"""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from ..models.creator import Creator
from ..models.episode import Episode, EpisodeStatus
from ..models.render import AssetKind, Render, RenderStatus, SceneAsset
from ..models.scene import Scene
from .character_service import identity_for_creator, render_identity_card, render_portrait

WIDTH, HEIGHT, FPS = 1080, 1920, 30
MIN_DURATION = 15.0  # Shorts verification window: 15-45s
MAX_DURATION = 45.0
SCENE_LEAD = 0.4  # silence before narration starts
SCENE_TAIL = 0.4  # hold after narration ends
FONT_PATH = r"C:\Windows\Fonts\arial.ttf"


def render_episode_identity_preview(identity) -> Path:
    """Identity preview portrait under media/portraits/ (Sprint 5.2)."""
    folder = Path("media/portraits") / f"creator_{identity.creator_id}_{identity.version}"
    return render_portrait(identity, folder / "portrait.png")


class VideoError(RuntimeError):
    """Raised when rendering fails (TTS, FFmpeg, or duration bounds)."""


def _ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe is None:
        raise VideoError("ffmpeg not found on PATH")
    return exe


def _ffprobe() -> str:
    exe = shutil.which("ffprobe")
    if exe is None:
        raise VideoError("ffprobe not found on PATH")
    return exe


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def synthesize_speech(
    text: str, wav_path: Path, rate: int = 175, voice_id: str | None = None
) -> Path:
    """Offline TTS (SAPI on Windows). Raises VideoError when no engine works."""
    try:
        import pyttsx3
    except ImportError as exc:
        raise VideoError("pyttsx3 is not installed") from exc
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", rate)
        if voice_id:
            engine.setProperty("voice", voice_id)
        engine.save_to_file(text, str(wav_path))
        engine.runAndWait()
        engine.stop()
    except Exception as exc:
        raise VideoError(f"TTS synthesis failed: {exc}") from exc
    if not wav_path.is_file() or wav_path.stat().st_size == 0:
        raise VideoError("TTS produced no audio file")
    return wav_path


def make_scene_card(
    title: str,
    subtitle: str,
    png_path: Path,
    index: int = 0,
    total: int = 1,
    series_name: str = "",
) -> Path:
    """Stylized 9:16 title card (character art lands in Sprint 5.2)."""
    hue_shift = (index * 37) % 60
    top = (24 + hue_shift // 3, 32, 54)
    bottom = (12, 16, 30)
    img = Image.new("RGB", (WIDTH, HEIGHT), top)
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line(
            [(0, y), (WIDTH, y)],
            fill=tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3)),
        )
    draw.rectangle([60, 760, WIDTH - 60, 770], fill=(255, 200, 80))
    _wrapped(draw, title or f"Scene {index + 1}", 920, 820, _font(84))
    _wrapped(draw, subtitle, 920, 1150, _font(44))
    footer = f"{series_name}  ·  scene {index + 1}/{total}" if series_name else f"scene {index + 1}/{total}"
    draw.text((90, HEIGHT - 220), footer, font=_font(36), fill=(200, 200, 200))
    img.save(png_path)
    return png_path


def _wrapped(
    draw: ImageDraw.ImageDraw, text: str, width: int, y: int, font, fill=(245, 245, 245)
) -> None:
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    for i, ln in enumerate(lines[:8]):
        draw.text((90, y + i * 105), ln, font=font, fill=fill)


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        [_ffprobe(), "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        raise VideoError(f"ffprobe failed on {path.name}: {out.stderr.strip()}")
    try:
        return float(out.stdout.strip())
    except ValueError as exc:
        raise VideoError(f"ffprobe returned no duration for {path.name}") from exc


def _srt_timestamp(seconds: float) -> str:
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments: list[tuple[float, float, str]], path: Path) -> Path:
    lines = []
    for i, (start, end, text) in enumerate(segments, start=1):
        lines.append(f"{i}\n{_srt_timestamp(start)} --> {_srt_timestamp(end)}\n{text}\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


_CUE_MAX_CHARS = 90  # a run-on sentence longer than this is split on words


def _sentence_cues(
    text: str, start: float, end: float
) -> list[tuple[float, float, str]]:
    """Split narration into sentence cues timed across the audio window.

    One giant cue per scene overflows the libass canvas (only the last lines
    stay visible), so each sentence becomes its own cue, weighted by length.
    Cues never extend past `end`, the real end of the narration audio.
    """
    pieces: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        sentence = sentence.strip()
        if not sentence:
            continue
        while len(sentence) > _CUE_MAX_CHARS:
            cut = sentence.rfind(" ", 0, _CUE_MAX_CHARS)
            if cut <= 0:
                cut = _CUE_MAX_CHARS
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        pieces.append(sentence)
    if not pieces:
        return []
    window = max(end - start, 0.1)
    total = sum(len(p) for p in pieces) or 1
    cues: list[tuple[float, float, str]] = []
    cursor = start
    for piece in pieces:
        cue_end = cursor + window * len(piece) / total
        cues.append((cursor, cue_end, piece))
        cursor = cue_end
    cues[-1] = (cues[-1][0], end, cues[-1][2])
    return cues


def _run_ffmpeg(args: list[str], label: str) -> None:
    out = subprocess.run(args, capture_output=True, text=True)
    if out.returncode != 0:
        raise VideoError(f"ffmpeg {label} failed: {out.stderr.strip()[-800:]}")


def _scene_clip(card: Path, wav: Path, duration: float, out_path: Path) -> None:
    frames = max(1, int(duration * FPS))
    vf = (
        "[0:v]scale=2160:3840,"
        f"zoompan=z='min(1+0.0012*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}[v]"
    )
    _run_ffmpeg(
        [
            _ffmpeg(), "-y",
            "-i", str(card),
            "-i", str(wav),
            "-filter_complex", vf,
            "-map", "[v]", "-map", "1:a",
            # narration starts after SCENE_LEAD of silence, matching caption math
            "-af", f"adelay={int(SCENE_LEAD * 1000)}:all=1,apad",
            "-t", f"{duration:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "1",
            str(out_path),
        ],
        f"scene clip {out_path.name}",
    )


def _concat(clips: list[Path], list_path: Path, out_path: Path) -> None:
    list_path.write_text(
        "".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), encoding="utf-8"
    )
    _run_ffmpeg(
        [_ffmpeg(), "-y", "-f", "concat", "-safe", "0",
         "-i", str(list_path), "-c", "copy", str(out_path)],
        "concat",
    )


def _burn_subtitles(video_in: Path, srt: Path, out_path: Path) -> None:
    srt_escaped = srt.as_posix().replace(":", r"\:")
    style = (
        "FontName=Arial,FontSize=14,PrimaryColour=&HFFFFFF,"
        "OutlineColour=&H80000000,BorderStyle=1,Outline=2,MarginV=12"
    )
    _run_ffmpeg(
        [
            _ffmpeg(), "-y", "-i", str(video_in),
            "-vf", f"subtitles='{srt_escaped}':force_style='{style}'",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            str(out_path),
        ],
        "subtitle burn-in",
    )


def render_short(
    scenes: list[dict],
    out_dir: Path,
    voice_id: str | None = None,
    rate: int = 175,
    series_name: str = "",
    identity=None,
    episode_id: int | None = None,
) -> dict:
    """Render scenes [{title, text}] into a 15-45s Short. Returns the manifest."""
    if not scenes:
        raise VideoError("no scenes to render")
    out_dir.mkdir(parents=True, exist_ok=True)

    planned: list[dict] = []
    for i, scene in enumerate(scenes):
        text = (scene.get("text") or "").strip()
        if not text:
            raise VideoError(f"scene {i + 1} has no narration text")
        wav = out_dir / f"scene_{i + 1:02d}.wav"
        synthesize_speech(text, wav, rate=rate, voice_id=voice_id)
        audio_dur = probe_duration(wav)
        card = out_dir / f"scene_{i + 1:02d}.png"
        teaser = text[:60]
        if len(text) > 60:  # never cut a word in half on the card
            teaser = teaser[: teaser.rfind(" ")].rstrip(" ,:.") + "…"
        if identity is not None:
            render_identity_card(
                identity,
                scene.get("title") or f"Scene {i + 1}",
                # short teaser only — the full narration lives in the burned
                # sentence captions; a long preview collides with them
                teaser,
                card,
            )
            card_version = getattr(identity, "version", "identity-v1")
        else:
            make_scene_card(
                scene.get("title") or f"Scene {i + 1}",
                teaser,
                card,
                index=i,
                total=len(scenes),
                series_name=series_name,
            )
            card_version = "card-v1"
        planned.append(
            {"title": scene.get("title") or f"Scene {i + 1}", "text": text,
             "wav": wav, "card": card, "duration": audio_dur + SCENE_LEAD + SCENE_TAIL,
             "audio_dur": audio_dur}
        )

    total = sum(s["duration"] for s in planned)
    if total < MIN_DURATION:
        planned[-1]["duration"] += MIN_DURATION - total
        total = MIN_DURATION
    if total > MAX_DURATION:
        raise VideoError(
            f"planned duration {total:.1f}s exceeds {MAX_DURATION:.0f}s limit; "
            "shorten the script"
        )

    clips: list[Path] = []
    segments: list[tuple[float, float, str]] = []
    cursor = 0.0
    for i, scene in enumerate(planned):
        clip = out_dir / f"clip_{i + 1:02d}.mp4"
        _scene_clip(scene["card"], scene["wav"], scene["duration"], clip)
        clips.append(clip)
        # narration occupies [lead, lead + audio] within the clip; captions
        # must never run past the actual audio end (padded tails stay quiet)
        segments.extend(
            _sentence_cues(
                scene["text"],
                cursor + SCENE_LEAD,
                cursor + SCENE_LEAD + scene["audio_dur"],
            )
        )
        cursor += scene["duration"]

    joined = out_dir / "joined.mp4"
    _concat(clips, out_dir / "concat.txt", joined)
    srt = write_srt(segments, out_dir / "captions.srt")
    final = out_dir / "final.mp4"
    _burn_subtitles(joined, srt, final)
    final_duration = probe_duration(final)

    manifest = {
        "version": "short-renderer-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "voice_id": voice_id,
        "rate": rate,
        "card_version": card_version,
        "episode_id": episode_id,
        "total_duration": round(final_duration, 2),
        "scenes": [
            {
                "title": s["title"],
                "text": s["text"],
                "wav": s["wav"].name,
                "card": s["card"].name,
                "duration": round(s["duration"], 2),
            }
            for s in planned
        ],
        "captions": srt.name,
        "video": final.name,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def _episode_scenes(db: Session, episode: Episode) -> list[dict]:
    rows = (
        db.query(Scene)
        .filter(Scene.episode_id == episode.id)
        .order_by(Scene.scene_number)
        .all()
    )
    if rows:
        scenes = [
            {"title": r.title or f"Scene {r.scene_number}",
             "text": r.direction or episode.premise}
            for r in rows
        ]
        # narration prefers the scene direction; fall back to script lines
        if episode.script.strip():
            chunks = [c.strip() for c in episode.script.split("\n") if c.strip()]
            for i, scene in enumerate(scenes):
                if i < len(chunks):
                    scene["text"] = chunks[i]
        return scenes
    text = episode.script.strip() or episode.premise.strip()
    if not text:
        raise VideoError("episode has no scenes and no script/premise to narrate")
    return [{"title": episode.title, "text": text}]


def render_episode_video(
    db: Session,
    episode_id: int,
    voice_id: str | None = None,
    rate: int = 175,
    base_dir: Path | str = "media/generated",
) -> dict:
    """Full pipeline for one episode: scenes -> audio/cards/captions -> Short."""
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise VideoError("episode not found")
    rows = (
        db.query(Scene)
        .filter(Scene.episode_id == episode_id)
        .order_by(Scene.scene_number)
        .all()
    )
    if rows:
        scenes = [
            {"title": r.title or f"Scene {r.scene_number}", "text": r.direction or episode.premise}
            for r in rows
        ]
        # narration prefers the scene direction; fall back to episode script chunks
        if episode.script.strip():
            chunks = [c.strip() for c in episode.script.split("\n") if c.strip()]
            for i, scene in enumerate(scenes):
                if i < len(chunks):
                    scene["text"] = chunks[i]
    else:
        text = episode.script.strip() or episode.premise.strip()
        if not text:
            raise VideoError("episode has no scenes and no script/premise to narrate")
        scenes = [{"title": episode.title, "text": text}]

    episode.status = EpisodeStatus.RENDERING
    db.commit()

    identity = None
    try:
        creator = db.get(Creator, episode.creator_id)
        if creator is not None and creator.active:
            identity = identity_for_creator(db, creator)
    except Exception:
        identity = None  # identity is optional; fall back to plain cards

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = Path(base_dir) / f"episode_{episode_id}" / stamp
    try:
        manifest = render_short(
            scenes, out_dir, voice_id=voice_id, rate=rate,
            series_name=f"episode {episode.episode_number}",
            identity=identity,
        )
    except Exception:
        episode.status = EpisodeStatus.REVIEW
        db.commit()
        raise
    manifest["episode_id"] = episode_id
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    episode.status = EpisodeStatus.READY
    db.commit()
    return manifest


# ---------- Sprint 5.3: approval gate + tracked pipeline ----------


def approve_episode(db: Session, episode_id: int) -> Episode:
    """Human approval gate: renders only run on APPROVED episodes (arch §5.6)."""
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise VideoError("episode not found")
    if episode.status in (EpisodeStatus.PUBLISHED, EpisodeStatus.ARCHIVED):
        raise VideoError(f"cannot approve an episode in status {episode.status.value}")
    episode.status = EpisodeStatus.APPROVED
    db.commit()
    db.refresh(episode)
    return episode


def reject_episode(db: Session, episode_id: int) -> Episode:
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise VideoError("episode not found")
    if episode.status in (EpisodeStatus.PUBLISHED, EpisodeStatus.ARCHIVED):
        raise VideoError(f"cannot reject an episode in status {episode.status.value}")
    episode.status = EpisodeStatus.REVIEW
    db.commit()
    db.refresh(episode)
    return episode


def render_episode_pipeline(
    db: Session,
    episode_id: int,
    voice_id: str | None = None,
    rate: int = 175,
    base_dir: Path | str = "media/generated",
) -> Render:
    """Episode -> scenes -> assets -> voice -> captions -> render, all recorded.

    Requires APPROVED status; records a Render row and per-stage SceneAsset rows.
    """
    episode = db.get(Episode, episode_id)
    if episode is None:
        raise VideoError("episode not found")
    if episode.status != EpisodeStatus.APPROVED:
        raise VideoError("episode must be approved before rendering")

    render = Render(episode_id=episode_id, status=RenderStatus.RENDERING.value,
                    voice_id=voice_id or "")
    db.add(render)
    db.flush()
    render_id = render.id
    episode.status = EpisodeStatus.RENDERING
    db.commit()

    scenes = _episode_scenes(db, episode)
    identity = None
    creator = db.get(Creator, episode.creator_id)
    if creator is not None and creator.active:
        identity = identity_for_creator(db, creator)

        out_dir = Path(base_dir) / f"episode_{episode_id}" / f"render_{render_id}"
        try:
            manifest = render_short(
                scenes, out_dir, voice_id=voice_id, rate=rate,
                series_name=f"episode {episode.episode_number}",
                identity=identity, episode_id=episode_id,
            )
        except Exception as exc:
            render = db.get(Render, render_id)
            render.status = RenderStatus.FAILED.value
            render.error = str(exc)[:500]
            episode.status = EpisodeStatus.REVIEW
            db.commit()
            raise

        render = db.get(Render, render_id)
        render.artifact_dir = str(out_dir)
        render.total_duration = manifest["total_duration"]
        render.card_version = manifest.get("card_version", "card-v1")
        render.identity_version = (identity.version if identity else "")
        for i, scene in enumerate(manifest["scenes"], start=1):
            db.add(SceneAsset(render_id=render.id, scene_number=i,
                              kind=AssetKind.CARD.value,
                              path=(out_dir / scene["card"]).as_posix(),
                              duration=scene["duration"]))
            db.add(SceneAsset(render_id=render.id, scene_number=i,
                              kind=AssetKind.VOICE.value,
                              path=(out_dir / scene["wav"]).as_posix()))
        db.add(SceneAsset(render_id=render.id, kind=AssetKind.CAPTIONS.value,
                          path=(out_dir / manifest["captions"]).as_posix()))
        db.add(SceneAsset(render_id=render.id, kind=AssetKind.VIDEO.value,
                          path=(out_dir / manifest["video"]).as_posix(),
                          duration=manifest["total_duration"]))
        db.add(SceneAsset(render_id=render.id, kind=AssetKind.MANIFEST.value,
                          path=(out_dir / "manifest.json").as_posix()))
        render.status = RenderStatus.READY.value
        episode.status = EpisodeStatus.READY
        db.commit()
        db.refresh(render)
        return render
