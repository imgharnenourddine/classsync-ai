"use client";

import type { RefObject } from "react";
import { useResource } from "@/hooks/use-resource";
import type { Breakpoint, Role, Transcript } from "@/types/api";
import type { TranscriptGroup, TranscriptState } from "./transcript";
import { groupTranscriptRows } from "./transcript";
import { TranscriptBookmark } from "./student-tools";

export function TranscriptFeed({ id, role, rows, partial, jump, listRef }: {
  id: string;
  role?: Role;
  rows: Transcript[];
  partial?: TranscriptState["partial"];
  jump?: number;
  listRef: RefObject<HTMLOListElement | null>;
}) {
  if (role === "student") return <StudentTranscriptFeed id={id} rows={rows} partial={partial} jump={jump} listRef={listRef} />;
  return <TranscriptPassages id={id} rows={rows} partial={partial} jump={jump} listRef={listRef} />;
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

function TranscriptPassages({ id, rows, partial, jump, savedOffsets, onSaved, listRef }: {
  id: string;
  rows: Transcript[];
  partial?: TranscriptState["partial"];
  jump?: number;
  savedOffsets?: Set<number>;
  onSaved?: () => void;
  listRef: RefObject<HTMLOListElement | null>;
}) {
  const groups = groupTranscriptRows(rows);
  return <ol ref={listRef} className="max-h-[55vh] overflow-auto px-1" aria-label="Transcript passages">
    {groups.map((group) => <TranscriptPassage key={group.start_ms} id={id} group={group} jump={jump} savedOffsets={savedOffsets} onSaved={onSaved} />)}
    {partial && <li className="grid grid-cols-[3.25rem_minmax(0,1fr)] gap-3 py-3" data-offset={partial.start_ms}>
      <span className="pt-3 text-right font-mono text-xs tabular-nums text-muted-foreground">{clock(partial.start_ms)}</span>
      <div className="min-w-0 rounded-lg border border-primary/20 bg-primary/[0.035] p-3">
        <div className="mb-1.5 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-primary">
          <span className="size-1.5 animate-pulse rounded-full bg-primary" />Live transcription
        </div>
        <p className="break-words text-[15px] italic leading-7 text-foreground">{partial.text}</p>
        {savedOffsets && <div className="mt-1 flex justify-end"><TranscriptBookmark id={id} offset={partial.start_ms} initiallySaved={savedOffsets.has(partial.start_ms)} onSaved={onSaved} /></div>}
      </div>
    </li>}
  </ol>;
}

function TranscriptPassage({ id, group, jump, savedOffsets, onSaved }: {
  id: string;
  group: TranscriptGroup;
  jump?: number;
  savedOffsets?: Set<number>;
  onSaved?: () => void;
}) {
  const highlighted = group.rows.some((row) => jump === row.start_ms);
  return <li className={`group grid grid-cols-[3.25rem_minmax(0,1fr)] gap-3 border-b border-border/60 py-4 last:border-b-0 ${highlighted ? "rounded-lg bg-accent/60 px-2" : ""}`} data-offset={group.start_ms}>
    <span className="pt-1 text-right font-mono text-xs tabular-nums tracking-tight text-muted-foreground">{clock(group.start_ms)}</span>
    <div className="min-w-0">
      <p className="whitespace-pre-wrap break-words text-[15px] leading-7 text-foreground">
        {group.rows.map((row, index) => <span data-offset={row.start_ms} key={row.seq}>{index > 0 && " "}{row.text}</span>)}
      </p>
      {savedOffsets && <div className="mt-1 flex justify-end opacity-100 transition-opacity sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100">
        <TranscriptBookmark id={id} offset={group.start_ms} initiallySaved={savedOffsets.has(group.start_ms)} onSaved={onSaved} />
      </div>}
    </div>
  </li>;
}

function clock(ms: number) {
  const seconds = Math.floor(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
