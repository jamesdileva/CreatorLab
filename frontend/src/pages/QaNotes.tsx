import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { listCreators } from "../services/creators";
import {
  createQaNote,
  deleteQaNote,
  listQaNotes,
  updateQaNoteStatus,
} from "../services/qa";
import { listEpisodeHistory, listSeries } from "../services/story";
import type { Creator } from "../types/creator";
import type { QaNote, QaStatus, QaTargetType } from "../types/qa";
import type { Episode } from "../types/story";

const TARGETS: QaTargetType[] = ["general", "episode", "creator"];

export default function QaNotes() {
  const [notes, setNotes] = useState<QaNote[]>([]);
  const [creators, setCreators] = useState<Creator[]>([]);
  const [episodes, setEpisodes] = useState<Episode[]>([]);
  const [statusFilter, setStatusFilter] = useState<QaStatus | "all">("all");
  const [targetType, setTargetType] = useState<QaTargetType>("general");
  const [episodeId, setEpisodeId] = useState("");
  const [creatorId, setCreatorId] = useState("");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [error, setError] = useState("");

  const refresh = () =>
    listQaNotes({ status: statusFilter })
      .then(setNotes)
      .catch((e) => setError(e instanceof Error ? e.message : "load failed"));

  useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  useEffect(() => {
    listCreators(false)
      .then(setCreators)
      .catch(() => setCreators([]));
    listSeries()
      .then(async (series) => {
        const lists = await Promise.all(
          series.map((s) => listEpisodeHistory(s.id).catch(() => [] as Episode[])),
        );
        setEpisodes(lists.flat());
      })
      .catch(() => setEpisodes([]));
  }, []);

  const creatorName = useMemo(() => {
    const map = new Map(creators.map((c) => [c.id, c.name]));
    return (id: number | null) => (id ? (map.get(id) ?? `#${id}`) : "");
  }, [creators]);

  const episodeLabel = useMemo(() => {
    const map = new Map(
      episodes.map((e) => [e.id, `Ep${e.episode_number} ${e.title}`]),
    );
    return (id: number | null) => (id ? (map.get(id) ?? `#${id}`) : "");
  }, [episodes]);

  const onCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createQaNote({
        target_type: targetType,
        episode_id: targetType === "episode" ? Number(episodeId) : null,
        creator_id:
          targetType === "creator"
            ? Number(creatorId)
            : targetType === "episode" && creatorId
              ? Number(creatorId)
              : null,
        title,
        body,
      });
      setTitle("");
      setBody("");
      setEpisodeId("");
      setCreatorId("");
      refresh();
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "create failed");
    }
  };

  const onToggle = async (note: QaNote) => {
    try {
      await updateQaNoteStatus(note.id, note.status === "open" ? "done" : "open");
      refresh();
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "update failed");
    }
  };

  const onDelete = async (id: number) => {
    try {
      await deleteQaNote(id);
      refresh();
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "delete failed");
    }
  };

  const onExport = () => {
    const lines = ["# CreatorLab QA notes", ""];
    for (const n of notes) {
      const tag =
        n.target_type === "episode"
          ? `episode ${episodeLabel(n.episode_id)}`
          : n.target_type === "creator"
            ? `creator ${creatorName(n.creator_id)}`
            : "general";
      lines.push(`## [${n.status}] ${n.title || "(untitled)"} — ${tag}`);
      if (n.body) lines.push("", n.body);
      lines.push("", `_${n.created_at}_`, "");
    }
    const blob = new Blob([lines.join("\n")], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "qa-notes.md";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <main style={{ fontFamily: "system-ui", padding: 24, maxWidth: 800 }}>
      <p>
        <Link to="/dashboard">← Dashboard</Link>
      </p>
      <h1>QA notes (Sprint 26.6)</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      <p style={{ fontSize: 12, color: "#555" }}>
        Jot anything that needs work while testing CreatorLab — tagged to an
        episode, a creator, or general. Export as markdown when done.
      </p>

      <form
        onSubmit={onCreate}
        style={{ display: "grid", gap: 8, maxWidth: 560, marginBottom: 24 }}
      >
        <label>
          Target{" "}
          <select
            value={targetType}
            onChange={(e) => setTargetType(e.target.value as QaTargetType)}
          >
            {TARGETS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>
        {targetType === "episode" && (
          <label>
            Episode{" "}
            <select
              value={episodeId}
              onChange={(e) => setEpisodeId(e.target.value)}
              required
            >
              <option value="">— pick an episode —</option>
              {episodes.map((ep) => (
                <option key={ep.id} value={ep.id}>
                  {ep.title} · Ep{ep.episode_number} (#{ep.id})
                </option>
              ))}
            </select>
          </label>
        )}
        {(targetType === "creator" || targetType === "episode") && (
          <label>
            Creator{" "}
            <select
              value={creatorId}
              onChange={(e) => setCreatorId(e.target.value)}
              required={targetType === "creator"}
            >
              <option value="">— pick a creator —</option>
              {creators.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
        )}
        <input
          placeholder="Title (e.g. Hank voice too fast)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <textarea
          placeholder="What did you notice? What should change?"
          value={body}
          onChange={(e) => setBody(e.target.value)}
          rows={3}
        />
        <div>
          <button type="submit">Add note</button>
        </div>
      </form>

      <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 12 }}>
        <label>
          Show{" "}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as QaStatus | "all")}
          >
            <option value="all">all</option>
            <option value="open">open</option>
            <option value="done">done</option>
          </select>
        </label>
        <button type="button" onClick={onExport} disabled={notes.length === 0}>
          Export markdown
        </button>
      </div>

      {notes.length === 0 && <p style={{ color: "#777" }}>No notes yet.</p>}
      {notes.map((n) => (
        <article
          key={n.id}
          style={{
            border: "1px solid #ddd",
            borderRadius: 8,
            padding: 12,
            marginBottom: 10,
            opacity: n.status === "done" ? 0.6 : 1,
          }}
        >
          <strong>{n.title || "(untitled)"}</strong>{" "}
          <span style={{ fontSize: 12, color: "#555" }}>
            [{n.status}] {n.target_type}
            {n.target_type === "episode" && ` · ${episodeLabel(n.episode_id)}`}
            {n.creator_id != null && ` · ${creatorName(n.creator_id)}`}
          </span>
          {n.body && <p style={{ margin: "6px 0" }}>{n.body}</p>}
          <p style={{ fontSize: 12, color: "#999", margin: "4px 0" }}>{n.created_at}</p>
          <button type="button" onClick={() => void onToggle(n)}>
            {n.status === "open" ? "Mark done" : "Reopen"}
          </button>{" "}
          <button type="button" onClick={() => void onDelete(n.id)}>
            Delete
          </button>
        </article>
      ))}
    </main>
  );
}
