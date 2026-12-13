import type { QaNote, QaNoteCreate, QaStatus, QaTargetType } from "../types/qa";

const env = import.meta.env as Record<string, string | undefined>;
const BASE = `${env.VITE_API_URL ?? "http://localhost:8000"}/api/qa`;

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API ${res.status}: ${detail}`);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const listQaNotes = (opts?: {
  status?: QaStatus | "all";
  targetType?: QaTargetType | "all";
}): Promise<QaNote[]> => {
  const params = new URLSearchParams();
  if (opts?.status && opts.status !== "all") params.set("status", opts.status);
  if (opts?.targetType && opts.targetType !== "all") params.set("target_type", opts.targetType);
  const qs = params.toString();
  return req<QaNote[]>(qs ? `${BASE}?${qs}` : BASE);
};

export const createQaNote = (payload: QaNoteCreate): Promise<QaNote> =>
  req<QaNote>(BASE, { method: "POST", body: JSON.stringify(payload) });

export const updateQaNoteStatus = (id: number, status: QaStatus): Promise<QaNote> =>
  req<QaNote>(`${BASE}/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });

export const deleteQaNote = (id: number): Promise<void> =>
  req<void>(`${BASE}/${id}`, { method: "DELETE" });
