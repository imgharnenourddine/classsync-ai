import type { Transcript } from "../../types/api";

export type TranscriptCorrection = { seq: number; text: string; version: number; deleted?: boolean };
export type TranscriptState = {
  rows: Record<number, Transcript>;
  corrections: Record<number, TranscriptCorrection>;
  partial?: Pick<Transcript, "seq" | "text" | "start_ms">;
};

export type TranscriptGroup = { start_ms: number; end_ms: number; rows: Transcript[] };

/** Present adjacent three-second provider windows as one readable passage. */
export function groupTranscriptRows(rows: Transcript[], maxGapMs = 1500): TranscriptGroup[] {
  const groups: TranscriptGroup[] = [];
  for (const row of [...rows].sort((a, b) => a.seq - b.seq)) {
    const previous = groups.at(-1);
    if (previous && row.start_ms - previous.end_ms <= maxGapMs) {
      previous.rows.push(row);
      previous.end_ms = Math.max(previous.end_ms, row.end_ms);
    } else {
      groups.push({ start_ms: row.start_ms, end_ms: row.end_ms, rows: [row] });
    }
  }
  return groups;
}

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
