"use client";

import { useEffect, useState, type Dispatch, type SetStateAction } from "react";
import { useSession } from "@/features/auth/session";
import { lectureSocketUrl, sendControl } from "@/services/lecture-socket";
import type { Checkpoint, Lecture, Transcript } from "@/types/api";
import { applyCorrection, applyFinal, emptyTranscript, type TranscriptCorrection, type TranscriptState } from "./transcript";

type Event =
  | { type: "transcript.final"; data: Transcript }
  | { type: "transcript.partial"; data: NonNullable<TranscriptState["partial"]> }
  | { type: "transcript.corrected"; data: TranscriptCorrection }
  | { type: "checkpoint.created" | "checkpoint.updated"; data: Checkpoint }
  | { type: "checkpoint.deleted"; data: { id: string } }
  | { type: "collective_difficulty.detected" | "escalation.created" | "escalation.resolved" | "question.answered" | "breakpoint.updated" | "report.ready"; data: unknown }
  | { type: "session.started" | "session.ended"; data: { status: string } };

type Envelope = Event & { session_id: string; event_id: string };

export type LectureState = { lecture?: Lecture; transcript: TranscriptState; checkpoints: Checkpoint[]; activity?: number };

function applyEvent(state: LectureState, event: Event): LectureState {
  switch (event.type) {
    case "transcript.final":
      return { ...state, transcript: applyFinal(state.transcript, event.data) };
    case "transcript.corrected":
      return { ...state, transcript: applyCorrection(state.transcript, event.data) };
    case "transcript.partial":
      if (state.transcript.rows[event.data.seq] || state.transcript.corrections[event.data.seq]?.deleted) return state;
      return { ...state, transcript: { ...state.transcript, partial: event.data } };
    case "checkpoint.created":
    case "checkpoint.updated": {
      const checkpoint = event.data;
      return { ...state, checkpoints: [...state.checkpoints.filter((item) => item.id !== checkpoint.id), checkpoint] };
    }
    case "checkpoint.deleted":
      return { ...state, checkpoints: state.checkpoints.filter((item) => item.id !== event.data.id) };
    case "collective_difficulty.detected":
    case "escalation.created":
    case "escalation.resolved":
    case "question.answered":
    case "breakpoint.updated":
    case "report.ready":
      return { ...state, activity: (state.activity ?? 0) + 1 };
    case "session.started":
    case "session.ended":
      return {
        ...state,
        lecture: state.lecture && { ...state.lecture, status: event.data.status },
        transcript: event.type === "session.ended" ? { ...state.transcript, partial: undefined } : state.transcript,
      };
    default:
      return state;
  }
}

export function useLecture(id: string): {
  state: LectureState;
  setState: Dispatch<SetStateAction<LectureState>>;
  connection: string;
  error: string;
  retry: () => void;
} {
  const { api, token, signOut } = useSession();
  const [state, setState] = useState<LectureState>({ transcript: emptyTranscript(), checkpoints: [] });
  const [connection, setConnection] = useState("Connecting");
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    if (!token) return;
    const authToken = token;
    const lifetime = new AbortController();
    let socket: WebSocket | undefined;
    let reconnect: ReturnType<typeof setTimeout> | undefined;
    let attempt = 0;
    const path = `/sessions/${encodeURIComponent(id)}`;

    function open() {
      if (lifetime.signal.aborted) return;
      let ws: WebSocket;
      try {
        ws = new WebSocket(lectureSocketUrl(id));
      } catch {
        setError("Check the configured live connection URL.");
        setConnection("Disconnected");
        return;
      }
      socket = ws;
      const sync = new AbortController();
      let synchronized = false;
      let syncing = false;
      const pending: Envelope[] = [];
      const seen = new Set<string>();
      let failure = "";
      const readyTimer = setTimeout(() => ws.close(), 12_000);
      let heartbeat: ReturnType<typeof setInterval> | undefined;
      let lastResponse = Date.now();

      async function synchronize() {
        if (syncing) return;
        syncing = true;
        clearTimeout(readyTimer);
        try {
          // Re-read older rows too. Corrections and deletions can happen while offline.
          const [lecture, rows, checkpoints] = await Promise.all([
            api.json<Lecture>(path, { signal: sync.signal }),
            api.list<Transcript>(`${path}/transcript?after_seq=-1`, sync.signal),
            api.list<Checkpoint>(`${path}/checkpoints`, sync.signal),
          ]);
          if (sync.signal.aborted || lifetime.signal.aborted) return;
          const transcript = emptyTranscript();
          for (const row of rows) transcript.rows[row.seq] = row;
          const pendingEvents = pending.slice();
          setState((previous) => pendingEvents.reduce(applyEvent, { lecture, transcript, checkpoints, activity: (previous.activity ?? 0) + 1 }));
          pending.length = 0;
          attempt = 0;
          synchronized = true;
          setConnection("Connected");
          setError("");
        } catch {
          if (!sync.signal.aborted) ws.close();
        }
      }

      ws.onopen = () => {
        sendControl(ws, { type: "auth", token: authToken });
        sendControl(ws, { type: "ping" });
        heartbeat = setInterval(() => {
          if (Date.now() - lastResponse > 22_000) ws.close();
          else if (ws.readyState === WebSocket.OPEN) sendControl(ws, { type: "ping" });
        }, 8_000);
      };
      ws.onmessage = ({ data }) => {
        if (lifetime.signal.aborted || typeof data !== "string") return;
        lastResponse = Date.now();
        let message;
        try { message = JSON.parse(data); } catch { return; }
        if (!message || typeof message !== "object") return;
        if (message.type === "ping") sendControl(ws, { type: "pong" });
        if (message.type === "ping" || message.type === "pong") {
          void synchronize();
          return;
        }
        if (message.type === "error") {
          failure = message.data?.message ?? "Could not open the live lecture.";
          return;
        }
        if (message.session_id !== id || typeof message.event_id !== "string" || !message.data || seen.has(message.event_id)) return;
        seen.add(message.event_id);
        if (seen.size > 2048) seen.delete(seen.values().next().value!);
        if (synchronized) setState((previous) => applyEvent(previous, message));
        else if (pending.length < 2048) pending.push(message);
        else ws.close();
      };
      ws.onclose = ({ code }) => {
        clearTimeout(readyTimer);
        clearInterval(heartbeat);
        sync.abort();
        if (lifetime.signal.aborted) return;
        if (code === 4401) {
          signOut();
          return;
        }
        if (code === 4403 || code === 4404) {
          setState({ transcript: emptyTranscript(), checkpoints: [] });
          setConnection("Disconnected");
          setError(failure || "You no longer have access to this lecture.");
          return;
        }
        setConnection("Reconnecting");
        setError(failure);
        setState((previous) => ({ ...previous, transcript: { ...previous.transcript, partial: undefined } }));
        reconnect = setTimeout(open, Math.min(1000 * 2 ** Math.min(attempt++, 4), 15_000));
      };
    }

    setError("");
    setConnection("Connecting");
    void api.json<Lecture>(path, { signal: lifetime.signal }).then(
      (lecture) => {
        if (lifetime.signal.aborted) return;
        setState((previous) => ({ ...previous, lecture }));
        open();
      },
      (error: Error) => {
        if (lifetime.signal.aborted) return;
        setState({ transcript: emptyTranscript(), checkpoints: [] });
        setConnection("Disconnected");
        setError(error.message);
      },
    );

    return () => {
      lifetime.abort();
      clearTimeout(reconnect);
      socket?.close();
    };
  }, [api, id, revision, signOut, token]);

  return { state, setState, connection, error, retry: () => setRevision((value) => value + 1) };
}
