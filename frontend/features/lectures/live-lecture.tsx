"use client";

import { ArrowLeft, Captions, ListChecks, MessageSquareText, Mic, MicOff, Square } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { FormPopup } from "@/components/form-popup";
import { PageHeading } from "@/components/page-heading";
import { Button } from "@/components/ui/button";
import { useSession } from "@/features/auth/session";
import type { Lecture } from "@/types/api";
import { openCapture, prepareMicrophone } from "./capture";
import { transcriptStartAt } from "./transcript";
import { useLecture } from "./use-lecture";
import { ReviewMarkers } from "./student-tools";
import { LectureChat } from "./lecture-chat";
import { LectureRecap } from "./lecture-recap";
import { TeacherTools } from "./teacher-tools";
import { CheckpointTimeline } from "./checkpoint-timeline";
import { EditSegment } from "./transcript-edit";

function clock(ms: number) {
  const seconds = Math.floor(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function LiveLecture({ id }: { id: string }) {
  const { api, user, token } = useSession();
  const { state, setState, connection, error, retry } = useLecture(id);
  const [pending, setPending] = useState(false);
  const [captureOffset, setCaptureOffset] = useState<number>();
  const [captureError, setCaptureError] = useState("");
  const [follow, setFollow] = useState(true);
  const [tab, setTab] = useState<"transcript" | "checkpoints">("transcript");
  const [view, setView] = useState<"live" | "chat" | "tools" | "summary">("live");
  const [chatOpened, setChatOpened] = useState(false);
  const [summaryOpened, setSummaryOpened] = useState(false);
  const [jump, setJump] = useState<number>();
  const capture = useRef<Awaited<ReturnType<typeof openCapture>>>(null);
  const captureLifetime = useRef<AbortController>(null);
  const transcriptBox = useRef<HTMLOListElement>(null);
  const lecture = state.lecture;
  const canEdit = user?.role === "teacher" && !!lecture && !lecture.archived_at;
  const canCapture = canEdit && lecture.status !== "completed";
  const isCapturing = captureOffset !== undefined;

  useEffect(() => () => captureLifetime.current?.abort(), []);

  useEffect(() => {
    if (!canCapture) {
      captureLifetime.current?.abort();
      capture.current = null;
      setCaptureOffset(undefined);
    }
  }, [canCapture]);

  useEffect(() => {
    if (follow && transcriptBox.current) transcriptBox.current.scrollTop = transcriptBox.current.scrollHeight;
  }, [follow, state.transcript, tab, view]);

  useEffect(() => {
    if (jump === undefined || view !== "live" || tab !== "transcript") return;
    transcriptBox.current?.querySelector<HTMLElement>(`[data-offset="${jump}"]`)?.scrollIntoView({ block: "nearest" });
  }, [jump, tab, view]);

  function jumpTo(offset: number) {
    setFollow(false);
    setJump(transcriptStartAt(state.transcript, offset));
    setView("live");
    setTab("transcript");
  }

  function updateLecture(result: Lecture) {
    setState((previous) => ({ ...previous, lecture: result }));
  }

  async function start() {
    if (!token || !canCapture || captureLifetime.current) return;
    const controller = new AbortController();
    captureLifetime.current = controller;
    setPending(true);
    setCaptureError("");
    try {
      const microphone = await prepareMicrophone(controller.signal);
      if (lecture?.status === "draft") {
        updateLecture(await api.json<Lecture>(`/sessions/${id}/start`, {
          method: "POST",
          body: JSON.stringify({ consent_confirmed: true }),
          signal: controller.signal,
        }));
      }
      const producer = await openCapture({
        id, token, microphone, signal: controller.signal,
        onLost(message) {
          capture.current = null;
          captureLifetime.current = null;
          setCaptureOffset(undefined);
          setCaptureError(message);
        },
      });
      if (controller.signal.aborted) return;
      capture.current = producer;
      setCaptureOffset(producer.offset);
    } catch (error) {
      if (!controller.signal.aborted) setCaptureError(error instanceof Error ? error.message : "Microphone capture failed.");
      controller.abort();
      if (captureLifetime.current === controller) captureLifetime.current = null;
    } finally {
      setPending(false);
    }
  }

  async function stop() {
    setPending(true);
    setCaptureError("");
    const producer = capture.current;
    try {
      if (producer) {
        try {
          await producer.stop();
        } finally {
          capture.current = null;
          captureLifetime.current?.abort();
          captureLifetime.current = null;
          setCaptureOffset(undefined);
        }
      }
      updateLecture(await api.json<Lecture>(`/sessions/${id}/stop`, { method: "POST" }));
    } catch (error) {
      setCaptureError(error instanceof Error ? error.message : "Could not end the lecture.");
    } finally {
      setPending(false);
    }
  }

  if (!lecture) {
    return error
      ? <div><p role="alert" className="mb-3 text-destructive">{error}</p><Button onClick={retry}>Retry</Button></div>
      : <p role="status">Opening lecture…</p>;
  }

  const rows = Object.values(state.transcript.rows).sort((a, b) => a.seq - b.seq);
  const partial = state.transcript.partial;

  return (
    <>
      <PageHeading title={lecture.title} action={<div className="flex flex-wrap gap-2">
        {canCapture && !isCapturing && <FormPopup title={lecture.status === "draft" ? "Start live transcription" : "Resume microphone"}
          description="ClassSync will capture your microphone and share the transcript with enrolled students. Keep this tab open while you teach in Meet."
          trigger={<Button disabled={pending || connection !== "Connected"}><Mic size={16} />{lecture.status === "draft" ? "Start lecture" : "Resume microphone"}</Button>}
          action="Allow capture" run={async (fields) => { if (fields.has("consent")) await start(); }}>
          <label className="flex items-start gap-2 rounded-lg border bg-background p-3 text-sm"><input name="consent" type="checkbox" required className="mt-1" /> I consent to capturing and transcribing my microphone for this lecture.</label>
        </FormPopup>}
        {canCapture && lecture.status === "live" && <FormPopup title="End this lecture?" description="ClassSync will finish the remaining audio and close the live lecture."
          trigger={<Button variant="outline" disabled={pending}><Square size={15} />End lecture</Button>} action="End lecture" run={stop} />}
      </div>}>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Link href={`/${user?.role}/classes/${lecture.class_id}`} className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline"><ArrowLeft size={14} /> Back to class</Link>
          <span className="rounded-md border bg-background px-2 py-1 font-semibold capitalize">{lecture.archived_at ? "Archived" : lecture.status}</span>
          <span className="inline-flex items-center gap-1.5 rounded-md border bg-card px-2 py-1 text-muted-foreground" role="status">
            <span className={`size-1.5 rounded-full ${connection === "Connected" ? "bg-primary" : "bg-muted-foreground"}`} />{connection}
          </span>
        </div>
      </PageHeading>
      {error && <p role="alert" className="rounded-lg border bg-card p-3 text-sm text-destructive">{error}</p>}
      {canCapture && <div className="flex flex-wrap items-center gap-3 rounded-xl border bg-background px-4 py-3">
        <span className="grid size-8 place-items-center rounded-lg bg-accent text-primary">{isCapturing ? <Mic size={16} /> : <MicOff size={16} />}</span>
        <div>
          <p className="text-sm font-semibold">Teacher microphone</p>
          <p role="status" className="text-xs text-muted-foreground">{pending ? "Working…" : isCapturing ? `On since ${clock(captureOffset)}` : "Off"}</p>
        </div>
        {captureError && <p role="alert" className="text-sm text-destructive">{captureError}</p>}
      </div>}
      <nav className="flex flex-wrap gap-1 border-b pb-2" aria-label="Lecture sections">
        <Button size="small" variant={view === "live" ? "default" : "ghost"} aria-pressed={view === "live"} onClick={() => setView("live")}><Captions size={16} />Live feed</Button>
        {user?.role === "student" && <Button size="small" variant={view === "chat" ? "default" : "ghost"} aria-pressed={view === "chat"} onClick={() => { setChatOpened(true); setView("chat"); }}><MessageSquareText size={16} />Chat with the lecture</Button>}
        <Button size="small" variant={view === "tools" ? "default" : "ghost"} aria-pressed={view === "tools"} onClick={() => setView("tools")}><ListChecks size={16} />{user?.role === "teacher" ? "Teaching tools" : "Review markers"}</Button>
        {lecture.status === "completed" && <Button size="small" variant={view === "summary" ? "default" : "ghost"} aria-pressed={view === "summary"} onClick={() => { setSummaryOpened(true); setView("summary"); }}>Lecture summary</Button>}
      </nav>
      {view === "live" && <>
      <div className="flex flex-wrap gap-2 md:hidden" aria-label="Lecture view">
        <Button variant={tab === "transcript" ? "default" : "outline"} aria-pressed={tab === "transcript"} onClick={() => setTab("transcript")}>Transcript</Button>
        <Button variant={tab === "checkpoints" ? "default" : "outline"} aria-pressed={tab === "checkpoints"} onClick={() => setTab("checkpoints")}>Checkpoints</Button>
      </div>
      <div className="grid items-start gap-5 md:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <section className={`rounded-xl border bg-card p-5 ${tab === "transcript" ? "" : "hidden md:block"}`}>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-xl font-semibold"><Captions className="text-primary" size={19} />Transcript</h2>
            <label className="flex items-center gap-2 text-sm text-muted-foreground">
              <input type="checkbox" className="accent-primary" checked={follow} onChange={(event) => setFollow(event.target.checked)} />
              Auto-scroll
            </label>
          </div>
          {!rows.length && !partial && <div className="grid min-h-44 place-items-center rounded-lg border border-dashed bg-background/70 p-5 text-center">
            <div><Captions className="mx-auto mb-2 text-primary" size={24} /><p className="font-semibold">Waiting for transcript</p>
              <p className="mt-1 text-sm text-muted-foreground">{lecture.status === "completed" ? "This lecture has no saved transcript segments." : "The teacher’s words will appear here once transcription starts."}</p></div>
          </div>}
          <ol ref={transcriptBox} className="max-h-[55vh] divide-y overflow-auto" aria-label="Transcript segments">
            {rows.map((row) => <li key={row.seq} data-offset={row.start_ms} className={`grid grid-cols-[3.25rem_minmax(0,1fr)] gap-2 py-3 ${jump === row.start_ms ? "bg-accent" : ""}`}>
              <span className="font-mono text-sm text-muted-foreground">{clock(row.start_ms)}</span>
              <div className="min-w-0 space-y-2"><p className="whitespace-pre-wrap break-words">{row.text}</p>
                {canEdit && connection === "Connected" && <EditSegment row={row} />}
              </div>
            </li>)}
            {partial && <li className="grid grid-cols-[3.25rem_minmax(0,1fr)] gap-2 py-3 text-muted-foreground">
              <span className="font-mono text-sm">{clock(partial.start_ms)}</span>
              <p className="break-words italic">{partial.text}</p>
            </li>}
          </ol>
        </section>
        <CheckpointTimeline id={id} checkpoints={state.checkpoints} onJump={jumpTo}
          canSave={user?.role === "student" && !lecture.archived_at}
          canEdit={canEdit && connection === "Connected"}
          className={tab === "checkpoints" ? "" : "hidden md:block"} />
      </div>
      </>}
      {chatOpened && user?.role === "student" && <div hidden={view !== "chat"} className="w-full">
        <LectureChat spacious id={id} activity={state.activity} archived={!!lecture.archived_at} onJump={jumpTo} active={view === "chat"} />
      </div>}
      {summaryOpened && lecture.status === "completed" && <div hidden={view !== "summary"}><LectureRecap id={id} onJump={jumpTo} /></div>}
      {view === "tools" && user?.role === "student" && <>
        {!lecture.archived_at && <ReviewMarkers id={id} activity={state.activity} offset={partial?.start_ms ?? rows.at(-1)?.end_ms}
          checkpoints={state.checkpoints} onJump={jumpTo} />}
        <Link className="text-sm font-semibold text-primary underline" href={`/student/pdr/${id}`}>Discovery practice</Link>
      </>}
      {view === "tools" && user?.role === "teacher" && <TeacherTools id={id} activity={state.activity} completed={lecture.status === "completed"} />}
    </>
  );
}
