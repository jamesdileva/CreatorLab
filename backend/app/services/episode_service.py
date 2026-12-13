"""Episode generator — retrieves canon/memory/history, drafts, evaluates, persists.

Never bypasses evaluation: BLOCK drafts are never persisted (guide §19).
"""
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..ai.evaluation import Evaluation, evaluate_draft
from ..ai.prompts import render_episode_prompt
from ..ai.providers import (
    GenerateRequest,
    GenerateResponse,
    LLMProvider,
    PersonaHint,
    get_provider,
)
from ..ai.structured_output import EpisodeDraft, ParseError, parse_episode_draft
from ..models.canon import Canon
from ..models.episode import Episode, EpisodeStatus
from ..models.creator import Creator
from ..models.creator_memory import CreatorMemory
from ..models.scene import Scene
from ..models.series import Series
from ..models.story_thread import StoryThread, ThreadStatus
from .character_development import character_context
from .creator_service import retrieve_memories

JSON_SCHEMA = (
    '{"premise": str, "synopsis": str, '
    '"scenes": [{"title": str, "direction": str}], "script": str, '
    '"resolves_thread": str | null}'
)


@dataclass
class GenerationResult:
    draft: EpisodeDraft
    evaluation: Evaluation
    episode: Episode | None
    prompt_version: str
    provider: str
    model: str
    canon_used: list[str]
    memories_used: list[str]
    resolved_threads: list[str]
    attempts: int = 1  # generation tries used (word-guard retries; >1 only for real providers)
    word_count: int = 0  # script word count of the returned draft


# Real-model scripts vary wildly in length (EXPERIMENT-0016: 44-192 words);
# over-long drafts bust the ~45s render cap, so regenerate up to this many
# attempts. The deterministic stub is exempt (one attempt, bit-identical).
MAX_SCRIPT_WORDS = 130
MAX_GENERATION_ATTEMPTS = 3


class EpisodeBlockedError(Exception):
    def __init__(self, evaluation: Evaluation) -> None:
        self.evaluation = evaluation
        super().__init__("episode draft blocked by evaluation")


def _next_episode_number(db: Session, series_id: int) -> int:
    return (
        db.query(func.max(Episode.episode_number)).filter(Episode.series_id == series_id).scalar()
        or 0
    ) + 1


def generate_episode(
    db: Session,
    series: Series,
    creator: Creator,
    prompt_version: str | None = None,
    provider_name: str | None = None,
    variant: int = 0,
    model: str | None = None,
    draft_only: bool = False,
    topic: str | None = None,
) -> GenerationResult:
    """Generate + evaluate a draft. Persists unless BLOCKED or draft_only."""
    version = prompt_version or "episode_prompt_v3"

    canon_rows = (
        db.query(Canon).filter(Canon.series_id == series.id).order_by(Canon.id).all()
    )
    canon = [c.statement for c in canon_rows]
    # universe canon applies to every channel (roadmap 14.1)
    from .universe_service import universe_statements

    universe_facts = universe_statements(db)

    memory_rows = retrieve_memories(db, creator.id)
    memories = [m.content for m in memory_rows]

    history_rows = (
        db.query(Episode)
        .filter(Episode.series_id == series.id)
        .order_by(Episode.episode_number)
        .all()
    )
    previous = [
        f"Ep {e.episode_number} — {e.title}: {e.premise}" for e in history_rows
    ]

    open_threads = [
        t.title
        for t in db.query(StoryThread)
        .filter(StoryThread.series_id == series.id, StoryThread.status == ThreadStatus.OPEN)
        .order_by(StoryThread.id)
        .all()
    ]

    next_number = _next_episode_number(db, series.id)

    system_prompt = render_episode_prompt(
        creator=creator,
        series_name=series.name,
        canon=canon,
        memories=memories,
        previous_episodes=previous,
        open_threads=open_threads,
        next_episode_number=next_number,
        json_schema=JSON_SCHEMA,
        variant=variant,
        universe_facts=universe_facts,
        version=version,
    )
    traits_block = character_context(db, creator.id)
    if traits_block:
        system_prompt += f"\n\n{traits_block}"

    topic_text = (topic or "").strip()[:1000]
    if topic_text:
        system_prompt += (
            "\n\nRequested episode topic — write the episode about exactly this:\n"
            f"{topic_text}"
        )

    provider: LLMProvider = get_provider(provider_name, model)
    attempts_allowed = MAX_GENERATION_ATTEMPTS if provider.name != "stub" else 1
    draft: EpisodeDraft | None = None
    evaluation: Evaluation | None = None
    response: GenerateResponse | None = None
    attempts = 0
    for attempt in range(attempts_allowed):
        attempts = attempt + 1
        response = provider.generate(
            GenerateRequest(
                system_prompt=system_prompt,
                user_message="Write the next episode of this series now.",
                persona=PersonaHint(
                    name=creator.name,
                    interests=creator.interests,
                    humor_style=creator.humor_style,
                    voice_style=creator.voice_style,
                ),
                memories=memories,
                threads=open_threads,
                universe_canon=universe_facts,
                response_format="json",
                variant=variant + attempt,
                topic=topic_text,
                max_tokens=2000,  # real models truncate mid-JSON at the 300 default
            )
        )
        try:
            draft = parse_episode_draft(response.text)
        except ParseError as exc:
            if attempt == attempts_allowed - 1:
                raise ParseError(
                    f"{response.model} produced an unparseable episode: {exc}"
                ) from exc
            continue
        evaluation = evaluate_draft(
            draft,
            canon=canon + universe_facts,
            previous_premises=[e.premise for e in history_rows],
            open_threads=open_threads,
        )
        if evaluation.status == "BLOCK":
            if attempt == attempts_allowed - 1:
                raise EpisodeBlockedError(evaluation)
            continue
        if len(draft.script.split()) <= MAX_SCRIPT_WORDS:
            break

    assert draft is not None and evaluation is not None and response is not None
    word_count = len(draft.script.split())

    if draft_only:
        # A/B model comparisons: full generation + evaluation, nothing persisted
        return GenerationResult(
            draft=draft,
            evaluation=evaluation,
            episode=None,
            prompt_version=version,
            provider=provider.name,
            model=response.model,
            canon_used=canon,
            memories_used=memories,
            resolved_threads=[],
            attempts=attempts,
            word_count=word_count,
        )

    episode = _persist(
        db, series, creator, next_number, draft,
        provider=provider.name, model=response.model, prompt_version=version,
    )
    resolved_threads = _resolve_threads(db, series, episode, open_threads, draft)
    return GenerationResult(
        draft=draft,
        evaluation=evaluation,
        episode=episode,
        prompt_version=version,
        provider=provider.name,
        model=response.model,
        canon_used=canon,
        memories_used=memories,
        resolved_threads=resolved_threads,
        attempts=attempts,
        word_count=word_count,
    )


def _resolve_threads(
    db: Session,
    series: Series,
    episode: Episode,
    open_thread_titles: list[str],
    draft: EpisodeDraft,
) -> list[str]:
    """Mark threads the episode resolves as RESOLVED (roadmap 2.3).

    Only exact title matches against threads that were open when generation
    started count, so a hallucinated resolution never mutates state.
    """
    claimed = (draft.resolves_thread or "").strip().lower()
    resolved: list[str] = []
    if not claimed or claimed not in {t.strip().lower() for t in open_thread_titles}:
        return resolved
    rows = (
        db.query(StoryThread)
        .filter(
            StoryThread.series_id == series.id,
            StoryThread.status == ThreadStatus.OPEN,
        )
        .all()
    )
    for row in rows:
        if row.title.strip().lower() == claimed:
            row.status = ThreadStatus.RESOLVED
            row.resolved_episode_id = episode.id
            resolved.append(row.title)
    db.commit()
    return resolved


def _episode_title(premise: str) -> str:
    words = premise.split()
    short = " ".join(words[:8]).rstrip(",;:")
    return short or "Untitled episode"


def _persist(
    db: Session,
    series: Series,
    creator: Creator,
    number: int,
    draft: EpisodeDraft,
    provider: str = "",
    model: str = "",
    prompt_version: str = "",
) -> Episode:
    episode = Episode(
        creator_id=creator.id,
        series_id=series.id,
        episode_number=number,
        title=_episode_title(draft.premise),
        premise=draft.premise,
        synopsis=draft.synopsis,
        script=draft.script,
        status=EpisodeStatus.IDEA,
        provider=provider,
        model=model,
        prompt_version=prompt_version,
    )
    db.add(episode)
    db.flush()
    for i, scene in enumerate(draft.scenes, start=1):
        db.add(
            Scene(
                episode_id=episode.id,
                scene_number=i,
                title=scene.title,
                direction=scene.direction,
            )
        )
    db.commit()
    db.refresh(episode)
    return episode
