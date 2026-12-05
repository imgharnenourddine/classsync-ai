"use client";

import type { ReactNode } from "react";
import { BookmarkCheck, ListChecks } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useResource } from "@/hooks/use-resource";
import type { Breakpoint, Checkpoint } from "@/types/api";
import { EditCheckpoint } from "./transcript-edit";
import { BookmarkButton, timestamp } from "./student-tools";

export function CheckpointTimeline({ id, checkpoints, className, canSave, canEdit, onJump }: {
  id: string;
  checkpoints: Checkpoint[];
  className?: string;
  canSave?: boolean;
  canEdit?: boolean;
  onJump: (offset: number) => void;
}) {
  return <section className={`min-w-0 rounded-xl border bg-card p-4 sm:p-5 ${className ?? ""}`}>
    <header className="mb-4">
      <h2 className="flex items-center gap-2 text-lg font-semibold"><ListChecks className="text-primary" size={18} />Concept checkpoints</h2>
      {canSave && <p className="mt-1 text-sm text-muted-foreground">Save a concept you want to revisit after class.</p>}
    </header>
    {!checkpoints.length && <p className="rounded-lg border border-dashed bg-background p-3 text-sm text-muted-foreground">Checkpoints appear as concepts are detected in the transcript.</p>}
    {canSave
      ? <StudentCheckpoints id={id} checkpoints={checkpoints} onJump={onJump} />
      : <CheckpointList checkpoints={checkpoints} onJump={onJump} canEdit={canEdit} />}
  </section>;
}

function StudentCheckpoints({ id, checkpoints, onJump }: { id: string; checkpoints: Checkpoint[]; onJump: (offset: number) => void }) {
  const markers = useResource<Breakpoint[]>(`/sessions/${id}/breakpoints`, true);
  return <CheckpointList checkpoints={checkpoints} onJump={onJump} renderAction={(checkpoint) => {
    if (markers.data?.some((marker) => marker.checkpoint_id === checkpoint.id)) {
      return <p className="flex items-center gap-1.5 text-sm font-medium text-primary"><BookmarkCheck size={16} />Saved for review</p>;
    }
    if (!markers.data) return null;
    return <BookmarkButton id={id} offset={checkpoint.start_ms} checkpointId={checkpoint.id} onSaved={markers.refresh} />;
  }} />;
}

function CheckpointList({ checkpoints, onJump, canEdit, renderAction }: {
  checkpoints: Checkpoint[];
  onJump: (offset: number) => void;
  canEdit?: boolean;
  renderAction?: (checkpoint: Checkpoint) => ReactNode;
}) {
  return <ol className="space-y-3">{[...checkpoints].sort((a, b) => a.start_ms - b.start_ms).map((checkpoint) =>
    <li className="min-w-0 space-y-2 rounded-lg border bg-background p-3" key={checkpoint.id}>
      <Button size="small" variant="ghost" className="min-h-7 px-1.5 py-0 font-mono text-xs text-primary" onClick={() => onJump(checkpoint.start_ms)}>
        {timestamp(checkpoint.start_ms)}–{timestamp(checkpoint.end_ms)}
        <span className="sr-only"> Jump to {checkpoint.concept} in the transcript</span>
      </Button>
      <h3 className="break-words font-semibold">{checkpoint.concept}</h3>
      <p className="break-words text-sm leading-relaxed text-muted-foreground">{checkpoint.summary}</p>
      {renderAction?.(checkpoint)}
      {canEdit && <EditCheckpoint checkpoint={checkpoint} />}
    </li>,
  )}</ol>;
}
