// Keep aligned with contracts/openapi.yaml.
export type Role = "teacher" | "student";
export type User = { id: string; email: string; display_name: string; role: Role };
export type Login = { access_token: string; token_type: "bearer"; expires_in: number; user: User };
export type Classroom = {
  id: string;
  teacher_id: string;
  name: string;
  description: string;
  join_code: string | null;
  archived_at: string | null;
};
export type Enrollment = { class_id: string };
export type Lecture = {
  id: string;
  class_id: string;
  title: string;
  status: string;
  started_at?: string | null;
  ended_at?: string | null;
  archived_at: string | null;
};
export type Transcript = {
  id: string;
  seq: number;
  start_ms: number;
  end_ms: number;
  text: string;
  version: number;
};
export type Checkpoint = {
  id: string;
  concept: string;
  summary: string;
  start_ms: number;
  end_ms: number;
};
export type Resource = { id: string; title: string; status: string; filename: string };
export type Page<T> = { items: T[]; total: number; limit: number; offset: number };

export type Breakpoint = { id: string; checkpoint_id: string | null; timestamp_ms: number; note: string | null; status: string };
export type Citation = {
  source_id: string;
  source_type: string;
  excerpt: string;
  page: number | null;
  start_ms: number | null;
  end_ms: number | null;
};
export type Source = Citation & { resource_id: string | null; session_id: string | null };
export type Question = {
  question_id: string;
  question: string;
  answer: { text: string; citations: Citation[] };
  can_escalate: boolean;
};
export type Escalation = {
  id: string;
  question_id: string;
  question: string;
  status: string;
  answer: string | null;
  index_status: string | null;
};
export type Difficulty = { concept_key: string; label: string; distinct_students: number; signal_count: number; recommendation: string };
export type Analytics = { groups: Difficulty[]; min_group_size: number };
export type Report = { generated_at: string; aggregate_json: {
  participating_students: number | null;
  transcript_segments: number;
  checkpoints: number;
  question_count: number;
  unresolved_questions: number;
  recommendations: string[];
} };
export type Memory = { id: string; concept_key: string; status: string; evidence_count: number; note: string | null; preference: string | null };

export type LectureRecap = { status: "ready" | "insufficient_sources"; summary: string; citations: Citation[] };
export type PracticeAction = "respond" | "hint" | "reveal" | "debrief";
export type PracticeState = {
  id: string;
  phase: string;
  status: "active" | "completed" | "cancelled";
  version: number;
  message: string;
  available_actions: PracticeAction[];
  sources: Citation[];
};
