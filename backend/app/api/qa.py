"""QA notes API (Sprint 26.6) — in-app feedback capture for testing sessions."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models.qa_note import QaNote  # noqa: F401  (registers the table)
from ..services.qa_service import create_note, delete_note, list_notes, update_note

router = APIRouter()


class QaNoteIn(BaseModel):
    target_type: str = "general"  # general | episode | creator
    episode_id: int | None = None
    creator_id: int | None = None
    title: str = ""
    body: str = ""


class QaNotePatch(BaseModel):
    status: str | None = None  # open | done
    title: str | None = None
    body: str | None = None


class QaNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_type: str
    episode_id: int | None
    creator_id: int | None
    title: str
    body: str
    status: str
    created_at: object
    updated_at: object


def _guard(fn):
    try:
        return fn()
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/api/qa", response_model=QaNoteRead, status_code=status.HTTP_201_CREATED)
def create_qa_note(payload: QaNoteIn, db: Session = Depends(get_db)) -> QaNoteRead:
    note = _guard(
        lambda: create_note(
            db,
            target_type=payload.target_type,
            episode_id=payload.episode_id,
            creator_id=payload.creator_id,
            title=payload.title,
            body=payload.body,
        )
    )
    return QaNoteRead.model_validate(note)


@router.get("/api/qa", response_model=list[QaNoteRead])
def list_qa_notes(
    note_status: str | None = Query(default=None, alias="status"),
    target_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[QaNoteRead]:
    notes = _guard(lambda: list_notes(db, status=note_status, target_type=target_type))
    return [QaNoteRead.model_validate(n) for n in notes]


@router.patch("/api/qa/{note_id}", response_model=QaNoteRead)
def patch_qa_note(
    note_id: int, payload: QaNotePatch, db: Session = Depends(get_db)
) -> QaNoteRead:
    note = _guard(
        lambda: update_note(
            db, note_id, status=payload.status, title=payload.title, body=payload.body
        )
    )
    return QaNoteRead.model_validate(note)


@router.delete("/api/qa/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_qa_note(note_id: int, db: Session = Depends(get_db)) -> None:
    _guard(lambda: delete_note(db, note_id))
