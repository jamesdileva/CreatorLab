"""QA notes service — operator feedback capture (Sprint 26.6).

Validation rules raise ValueError (API 400); missing rows raise LookupError
(API 404). Tagging rules: general notes carry no ids; episode notes need an
existing episode (creator optional); creator notes need an existing creator.
"""
from sqlalchemy.orm import Session

from ..models.creator import Creator
from ..models.episode import Episode
from ..models.qa_note import QA_STATUSES, QA_TARGET_TYPES, QaNote


def create_note(
    db: Session,
    *,
    target_type: str = "general",
    episode_id: int | None = None,
    creator_id: int | None = None,
    title: str = "",
    body: str = "",
) -> QaNote:
    if target_type not in QA_TARGET_TYPES:
        raise ValueError(f"unknown target_type: {target_type!r}")
    if target_type == "general" and (episode_id is not None or creator_id is not None):
        raise ValueError("general notes cannot carry episode_id/creator_id")
    if target_type == "episode":
        if episode_id is None:
            raise ValueError("episode notes require episode_id")
        if db.get(Episode, episode_id) is None:
            raise LookupError(f"episode {episode_id} not found")
    if target_type == "creator":
        if creator_id is None:
            raise ValueError("creator notes require creator_id")
        if episode_id is not None:
            raise ValueError("creator notes cannot carry episode_id")
    if creator_id is not None and db.get(Creator, creator_id) is None:
        raise LookupError(f"creator {creator_id} not found")
    note = QaNote(
        target_type=target_type,
        episode_id=episode_id,
        creator_id=creator_id,
        title=(title or "").strip()[:200],
        body=(body or "").strip(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def list_notes(
    db: Session, *, status: str | None = None, target_type: str | None = None
) -> list[QaNote]:
    if status is not None and status not in QA_STATUSES:
        raise ValueError(f"unknown status: {status!r}")
    if target_type is not None and target_type not in QA_TARGET_TYPES:
        raise ValueError(f"unknown target_type: {target_type!r}")
    query = db.query(QaNote)
    if status is not None:
        query = query.filter(QaNote.status == status)
    if target_type is not None:
        query = query.filter(QaNote.target_type == target_type)
    return query.order_by(QaNote.id.desc()).all()


def update_note(
    db: Session,
    note_id: int,
    *,
    status: str | None = None,
    title: str | None = None,
    body: str | None = None,
) -> QaNote:
    note = db.get(QaNote, note_id)
    if note is None:
        raise LookupError(f"qa note {note_id} not found")
    if status is not None:
        if status not in QA_STATUSES:
            raise ValueError(f"unknown status: {status!r}")
        note.status = status
    if title is not None:
        note.title = title.strip()[:200]
    if body is not None:
        note.body = body.strip()
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note_id: int) -> None:
    note = db.get(QaNote, note_id)
    if note is None:
        raise LookupError(f"qa note {note_id} not found")
    db.delete(note)
    db.commit()
