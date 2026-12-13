export type QaTargetType = "general" | "episode" | "creator";
export type QaStatus = "open" | "done";

export interface QaNote {
  id: number;
  target_type: QaTargetType;
  episode_id: number | null;
  creator_id: number | null;
  title: string;
  body: string;
  status: QaStatus;
  created_at: string;
  updated_at: string;
}

export interface QaNoteCreate {
  target_type: QaTargetType;
  episode_id?: number | null;
  creator_id?: number | null;
  title: string;
  body: string;
}
