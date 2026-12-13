"""Structured output parsing — episodes must be inspectable JSON (architecture §10)."""
import json
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SceneDraft(BaseModel):
    title: str
    direction: str = ""


class EpisodeDraft(BaseModel):
    premise: str = Field(min_length=1)
    synopsis: str = Field(min_length=1)
    scenes: list[SceneDraft] = Field(min_length=3, max_length=6)
    script: str = Field(min_length=1)
    resolves_thread: str | None = None  # exact title of an open thread this episode resolves


class ConceptItem(BaseModel):
    title: str = Field(min_length=1)
    premise: str = Field(min_length=1)
    hook: str = ""
    angle: str = ""
    tags: list[str] = []


class CrossEpisodeDraft(BaseModel):
    """Multi-creator episode draft (roadmap Sprint 13.2)."""

    participants: list[str] = Field(default_factory=list)
    premise: str = Field(min_length=1)
    synopsis: str = Field(min_length=1)
    scenes: list[SceneDraft] = Field(min_length=3, max_length=6)
    script: str = Field(min_length=1)


def parse_concepts(text: str, minimum: int = 3, maximum: int = 10) -> list[ConceptItem]:
    """Parse a JSON array of concept items (roadmap Sprint 3.1)."""
    try:
        data = _extract_json(text)
    except (json.JSONDecodeError, AttributeError) as exc:
        raise ParseError(f"output is not valid JSON: {exc}") from exc
    try:
        items = [ConceptItem.model_validate(item) for item in data]
    except Exception as exc:
        raise ParseError(f"concepts failed validation: {exc}") from exc
    if not minimum <= len(items) <= maximum:
        raise ParseError(f"expected {minimum}-{maximum} concepts, got {len(items)}")
    return items


def parse_cross_episode_draft(text: str) -> CrossEpisodeDraft:
    """Parse a multi-creator episode draft (roadmap Sprint 13.2)."""
    try:
        data = _extract_json(text)
    except (json.JSONDecodeError, AttributeError) as exc:
        raise ParseError(f"output is not valid JSON: {exc}") from exc
    try:
        return CrossEpisodeDraft.model_validate(data)
    except Exception as exc:
        raise ParseError(f"crossover draft failed validation: {exc}") from exc


class ParseError(ValueError):
    """Raised when provider output is not valid structured output."""


_FENCE = re.compile(r"```(?:json)?\s*(.+?)\s*```", re.DOTALL | re.IGNORECASE)


def _first_json_value(text: str) -> str | None:
    """First complete JSON object OR array in the text, string-aware.

    Real models append commentary, wrap JSON in prose, or emit bare arrays
    (concept sets); a greedy regex to the last '}' breaks on all of those,
    so scan with a bracket stack instead.
    """
    start = -1
    for i, ch in enumerate(text):
        if ch in "{[":
            start = i
            break
    if start == -1:
        return None
    stack: list[str] = []
    in_string = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            if not stack:
                return None
            opener = stack.pop()
            if (ch == "}" and opener != "{") or (ch == "]" and opener != "["):
                return None  # mismatched brackets; not a parseable candidate
            if not stack:
                return text[start : i + 1]
    return None


def _extract_json(text: str) -> Any:
    match = _FENCE.search(text)
    candidate = match.group(1) if match else None
    if candidate is None:
        candidate = _first_json_value(text) or text
    return json.loads(candidate)


# Visual/social agent action (roadmap Sprint 20.2)
AGENT_ACTIONS = (
    "scroll",
    "open",
    "watch",
    "read",
    "comment",
    "follow",
    "profile",
    "stop",
)


class AgentActionDraft(BaseModel):
    action: str = Field(min_length=1)
    target_id: int | None = None
    handle: str | None = None
    body: str = ""
    watch_seconds: float | None = None
    liked: bool | None = None
    reasoning: str = ""

    @field_validator("action")
    @classmethod
    def _known_action(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in AGENT_ACTIONS:
            raise ValueError(f"unknown action '{value}'")
        return cleaned


def parse_agent_action(text: str) -> AgentActionDraft:
    """Parse one agent action from provider output (roadmap Sprint 20.2)."""
    try:
        data = _extract_json(text)
    except (json.JSONDecodeError, AttributeError) as exc:
        raise ParseError(f"output is not valid JSON: {exc}") from exc
    try:
        return AgentActionDraft.model_validate(data)
    except Exception as exc:
        raise ParseError(f"agent action failed validation: {exc}") from exc


def parse_episode_draft(text: str) -> EpisodeDraft:
    try:
        data = _extract_json(text)
    except (json.JSONDecodeError, AttributeError) as exc:
        raise ParseError(f"output is not valid JSON: {exc}") from exc
    try:
        return EpisodeDraft.model_validate(data)
    except Exception as exc:  # pydantic ValidationError and friends
        raise ParseError(f"episode draft failed validation: {exc}") from exc
