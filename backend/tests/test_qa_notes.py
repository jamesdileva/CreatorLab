"""Sprint 26.6 — QA notes: in-app feedback capture (create/list/patch/delete)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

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
    c.episode_id = c.post(  # type: ignore[attr-defined]
        f"/api/series/{c.series_id}/generate-episode", json={"variant": 0}
    ).json()["episode"]["id"]
    yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_create_general_note(client):
    res = client.post(
        "/api/qa", json={"title": "Dashboard slow", "body": "Takes 2s to load"}
    )
    assert res.status_code == 201
    body = res.json()
    assert body["target_type"] == "general"
    assert body["episode_id"] is None and body["creator_id"] is None
    assert body["status"] == "open"


def test_create_episode_and_creator_notes(client):
    res = client.post(
        "/api/qa",
        json={
            "target_type": "episode",
            "episode_id": client.episode_id,
            "title": "Subtitle drift",
            "body": "Cue 3 arrives late",
        },
    )
    assert res.status_code == 201
    assert res.json()["episode_id"] == client.episode_id

    res = client.post(
        "/api/qa",
        json={
            "target_type": "creator",
            "creator_id": client.creator_id,
            "title": "Voice too fast",
            "body": "Speed Hank up a touch",
        },
    )
    assert res.status_code == 201
    assert res.json()["creator_id"] == client.creator_id


def test_create_validation(client):
    # general notes cannot carry ids
    assert (
        client.post("/api/qa", json={"episode_id": client.episode_id}).status_code
        == 400
    )
    # episode notes require episode_id
    assert (
        client.post("/api/qa", json={"target_type": "episode"}).status_code == 400
    )
    # unknown episode -> 404
    assert (
        client.post(
            "/api/qa", json={"target_type": "episode", "episode_id": 9999}
        ).status_code
        == 404
    )
    # creator notes require creator_id; episode_id forbidden
    assert (
        client.post("/api/qa", json={"target_type": "creator"}).status_code == 400
    )
    assert (
        client.post(
            "/api/qa",
            json={
                "target_type": "creator",
                "creator_id": client.creator_id,
                "episode_id": client.episode_id,
            },
        ).status_code
        == 400
    )
    # bad target_type
    assert (
        client.post("/api/qa", json={"target_type": "chapter"}).status_code == 400
    )


def test_list_filters_and_status_patch(client):
    a = client.post("/api/qa", json={"title": "A"}).json()
    b = client.post(
        "/api/qa", json={"target_type": "creator", "creator_id": client.creator_id, "title": "B"}
    ).json()

    all_notes = client.get("/api/qa").json()
    assert [n["id"] for n in all_notes] == [b["id"], a["id"]]  # newest first

    done = client.patch(f"/api/qa/{a['id']}", json={"status": "done"})
    assert done.status_code == 200
    assert done.json()["status"] == "done"

    open_notes = client.get("/api/qa", params={"status": "open"}).json()
    assert [n["id"] for n in open_notes] == [b["id"]]
    creator_notes = client.get("/api/qa", params={"target_type": "creator"}).json()
    assert [n["id"] for n in creator_notes] == [b["id"]]

    assert client.get("/api/qa", params={"status": "bogus"}).status_code == 400
    assert client.patch(f"/api/qa/{a['id']}", json={"status": "bogus"}).status_code == 400
    assert client.patch("/api/qa/9999", json={"status": "done"}).status_code == 404


def test_delete_note(client):
    note = client.post("/api/qa", json={"title": "temp"}).json()
    assert client.delete(f"/api/qa/{note['id']}").status_code == 204
    assert client.get("/api/qa").json() == []
    assert client.delete(f"/api/qa/{note['id']}").status_code == 404
