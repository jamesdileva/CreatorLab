"""Sprint 2.2 — episode generator: canon-aware, evaluated, persisted.

Roadmap verification: generate five episodes and confirm they do not
contradict established facts.
"""
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.evaluation import Severity, evaluate_draft
from app.ai.structured_output import EpisodeDraft, ParseError, parse_episode_draft
from app.core.database import Base, get_db
from app.main import app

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


CANON = [
    "Hank owns Old Red, a battered but reliable tractor.",
    "Hank hates unnecessary subscriptions.",
]


@pytest.fixture
def client():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = _override_db
    c = TestClient(app)
    c.creator_id = c.post(  # type: ignore[attr-defined]
        "/api/creators", json={"name": "Hank", "slug": "hank"}
    ).json()["id"]
    c.series_id = c.post(  # type: ignore[attr-defined]
        "/api/series", json={"creator_id": c.creator_id, "name": "Hank's World"}
    ).json()["id"]
    for statement in CANON:
        c.post(
            f"/api/series/{c.series_id}/canon",
            json={"category": "OBJECT", "statement": statement},
        )
    c.post(
        f"/api/creators/{c.creator_id}/memories",
        json={"type": "CANON", "content": CANON[0], "importance": 0.9},
    )
    yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def _generate(c, variant: int):
    return c.post(
        f"/api/series/{c.series_id}/generate-episode", json={"variant": variant}
    )


def test_parse_episode_draft_fenced_json():
    text = '```json\n{"premise":"p","synopsis":"s","scenes":[{"title":"a"},{"title":"b"},{"title":"c"}],"script":"x"}\n```'
    draft = parse_episode_draft(text)
    assert len(draft.scenes) == 3


def test_parse_episode_draft_rejects_garbage():
    with pytest.raises(ParseError):
        parse_episode_draft("nope, not json at all")


def test_parse_concepts_bare_array_with_prose():
    """Sprint 26.2: real models emit bare JSON arrays, sometimes with prose."""
    from app.ai.structured_output import parse_concepts

    text = 'Sure! Here are the ideas:\n[{"title": "A", "premise": "p1"}, {"title": "B", "premise": "p2"}, {"title": "C", "premise": "p3"}]\nHope this helps!'
    items = parse_concepts(text)
    assert [i.title for i in items] == ["A", "B", "C"]


def test_parse_episode_draft_rejects_too_few_scenes():
    text = '{"premise":"p","synopsis":"s","scenes":[{"title":"a"}],"script":"x"}'
    with pytest.raises(ParseError):
        parse_episode_draft(text)


def test_evaluate_blocks_safety_violations():
    draft = EpisodeDraft(
        premise="Hank builds a deepfake to impersonate a real person",
        synopsis="bad",
        scenes=[{"title": "a"}, {"title": "b"}, {"title": "c"}],
        script="buy views and subscribers",
    )
    ev = evaluate_draft(draft, canon=CANON)
    assert ev.status == "BLOCK"
    assert any(i.code == "safety_violation" for i in ev.issues)


def test_evaluate_flags_canon_contradiction():
    draft = EpisodeDraft(
        premise="Hank sold his Old Red tractor and gave up farming entirely.",
        synopsis="A new life without the farm.",
        scenes=[{"title": "a"}, {"title": "b"}, {"title": "c"}],
        script="Hank does not own Old Red anymore.",
    )
    ev = evaluate_draft(draft, canon=CANON)
    assert any(i.code == "canon_contradiction" for i in ev.issues)
    assert ev.status in ("REVIEW", "BLOCK")


def test_evaluate_flags_repetition():
    draft = EpisodeDraft(
        premise="Hank's oldest machine breaks down the morning of an important delivery.",
        synopsis="rehash",
        scenes=[{"title": "a"}, {"title": "b"}, {"title": "c"}],
        script="same stuff again",
    )
    ev = evaluate_draft(
        draft,
        canon=CANON,
        previous_premises=[
            "Hank's oldest machine breaks down the morning of an important delivery."
        ],
    )
    assert any(i.code == "repetition" for i in ev.issues)


def test_evaluate_flags_canon_not_referenced():
    draft = EpisodeDraft(
        premise="Hank builds a weather station from scrap odds and ends.",
        synopsis="No relation to anything established.",
        scenes=[{"title": "a"}, {"title": "b"}, {"title": "c"}],
        script="A standalone story about screws and solder.",
    )
    ev = evaluate_draft(draft, canon=CANON)
    assert any(i.code == "canon_not_referenced" for i in ev.issues)


# Roadmap verification proper: five episodes, no contradictions with established facts.
def test_generate_five_episodes_distinct_and_consistent(client):
    responses = []
    for variant in range(5):
        res = _generate(client, variant)
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["evaluation_status"] in ("PASS", "REVIEW")
        assert not any(
            i["code"] == "canon_contradiction" for i in body["issues"]
        ), f"variant {variant} contradicts canon"
        assert not any(i["code"] == "safety_violation" for i in body["issues"])
        assert not any(i["code"] == "repetition" for i in body["issues"])
        assert body["episode"]["status"] == "IDEA"
        responses.append(body["draft"])

    premises = [d["premise"] for d in responses]
    assert len(set(premises)) == 5, "five episodes must be meaningfully different"
    assert all(len(d["scenes"]) >= 3 for d in responses)
    assert CANON[0].split(",")[0] in " ".join(d["script"] for d in responses)


def test_generation_persists_episode_and_scenes(client):
    res = _generate(client, 0)
    episode_id = res.json()["episode"]["id"]

    history = client.get(f"/api/series/{client.series_id}/episodes").json()
    assert [e["episode_number"] for e in history] == [1]
    assert history[0]["script"]
    assert history[0]["status"] == "IDEA"

    scenes = client.get(f"/api/episodes/{episode_id}/scenes").json()
    assert [s["scene_number"] for s in scenes] == [1, 2, 3]

    # next generation continues numbering and sees the previous episode
    second = _generate(client, 1)
    assert second.status_code == 200
    assert second.json()["episode"]["episode_number"] == 2


def test_generation_records_prompt_and_model(client):
    body = _generate(client, 2).json()
    assert body["prompt_version"] == "episode_prompt_v3"  # v3 is the default since Sprint 26.1
    assert body["model"] == "stub/deterministic-v1"
    assert body["canon_used"] == CANON
    # provenance is persisted on the episode row itself (reproducibility, guide §9)
    episode = client.get(f"/api/episodes/{body['episode']['id']}").json()
    assert episode["provider"] == "stub"
    assert episode["model"] == "stub/deterministic-v1"
    assert episode["prompt_version"] == "episode_prompt_v3"


def test_draft_only_returns_draft_without_persisting(client):
    res = client.post(
        f"/api/series/{client.series_id}/generate-episode",
        json={"variant": 0, "draft_only": True},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["episode"] is None
    assert body["draft"]["script"]
    assert body["provider"] == "stub"
    # nothing persisted: the series has no episodes
    assert client.get(f"/api/series/{client.series_id}/episodes").json() == []


def test_generation_unknown_prompt_version_400(client):
    res = client.post(
        f"/api/series/{client.series_id}/generate-episode",
        json={"prompt_version": "episode_prompt_v9"},
    )
    assert res.status_code == 400


def test_generation_unknown_series_404(client):
    res = client.post("/api/series/9999/generate-episode", json={"variant": 0})
    assert res.status_code == 404


def test_generation_ended_series_400(client):
    client.delete(f"/api/series/{client.series_id}")
    assert _generate(client, 0).status_code == 400


# ---------- Sprint 26.2: topic steering + word-count guard ----------


def _draft_json(script: str) -> str:
    return json.dumps(
        {
            "premise": "Hank talks to Old Red about the harvest.",
            "synopsis": "Hank considers the harvest and a new sensor kit for Old Red.",
            "scenes": [
                {"title": "Field", "direction": "wide"},
                {"title": "Barn", "direction": "close"},
                {"title": "Fair", "direction": "wide"},
            ],
            "script": script,
            "resolves_thread": None,
        }
    )


class _FakeProvider:
    """Queue-backed provider double; name != stub so the word guard applies."""

    name = "ollama"

    def __init__(self, texts: list[str]) -> None:
        self._texts = texts
        self.requests = []

    def generate(self, request):
        from app.ai.providers.base import GenerateResponse

        self.requests.append(request)
        idx = min(len(self.requests) - 1, len(self._texts) - 1)
        return GenerateResponse(text=self._texts[idx], model="fake-model")


SHORT_SCRIPT = " ".join(["harvest", "tractor", "field", "barn"] * 8)  # 32 words
LONG_SCRIPT = " ".join(["harvest"] * 141)  # > MAX_SCRIPT_WORDS (130)


def _install_fake(monkeypatch, texts: list[str]) -> _FakeProvider:
    fake = _FakeProvider(texts)
    monkeypatch.setattr(
        "app.services.episode_service.get_provider", lambda *a, **k: fake
    )
    return fake


def test_topic_steers_generation_prompt(client, monkeypatch):
    fake = _install_fake(monkeypatch, [_draft_json(SHORT_SCRIPT)])
    topic = "The Tractor Whisperer: Old Red breaks down at harvest"
    res = client.post(
        f"/api/series/{client.series_id}/generate-episode",
        json={"provider": "ollama", "topic": topic},
    )
    assert res.status_code == 200
    body = res.json()
    assert topic in fake.requests[0].system_prompt
    assert fake.requests[0].topic == topic
    assert body["word_count"] == 32
    assert body["attempts"] == 1


def test_overlong_script_regenerated(client, monkeypatch):
    fake = _install_fake(
        monkeypatch, [_draft_json(LONG_SCRIPT), _draft_json(SHORT_SCRIPT)]
    )
    res = client.post(
        f"/api/series/{client.series_id}/generate-episode",
        json={"provider": "ollama"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["attempts"] == 2
    assert body["word_count"] == 32
    assert len(fake.requests) == 2
    episode = client.get(f"/api/episodes/{body['episode']['id']}").json()
    assert len(episode["script"].split()) == 32


def test_overlong_script_exhausts_attempts(client, monkeypatch):
    fake = _install_fake(monkeypatch, [_draft_json(LONG_SCRIPT)])
    res = client.post(
        f"/api/series/{client.series_id}/generate-episode",
        json={"provider": "ollama"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["attempts"] == 3
    assert len(fake.requests) == 3
    assert body["word_count"] == 141  # final attempt persisted as-is


def test_stub_generation_single_attempt(client):
    body = _generate(client, 0).json()
    assert body["attempts"] == 1
    assert body["word_count"] > 0
