"use client";

import type { RefObject } from "react";
import { useResource } from "@/hooks/use-resource";
import type { Breakpoint, Role, Transcript } from "@/types/api";
import type { TranscriptGroup, TranscriptState } from "./transcript";
import { groupTranscriptRows } from "./transcript";
import { EditSegment } from "./transcript-edit";
import { TranscriptBookmark } from "./student-tools";

export function TranscriptFeed({ id, role, rows, partial, canEdit, connected, jump, listRef }: {
  id: string;
  role?: Role;
  rows: Transcript[];
  partial?: TranscriptState["partial"];
  canEdit: boolean;
  connected: boolean;
  jump?: number;
  listRef: RefObject<HTMLOListElement | null>;
}) {
  if (role === "student") return <StudentTranscriptFeed id={id} rows={rows} partial={partial} jump={jump} listRef={listRef} />;
  return <TranscriptPassages id={id} rows={rows} partial={partial} canEdit={canEdit && connected} jump={jump} listRef={listRef} />;
}

function StudentTranscriptFeed({ id, rows, partial, jump, listRef }: {
  id: string;
  rows: Transcript[];
  partial?: TranscriptState["partial"];
  jump?: number;
  listRef: RefObject<HTMLOListElement | null>;
}) {
  const markers = useResource<Breakpoint[]>(`/sessions/${id}/breakpoints`, true);
  const savedOffsets = new Set((markers.data ?? [])
    .filter((marker) => marker.status !== "resolved")
    .map((marker) => marker.timestamp_ms));
  return <TranscriptPassages id={id} rows={rows} partial={partial} jump={jump} savedOffsets={savedOffsets} onSaved={markers.refresh} listRef={listRef} />;
}

function TranscriptPassages({ id, rows, partial, canEdit = false, jump, savedOffsets, onSaved, listRef }: {
  id: string;
  rows: Transcript[];
  partial?: TranscriptState["partial"];
  canEdit?: boolean;
  jump?: number;
  savedOffsets?: Set<number>;
  onSaved?: () => void;
  listRef: RefObject<HTMLOListElement | null>;
}) {
  const groups = groupTranscriptRows(rows);
  return <ol ref={listRef} className="max-h-[55vh] divide-y overflow-auto" aria-label="Transcript passages">
    {groups.map((group) => <TranscriptPassage key={group.start_ms} id={id} group={group} canEdit={canEdit} jump={jump} savedOffsets={savedOffsets} onSaved={onSaved} />)}
    {partial && <li className="grid grid-cols-[3.25rem_minmax(0,1fr)] gap-2 py-3 text-muted-foreground" data-offset={partial.start_ms}>
      <span className="font-mono text-sm">{clock(partial.start_ms)}</span>
      <div className="min-w-0 space-y-1">
        <p className="text-[11px] font-semibold uppercase tracking-wide text-primary">Live transcription</p>
        <p className="break-words italic">{partial.text}</p>
        {savedOffsets && <TranscriptBookmark id={id} offset={partial.start_ms} initiallySaved={savedOffsets.has(partial.start_ms)} onSaved={onSaved} />}
      </div>
    </li>}
  </ol>;
}

function TranscriptPassage({ id, group, canEdit, jump, savedOffsets, onSaved }: {
  id: string;
  group: TranscriptGroup;
  canEdit: boolean;
  jump?: number;
  savedOffsets?: Set<number>;
  onSaved?: () => void;
}) {
  const highlighted = group.rows.some((row) => jump === row.start_ms);
  return <li className={`grid grid-cols-[3.25rem_minmax(0,1fr)] gap-2 py-3 ${highlighted ? "bg-accent" : ""}`} data-offset={group.start_ms}>
    <span className="font-mono text-sm text-muted-foreground">{clock(group.start_ms)}</span>
    <div className="min-w-0 space-y-2">
      <p className="whitespace-pre-wrap break-words leading-relaxed">
        {group.rows.map((row, index) => <span data-offset={row.start_ms} key={row.seq}>{index > 0 && " "}{row.text}</span>)}
      </p>
      {canEdit && <div className="flex flex-wrap items-center gap-1">
        {group.rows.map((row) => <EditSegment key={row.seq} row={row} compact />)}
      </div>}
      {savedOffsets && <TranscriptBookmark id={id} offset={group.start_ms} initiallySaved={savedOffsets.has(group.start_ms)} onSaved={onSaved} />}
    </div>
  </li>;
}

function clock(ms: number) {
  const seconds = Math.floor(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
