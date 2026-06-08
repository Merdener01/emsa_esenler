// API client — all calls to FastAPI backend

const BASE = "/api";

export type NodeState = "locked" | "available" | "in_progress" | "passed" | "skipped";
export type NodeType = "diagnostic" | "video" | "stage" | "sales_module";

export interface NodeSummary {
  node_id: string;
  parent_id: string | null;
  type: NodeType;
  title: string;
  title_en: string;
  position: number;
  gate: string;
  subtopic: string | null;
  badge_reward: string | null;
  required_badge: string | null;
  state: NodeState;
  has_badge_to_unlock: boolean;
}

export interface ContentInfo {
  youtube_id: string;
  title: string;
  duration_sec: number | null;
}

export interface QuestionOption {
  key: string;
  text: string;
}

export interface Question {
  id: string;
  prompt: string;
  difficulty: number;
  options: QuestionOption[];
  transcript_ref: { start_sec: number; end_sec: number } | null;
}

export interface NodeDetail {
  node_id: string;
  type: NodeType;
  title: string;
  title_en: string;
  state: NodeState;
  gate: string;
  attempt_count: number;
  content: ContentInfo | null;
  questions: Question[];
}

export interface SubmitResult {
  passed: boolean;
  score: number;
  total: number;
  badge: string | null;
  unlocked_nodes: string[];
  feedback: {
    question_id: string;
    correct: boolean;
    message: string;
    video_jump_to_sec: number | null;
  }[];
  reason: string | null;
}

export interface DiagnosticResult {
  skipped_nodes: string[];
  available_nodes: string[];
  recommended_start: string | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }
  return res.json();
}

// Users
export const login = (pseudonym: string, lang = "tr") =>
  request<{ id: string; pseudonym: string; lang: string }>("/users/login", {
    method: "POST",
    body: JSON.stringify({ pseudonym, lang }),
  });

export const myBadges = (pseudonym: string) =>
  request<{ badge: string; awarded_at: string }[]>(
    `/users/me/badges?pseudonym=${encodeURIComponent(pseudonym)}`
  );

// Journeys
export const startJourney = (journeyKey: string, pseudonym: string) =>
  request<{ journey_key: string; nodes: NodeSummary[] }>(
    `/journeys/${journeyKey}/start?pseudonym=${encodeURIComponent(pseudonym)}`,
    { method: "POST" }
  );

export const getTree = (journeyKey: string, pseudonym: string) =>
  request<NodeSummary[]>(
    `/journeys/${journeyKey}/tree?pseudonym=${encodeURIComponent(pseudonym)}`
  );

export const submitDiagnostic = (
  journeyKey: string,
  pseudonym: string,
  responses: { question_id: string; chosen_key: string }[]
) =>
  request<DiagnosticResult>(`/journeys/${journeyKey}/diagnostic/submit`, {
    method: "POST",
    body: JSON.stringify({ pseudonym, responses }),
  });

// Nodes
export const getNode = (nodeId: string, pseudonym: string) =>
  request<NodeDetail>(
    `/nodes/${nodeId}?pseudonym=${encodeURIComponent(pseudonym)}`
  );

export const startNode = (nodeId: string, pseudonym: string) =>
  request<{ node_id: string; state: NodeState; content: ContentInfo | null; questions: Question[] }>(
    `/nodes/${nodeId}/start`,
    { method: "POST", body: JSON.stringify({ pseudonym }) }
  );

export const submitNode = (
  nodeId: string,
  pseudonym: string,
  answers: { question_id: string; chosen_key: string }[]
) =>
  request<SubmitResult>(`/nodes/${nodeId}/submit`, {
    method: "POST",
    body: JSON.stringify({ pseudonym, answers }),
  });

export const completeNode = (nodeId: string, pseudonym: string) =>
  request<SubmitResult>(`/nodes/${nodeId}/complete`, {
    method: "POST",
    body: JSON.stringify({ pseudonym }),
  });

export const retryNode = (nodeId: string, pseudonym: string) =>
  request<{ questions: Question[] }>(`/nodes/${nodeId}/retry`, {
    method: "POST",
    body: JSON.stringify({ pseudonym }),
  });

// Waitlist
export const joinWaitlist = (email: string, career_key: string) =>
  request<{ success: boolean }>("/waitlist", {
    method: "POST",
    body: JSON.stringify({ email, career_key }),
  });
