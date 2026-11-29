"""Sprint 5.1 — video renderer: cards, captions, FFmpeg assembly, episode render."""
import json
import subprocess

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.services import video_service
from app.services.video_service import (
    MAX_DURATION,
    MIN_DURATION,
    SCENE_LEAD,
    VideoError,
    _sentence_cues,
    make_scene_card,
    probe_duration,
    render_episode_video,
    render_short,
    write_srt,
)

test_engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def _override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(tmp_path, monkeypatch):
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = _override_db
    media = tmp_path / "media"
    monkeypatch.chdir(tmp_path)
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def _sine_wav(path, seconds=5.0):
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i",
            f"sine=frequency=440:duration={seconds}",
            "-ar", "44100", "-ac", "1", str(path),
        ],
        capture_output=True,
        check=True,
    )
    return path


def test_scene_card_dimensions(tmp_path):
    png = tmp_path / "card.png"
    make_scene_card("Hank sees advertisement", "wide shot of the barn", png, 0, 3)
    assert png.is_file()
    from PIL import Image

    with Image.open(png) as img:
        assert img.size == (1080, 1920)


def test_srt_format(tmp_path):
    srt = write_srt([(0.4, 2.5, "hello"), (2.5, 4.0, "world")], tmp_path / "c.srt")
    text = srt.read_text()
    assert "00:00:00,400 --> 00:00:02,500" in text
    assert "hello" in text and "world" in text


def test_probe_duration(tmp_path):
    wav = _sine_wav(tmp_path / "tone.wav", seconds=2.0)
    assert probe_duration(wav) == pytest.approx(2.0, abs=0.1)


def test_sentence_cues_split_and_timing():
    text = "First sentence. Second one is a bit longer! Third asks: will it work?"
    cues = _sentence_cues(text, 0.4, 5.4)
    assert len(cues) == 3
    # every cue inside the narration window, in order, ending exactly at it
    assert cues[0][0] == pytest.approx(0.4)
    for (s, e, t) in cues:
        assert 0.4 <= s < e <= 5.4
        assert t
    assert cues[-1][1] == pytest.approx(5.4)
    assert [c[2] for c in cues] == [
        "First sentence.", "Second one is a bit longer!", "Third asks: will it work?",
    ]


def test_sentence_cues_split_runon_sentences():
    text = "word " * 60 + "end. Short one after."
    cues = _sentence_cues(text, 0.0, 10.0)
    texts = [c[2] for c in cues]
    assert len(cues) >= 3  # the run-on is split into word chunks
    assert all(len(t) <= 95 for t in texts)
    assert texts[-1] == "Short one after."
    assert cues[-1][1] == pytest.approx(10.0)


def test_scene_clip_delays_audio(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(video_service, "_run_ffmpeg", lambda args, label: calls.append(args))
    card = tmp_path / "card.png"
    make_scene_card("title", "text", card, 0, 1)
    wav = _sine_wav(tmp_path / "tone.wav", seconds=1.0)
    video_service._scene_clip(card, wav, 2.0, tmp_path / "clip.mp4")
    args = calls[0]
    af = args[args.index("-af") + 1]
    assert f"adelay={int(SCENE_LEAD * 1000)}" in af
    assert "apad" in af


def test_render_short_sentence_cues(tmp_path, monkeypatch):
    """Captions are sentence-level cues inside each scene's real audio window."""
    monkeypatch.setattr(
        video_service,
        "synthesize_speech",
        lambda text, wav_path, **kw: _sine_wav(wav_path, seconds=5.0),
    )
    out = tmp_path / "short"
    script = (
        "Hank finds Old Red dead at dawn. He tries the key twice. "
        "The engine coughs once and catches. Hank smiles anyway."
    )
    manifest = render_short([{"title": "dawn", "text": script}], out)
    srt = (out / "captions.srt").read_text()
    cues = []
    for block in srt.strip().split("\n\n"):
        lines = block.strip().split("\n")
        stamp, text = lines[1], "\n".join(lines[2:])
        start_s, end_s = stamp.split(" --> ")
        cues.append((start_s, end_s, text))
    assert len(cues) == 4  # one cue per sentence, not one giant cue
    assert all(len(c[2]) < 100 for c in cues)
    assert "Hank finds Old Red dead at dawn." in cues[0][2]
    # last cue ends within the audio window (lead + 5s audio), not padded tail
    assert cues[-1][1] <= "00:00:05,500"
    assert manifest["total_duration"] >= MIN_DURATION


def test_render_short_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(
        video_service,
        "synthesize_speech",
        lambda text, wav_path, **kw: _sine_wav(wav_path, seconds=5.0),
    )
    out = tmp_path / "short"
    manifest = render_short(
        [
            {"title": "The breakdown", "text": "Hank finds Old Red dead at dawn."},
            {"title": "The repair", "text": "Hank fixes it with baling wire."},
            {"title": "The delivery", "text": "Old Red makes it, barely."},
        ],
        out,
    )
    final = out / "final.mp4"
    assert final.is_file()
    assert MIN_DURATION <= manifest["total_duration"] <= MAX_DURATION
    assert probe_duration(final) == pytest.approx(manifest["total_duration"], abs=0.5)
    assert (out / "captions.srt").is_file()
    assert (out / "manifest.json").is_file()
    assert len(list(out.glob("scene_*.wav"))) == 3
    assert len(list(out.glob("scene_*.png"))) == 3


def test_render_short_rejects_too_long(tmp_path, monkeypatch):
    monkeypatch.setattr(
        video_service,
        "synthesize_speech",
        lambda text, wav_path, **kw: _sine_wav(wav_path, seconds=20.0),
    )
    with pytest.raises(VideoError, match="exceeds"):
        render_short(
            [{"title": f"s{i}", "text": "x"} for i in range(3)],
            tmp_path / "toolong",
        )


def test_render_short_rejects_empty(tmp_path):
    with pytest.raises(VideoError):
        render_short([], tmp_path / "empty")


def test_render_episode_video_marks_ready(client, tmp_path, monkeypatch):
    monkeypatch.setattr(
        video_service,
        "synthesize_speech",
        lambda text, wav_path, **kw: _sine_wav(wav_path, seconds=5.0),
    )
    creator = client.post("/api/creators", json={"name": "Hank", "slug": "hank"}).json()
    series = client.post(
        "/api/series", json={"creator_id": creator["id"], "name": "Hank's World"}
    ).json()
    episode = client.post(
        f"/api/series/{series['id']}/generate-episode", json={"variant": 0}
    ).json()["episode"]

    res = client.post(f"/api/episodes/{episode['id']}/approve", json={})
    assert res.status_code == 200
    res = client.post(f"/api/episodes/{episode['id']}/render", json={})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "READY"
    assert MIN_DURATION <= body["total_duration"] <= MAX_DURATION
    assert body["video_url"].endswith("final.mp4")

    detail = client.get(f"/api/episodes/{episode['id']}").json()
    assert detail["status"] == "READY"

    manifest = json.loads(
        (tmp_path / "media" / "generated" / f"episode_{episode['id']}")
        .glob("*/manifest.json")
        .__next__()
        .read_text()
    )
    assert manifest["episode_id"] == episode["id"]


def test_render_unknown_episode_404(client):
    assert client.post("/api/episodes/9999/render", json={}).status_code == 404


def test_tts_smoke(tmp_path):
    try:
        wav = video_service.synthesize_speech(
            "Hank here. Old Red is smarter than any AI.", tmp_path / "tts.wav"
        )
    except VideoError as exc:
        pytest.skip(f"no TTS engine in this environment: {exc}")
    assert probe_duration(wav) > 1.0
