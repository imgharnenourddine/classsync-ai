"use client";

import { useEffect, useState } from "react";
import { ActionForm, fieldClass, LoadStatus, panelClass } from "@/components/action-form";
import { Bookmark, BookmarkCheck, BookOpenText } from "lucide-react";
import { Popup } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { useSession } from "@/features/auth/session";
import { useResource } from "@/hooks/use-resource";
import type { Breakpoint, Checkpoint, Citation, Source } from "@/types/api";

export function timestamp(ms: number) {
  const seconds = Math.floor(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function sourceLabel(source: Citation) {
  if (source.page != null) return `PDF · page ${source.page}`;
  if (source.start_ms != null) return `Transcript · ${timestamp(source.start_ms)}`;
  return source.source_type.replaceAll("_", " ");
}

export function BookmarkButton({ id, offset, checkpointId, onSaved }: {
  id: string;
  offset?: number;
  checkpointId?: string;
  onSaved?: () => void;
}) {
  const { api } = useSession();
  const [saved, setSaved] = useState<number>();
  return (
    <div className="space-y-2">
      <ActionForm action={checkpointId ? "Save concept for review" : "Mark for review"} variant={checkpointId ? "outline" : "default"} disabled={offset === undefined || !!checkpointId && saved !== undefined} run={async () => {
        if (offset === undefined) return;
        await api.post(`/sessions/${id}/breakpoints`, { timestamp_ms: offset, reason: "not_understood", checkpoint_id: checkpointId ?? null });
        setSaved(offset);
        onSaved?.();
      }} />
      {saved !== undefined && <p role="status" className="text-sm text-muted-foreground">Saved privately at {timestamp(saved)}.</p>}
    </div>
  );
}

export function TranscriptBookmark({ id, offset, initiallySaved = false, onSaved }: {
  id: string;
  offset: number;
  initiallySaved?: boolean;
  onSaved?: () => void;
}) {
  const { api } = useSession();
  const [saved, setSaved] = useState(initiallySaved);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => setSaved(initiallySaved), [initiallySaved]);
  async function save() {
    if (saved || pending) return;
    setPending(true);
    setError("");
    try {
      await api.post(`/sessions/${id}/breakpoints`, {
        timestamp_ms: offset,
        reason: "not_understood",
        checkpoint_id: null,
      });
      setSaved(true);
      onSaved?.();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save this moment.");
    } finally {
      setPending(false);
    }
  }
  const label = saved ? `Saved for review at ${timestamp(offset)}` : `Mark ${timestamp(offset)} for review`;
  return <span className="inline-flex flex-wrap items-center gap-2">
    <Button size="small" variant={saved ? "outline" : "ghost"} className="min-h-8 px-2 text-xs" aria-label={label} title={label} disabled={saved || pending} onClick={() => void save()}>
      {saved ? <BookmarkCheck size={14} /> : <Bookmark size={14} />}
      {pending ? "Saving…" : saved ? "Saved" : "Mark"}
    </Button>
    {error && <span className="text-xs text-destructive" role="alert">{error}</span>}
  </span>;
}

export function CitationDetails({ citation, onJump, sessionId }: { citation: Citation; onJump?: (offset: number) => void; sessionId?: string }) {
  const { api } = useSession();
  const [source, setSource] = useState<Source>();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function open() {
    setSource(undefined);
    setError("");
    setPending(true);
    try {
      setSource(await api.json<Source>(`/sources/${citation.source_id}`));
    } catch (error) {
      setError(error instanceof Error ? error.message : "Source unavailable.");
    } finally {
      setPending(false);
    }
  }
  return <li>
    <Popup title="Source passage" description={sourceLabel(citation)}
      trigger={<Button variant="outline" size="small" onClick={() => void open()}><BookOpenText size={15} />{sourceLabel(citation)}</Button>}>
      {(close) => <div className="space-y-3">
      <LoadStatus error={error} loading={pending} />
      {source && <blockquote className="whitespace-pre-wrap break-words rounded-lg border bg-background p-3 text-sm leading-relaxed">{source.excerpt}</blockquote>}
      {source?.start_ms != null && source.session_id === sessionId && onJump && <Button variant="outline" size="small" onClick={() => {
        if (source.start_ms != null) onJump(source.start_ms);
        close();
      }}>Jump to transcript</Button>}
      </div>}
    </Popup>
  </li>;
}

export function ReviewMarkers({ id, offset, activity, checkpoints = [], onJump }: {
  id: string;
  offset?: number;
  activity?: number;
  checkpoints?: Checkpoint[];
  onJump?: (offset: number) => void;
}) {
  const { api } = useSession();
  const breakpoints = useResource<Breakpoint[]>(`/sessions/${id}/breakpoints`, true, activity);
  return (
    <section className={panelClass}>
      <h2 className="text-xl font-semibold">Review markers</h2>
      <BookmarkButton id={id} offset={offset} onSaved={breakpoints.refresh} />
      {offset === undefined && <p className="text-sm text-muted-foreground">You can save a marker when a transcript timestamp is available.</p>}
      <LoadStatus error={breakpoints.error} loading={!breakpoints.data} />
      {breakpoints.data?.length === 0 && <p className="text-sm text-muted-foreground">No markers saved yet.</p>}
      {breakpoints.data?.map((entry) => {
        const checkpoint = checkpoints.find((item) => item.id === entry.checkpoint_id);
        return <article className="space-y-2 border-t pt-3" key={entry.id}>
        <h3 className="font-semibold">{checkpoint?.concept ?? "Transcript marker"}</h3>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm capitalize text-muted-foreground">{timestamp(entry.timestamp_ms)} · {entry.status}</span>
          {onJump && <Button size="small" variant="ghost" onClick={() => onJump(entry.timestamp_ms)}>Jump to transcript</Button>}
        </div>
        {checkpoint && <p className="break-words text-sm text-muted-foreground">{checkpoint.summary}</p>}
        <ActionForm key={entry.note} action="Save note" variant="outline" run={async (fields) => {
          await api.patch(`/breakpoints/${entry.id}`, { note: String(fields.get("note")).trim() || null });
          breakpoints.refresh();
        }}>
          <label className="grid gap-1 text-sm">Private note<textarea className={fieldClass} name="note" maxLength={1200} defaultValue={entry.note ?? ""} /></label>
        </ActionForm>
        {entry.status !== "resolved" && <ActionForm action="Mark resolved" variant="outline" run={async () => {
          await api.json(`/breakpoints/${entry.id}/resolve`, { method: "POST" });
          breakpoints.refresh();
        }} />}
      </article>;
      })}
    </section>
  );
}
