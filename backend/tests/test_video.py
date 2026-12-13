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
    """Captions are exact per-sentence windows (Sprint 26.4: synthesized
    sentence-by-sentence, so cue boundaries are measured, not estimated)."""
    monkeypatch.setattr(
        video_service,
        "synthesize_speech",
        lambda text, wav_path, **kw: _sine_wav(wav_path, seconds=2.0),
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
    # exact windows: 4 sentences x 2s from the 0.4s lead, gapless
    assert cues[0][0] == "00:00:00,400"
    assert cues[-1][1] == "00:00:08,400"
    assert all(cues[i][0] == cues[i - 1][1] for i in range(1, len(cues)))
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


# ---------- Sprint 26.3: narration slicing, neural voices, chapter cards ----------


def test_episode_scenes_narrate_script_not_directions():
    """Single-paragraph scripts slice across scenes; directions never spoken."""
    from app.models.episode import Episode, EpisodeStatus
    from app.models.scene import Scene

    Base.metadata.create_all(bind=test_engine)
    db = TestingSession()
    try:
        script = (
            "First sentence lands here. Second sentence follows it. "
            "Third one wraps the middle. Fourth and final sentence."
        )
        ep = Episode(
            creator_id=1,
            series_id=1,
            episode_number=1,
            title="T",
            premise="Premise sentence here.",
            script=script,
            status=EpisodeStatus.IDEA,
        )
        db.add(ep)
        db.flush()
        for i, direction in enumerate(
            ["Hank frustrated SECRET-DIRECTION", "wide shot SECRET", "closeup SECRET"],
            start=1,
        ):
            db.add(
                Scene(
                    episode_id=ep.id,
                    scene_number=i,
                    title=f"S{i}",
                    direction=direction,
                )
            )
        db.commit()
        scenes = video_service._episode_scenes(db, ep)
        assert len(scenes) == 3
        assert " ".join(s["text"] for s in scenes) == script
        assert all("SECRET" not in s["text"] for s in scenes)
        assert scenes[0]["direction"] == "Hank frustrated SECRET-DIRECTION"
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


def test_synthesize_piper_dispatch(tmp_path, monkeypatch):
    """piper: voice ids route to the Piper synthesizer with a length-scale map."""
    calls: dict = {}

    def fake_piper(text, wav_path, voice_name, rate=175):
        calls.update(text=text, voice_name=voice_name, rate=rate)
        wav_path.write_bytes(b"fake-wav")
        return wav_path

    monkeypatch.setattr(video_service, "_synthesize_piper", fake_piper)
    wav = video_service.synthesize_speech(
        "Hello there.",
        tmp_path / "s.wav",
        rate=210,
        voice_id="piper:en_US-amy-medium",
    )
    assert wav.is_file()
    assert calls == {
        "text": "Hello there.",
        "voice_name": "en_US-amy-medium",
        "rate": 210,
    }


def test_synthesize_piper_missing_model(tmp_path, monkeypatch):
    monkeypatch.setattr(video_service, "PIPER_VOICE_DIR", tmp_path / "nope")
    with pytest.raises(VideoError, match="piper voice model not found"):
        video_service.synthesize_speech(
            "Hi.", tmp_path / "s.wav", voice_id="piper:en_US-amy-medium"
        )


def test_piper_inprocess_dispatch(tmp_path, monkeypatch):
    """Frozen mode (CREATORLAB_PIPER_INPROCESS=1) routes to the in-process API."""
    monkeypatch.setenv("CREATORLAB_PIPER_INPROCESS", "1")
    monkeypatch.setattr(video_service, "PIPER_VOICE_DIR", tmp_path)
    (tmp_path / "en_US-ryan-medium.onnx").write_bytes(b"fake-model")
    calls: dict = {}

    def fake_inprocess(text, wav_path, model, length_scale):
        calls.update(text=text, model=str(model), length_scale=length_scale)
        wav_path.write_bytes(b"fake-wav")
        return wav_path

    monkeypatch.setattr(
        video_service, "_synthesize_piper_inprocess", fake_inprocess
    )
    wav = video_service.synthesize_speech(
        "Hello there.",
        tmp_path / "s.wav",
        rate=210,
        voice_id="piper:en_US-ryan-medium",
    )
    assert wav.is_file() and wav.read_bytes() == b"fake-wav"
    assert calls["text"] == "Hello there."
    assert calls["model"].endswith("en_US-ryan-medium.onnx")
    assert calls["length_scale"] == 0.833


def test_entry_port_free():
    """Packaging entrypoint: _port_free distinguishes busy vs free (26.8 fix)."""
    import importlib.util
    import socket
    from pathlib import Path

    entry_path = (
        Path(__file__).resolve().parents[2] / "packaging" / "entry.py"
    )
    spec = importlib.util.spec_from_file_location("creatorlab_entry", entry_path)
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)

    with socket.socket() as held:
        held.bind(("127.0.0.1", 0))
        held.listen(1)
        port = held.getsockname()[1]
        assert entry._port_free("127.0.0.1", port) is False
    assert entry._port_free("127.0.0.1", port) is True


def test_entry_prepare_first_run_copies_once(tmp_path):
    """Entry seed copy (26.8.2): DB + finals copied once, never overwritten."""
    import importlib.util
    from pathlib import Path

    entry_path = Path(__file__).resolve().parents[2] / "packaging" / "entry.py"
    spec = importlib.util.spec_from_file_location("creatorlab_entry_seed", entry_path)
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)

    seed = tmp_path / "seed"
    data = tmp_path / "data"
    seed.mkdir(parents=True)
    (seed / "creatorlab.db").write_bytes(b"DB")
    media = seed / "media" / "generated" / "episode_1" / "render_1"
    media.mkdir(parents=True)
    (media / "final.mp4").write_bytes(b"MP4")
    (media / "scene_01.wav").write_bytes(b"skipme")

    stats = entry._prepare_first_run(data, seed)
    assert stats == {"db": True, "media": 1}
    assert (data / "creatorlab.db").read_bytes() == b"DB"
    assert (data / "media" / "generated" / "episode_1" / "render_1" / "final.mp4").is_file()
    assert not (data / "media" / "generated" / "episode_1" / "render_1" / "scene_01.wav").exists()

    (data / "creatorlab.db").write_bytes(b"USERDATA")
    assert entry._prepare_first_run(data, seed) == {"db": False, "media": 0}
    assert (data / "creatorlab.db").read_bytes() == b"USERDATA"
    assert entry._prepare_first_run(data, None) == {"db": False, "media": 0}


def test_resolve_frontend_dist_env(tmp_path, monkeypatch):
    from app import main as main_module

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>creatorlab</html>")
    monkeypatch.setenv("CREATORLAB_FRONTEND_DIST", str(dist))
    assert main_module._resolve_frontend_dist() == dist

    monkeypatch.setenv("CREATORLAB_FRONTEND_DIST", str(tmp_path / "nope"))
    resolved = main_module._resolve_frontend_dist()
    # falls through to the repo/{_MEIPASS} candidate when the env path misses
    assert resolved is None or (resolved / "index.html").is_file()


def test_distribute_sentences_reconstructs_input():
    sentences = ["A" * 90 + ".", "B" * 10 + ".", "C" * 10 + "."]
    groups = video_service._distribute_sentences(sentences, 3)
    assert " ".join(g for g in groups if g) == " ".join(sentences)
    assert len(groups) == 3


def test_synthesize_edge_dispatch(tmp_path, monkeypatch):
    import edge_tts

    calls: dict = {}

    class FakeCommunicate:
        def __init__(self, text, voice, rate=None):
            calls.update(text=text, voice=voice, rate=rate)

        async def save(self, path):
            from pathlib import Path as _P

            _P(path).write_bytes(b"fake-mp3")

    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)

    def fake_ffmpeg(args, label):
        from pathlib import Path as _P

        _P(args[-1]).write_bytes(b"fake-wav")

    monkeypatch.setattr(video_service, "_run_ffmpeg", fake_ffmpeg)
    wav = video_service.synthesize_speech(
        "Hello there.",
        tmp_path / "s.wav",
        rate=210,
        voice_id="edge:en-US-AriaNeural",
    )
    assert wav.is_file() and wav.read_bytes() == b"fake-wav"
    assert calls["voice"] == "en-US-AriaNeural"
    assert calls["rate"] == "+20%"
    assert calls["text"] == "Hello there."


def test_voice_casting_defaults():
    from app.services.character_service import voice_for_creator_slug
    from app.services.video_service import _resolve_voice_id

    assert voice_for_creator_slug("hank") == "piper:en_US-ryan-medium"
    assert voice_for_creator_slug("alex-exe") == "piper:en_GB-alan-medium"
    assert voice_for_creator_slug("willow") == "piper:en_US-amy-medium"
    assert voice_for_creator_slug("nobody") is None

    class _FakeCreator:
        active = True
        slug = "willow"

    assert _resolve_voice_id(_FakeCreator(), None) == "piper:en_US-amy-medium"
    assert _resolve_voice_id(_FakeCreator(), "edge:custom") == "edge:custom"
    assert _resolve_voice_id(None, None) is None


def test_identity_card_scene_tint_varies(tmp_path):
    from PIL import Image

    from app.services.character_service import (
        DEFAULT_IDENTITIES,
        CharacterIdentity,
        render_identity_card,
    )

    ident = CharacterIdentity(
        creator_id=1,
        display_name="Hank",
        palette_json=DEFAULT_IDENTITIES["hank"]["palette"],
        accessories=[],
        props=[],
        style="x",
    )
    p0, p1 = tmp_path / "c0.png", tmp_path / "c1.png"
    render_identity_card(
        ident, "Chapter", "teaser text", p0, scene_index=0, scene_total=3,
        footer="episode 4",
    )
    render_identity_card(
        ident, "Chapter", "teaser text", p1, scene_index=1, scene_total=3,
        footer="episode 4",
    )
    with Image.open(p0) as a, Image.open(p1) as b:
        assert a.size == (1080, 1920)
        assert a.convert("RGB").tobytes() != b.convert("RGB").tobytes()
