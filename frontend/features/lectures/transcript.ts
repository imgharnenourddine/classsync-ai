import type { Transcript } from "../../types/api";

export type TranscriptCorrection = { seq: number; text: string; version: number; deleted?: boolean };
export type TranscriptState = {
  rows: Record<number, Transcript>;
  corrections: Record<number, TranscriptCorrection>;
  partial?: Pick<Transcript, "seq" | "text" | "start_ms">;
};

export function emptyTranscript(): TranscriptState {
  return { rows: {}, corrections: {} };
}

export function applyFinal(state: TranscriptState, row: Transcript): TranscriptState {
  const previous = state.rows[row.seq];
  if (previous && previous.version > row.version) return state;
  const correction = state.corrections[row.seq];
  const rows = { ...state.rows };
  if (correction?.deleted && correction.version >= row.version) delete rows[row.seq];
  else rows[row.seq] = correction && correction.version > row.version ? { ...row, ...correction } : row;
  return { ...state, rows, partial: state.partial?.seq === row.seq ? undefined : state.partial };
}

export function applyCorrection(state: TranscriptState, correction: TranscriptCorrection): TranscriptState {
  const row = state.rows[correction.seq];
  if (Math.max(row?.version ?? 0, state.corrections[correction.seq]?.version ?? 0) >= correction.version) return state;
  const rows = { ...state.rows };
  if (correction.deleted) delete rows[correction.seq];
  else if (row) rows[correction.seq] = { ...row, ...correction };
  return {
    ...state,
    rows,
    corrections: { ...state.corrections, [correction.seq]: correction },
    partial: state.partial?.seq === correction.seq ? undefined : state.partial,
  };
}

export function transcriptStartAt(state: TranscriptState, offset: number): number | undefined {
  const rows = Object.values(state.rows);
  return (
    rows.find((row) => row.start_ms === offset) ??
    rows.find((row) => row.start_ms < offset && offset <= row.end_ms)
  )?.start_ms;
}
