import { KeyRound } from "lucide-react";
import { FormPopup } from "@/components/form-popup";
import { Brand } from "@/components/brand";
import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import { ActionForm, fieldClass, LoadStatus } from "@/components/action-form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { SessionProvider, useSession } from "@/features/auth/session";
import { BookmarkButton, ReviewMarkers, timestamp } from "@/features/lectures/student-tools";
import { CheckpointTimeline } from "@/features/lectures/checkpoint-timeline";
import { LectureChat } from "@/features/lectures/lecture-chat";
import { LectureRecap } from "@/features/lectures/lecture-recap";
import { transcriptStartAt } from "@/features/lectures/transcript";
import { useLecture } from "@/features/lectures/use-lecture";
import { useResource } from "@/hooks/use-resource";
import type { Classroom, Lecture, Login } from "@/types/api";

const webBase = process.env.NEXT_PUBLIC_WEB_URL ?? "http://localhost:3000";

function PanelLecture({ id, back }: { id: string; back: () => void }) {
  const { state, connection, error, retry } = useLecture(id);
  const [view, setView] = useState<"transcript" | "chat" | "review" | "summary">("transcript");
  const [chatOpened, setChatOpened] = useState(false);
  const [summaryOpened, setSummaryOpened] = useState(false);
  const [jump, setJump] = useState<number>();
  const [follow, setFollow] = useState(true);
  const transcript = useRef<HTMLOListElement>(null);
  useEffect(() => {
    if (view === "transcript" && follow && transcript.current) transcript.current.scrollTop = transcript.current.scrollHeight;
  }, [follow, state.transcript, view]);
  useEffect(() => {
    if (jump === undefined || view !== "transcript") return;
    transcript.current?.querySelector<HTMLElement>(`[data-offset="${jump}"]`)?.scrollIntoView({ block: "nearest" });
  }, [jump, view]);
  function jumpTo(offset: number) {
    setFollow(false);
    setJump(transcriptStartAt(state.transcript, offset));
    setView("transcript");
  }
  const rows = Object.values(state.transcript.rows).sort((a, b) => a.seq - b.seq);
  const partial = state.transcript.partial;
  return <>
    <Button variant="outline" onClick={back}>All lectures</Button>
    <h1 className="break-words text-2xl font-semibold">{state.lecture?.title ?? "Lecture"}</h1>
    <p className="text-sm text-muted-foreground" role="status">{connection}{state.lecture && ` · ${state.lecture.status}`}</p>
    <LoadStatus error={error} loading={!state.lecture} />
    {error && <Button variant="outline" onClick={retry}>Retry</Button>}
    {state.lecture && <>
      <div className="flex flex-wrap gap-2">
        <Button size="small" variant={view === "transcript" ? "default" : "outline"} aria-pressed={view === "transcript"} onClick={() => setView("transcript")}>Transcript</Button>
        <Button size="small" variant={view === "chat" ? "default" : "outline"} aria-pressed={view === "chat"} onClick={() => { setChatOpened(true); setView("chat"); }}>Chat</Button>
        {!state.lecture.archived_at && <Button size="small" variant={view === "review" ? "default" : "outline"} aria-pressed={view === "review"} onClick={() => setView("review")}>Review markers</Button>}
        {state.lecture.status === "completed" && <Button size="small" variant={view === "summary" ? "default" : "outline"} aria-pressed={view === "summary"} onClick={() => { setSummaryOpened(true); setView("summary"); }}>Summary</Button>}
      </div>
      {chatOpened && <div hidden={view !== "chat"}>
        <LectureChat id={id} activity={state.activity} archived={!!state.lecture.archived_at} onJump={jumpTo} active={view === "chat"} />
      </div>}
      {view === "review" && !state.lecture.archived_at && <ReviewMarkers id={id} activity={state.activity} offset={partial?.start_ms ?? rows.at(-1)?.end_ms} checkpoints={state.checkpoints} onJump={jumpTo} />}
      {view === "transcript" && <>
          {!state.lecture.archived_at && <BookmarkButton id={id} offset={partial?.start_ms ?? rows.at(-1)?.end_ms} />}
          <section className="rounded-lg border bg-card p-3">
            <div className="mb-2 flex flex-wrap justify-between gap-2">
              <h2 className="font-semibold">Transcript</h2>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={follow} onChange={(event) => setFollow(event.target.checked)} /> Auto-scroll</label>
            </div>
            {rows.length === 0 && !partial && <p className="text-sm text-muted-foreground">No transcript segments yet.</p>}
            <ol ref={transcript} className="max-h-[55vh] divide-y overflow-auto">
              {rows.map((row) => <li className={`grid grid-cols-[3rem_minmax(0,1fr)] gap-2 py-2 ${jump === row.start_ms ? "bg-accent" : ""}`} key={row.seq} data-offset={row.start_ms}>
                <span className="font-mono text-xs text-muted-foreground">{timestamp(row.start_ms)}</span>
                <p className="whitespace-pre-wrap break-words text-sm">{row.text}</p>
              </li>)}
              {partial && <li className="break-words py-2 text-sm italic text-muted-foreground">{partial.text}</li>}
            </ol>
          </section>
          <CheckpointTimeline id={id} checkpoints={state.checkpoints} onJump={jumpTo} canSave={!state.lecture.archived_at} />
        </>}
      {summaryOpened && state.lecture.status === "completed" && <div hidden={view !== "summary"}><LectureRecap id={id} onJump={jumpTo} /></div>}
      <a href={`${webBase}/student/pdr/${id}`} target="_blank" rel="noreferrer" className="text-sm font-semibold text-primary underline">Discovery practice on the web</a>
      <a href={`${webBase}/student/sessions/${id}`} target="_blank" rel="noreferrer" className="text-sm font-semibold text-primary underline">Open lecture on the web</a>
    </>}
  </>;
}

function Lectures({ classroomId, select }: { classroomId: string; select: (id: string) => void }) {
  const { data, error } = useResource<Lecture[]>(`/classes/${classroomId}/sessions`, true);
  return <section className="space-y-3">
    <h2 className="font-semibold">Lectures</h2>
    <LoadStatus error={error} loading={!data} />
    {data?.length === 0 && <p className="text-sm text-muted-foreground">No lectures yet.</p>}
    {data?.map((lecture) => <button key={lecture.id} onClick={() => select(lecture.id)} className="block w-full break-words rounded-lg border bg-card p-3 text-left hover:bg-accent">
      <span className="block font-medium">{lecture.title}</span>
      <span className="text-sm capitalize text-muted-foreground">{lecture.status}</span>
    </button>)}
  </section>;
}

function Dashboard() {
  const { api } = useSession();
  const classes = useResource<Classroom[]>("/classes", true);
  const [classroom, setClassroom] = useState("");
  const [lecture, setLecture] = useState("");
  if (lecture) return <PanelLecture id={lecture} back={() => setLecture("")} />;
  const selected = classes.data?.find((entry) => entry.id === classroom)?.id ?? classes.data?.[0]?.id;
  return <>
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h1 className="text-2xl font-semibold">Your classes</h1>
      <FormPopup title="Join a class" description="Enter the class code shared by your teacher." action="Join class"
        trigger={<Button size="small"><KeyRound size={15} />Join class</Button>} run={async (fields) => {
          const enrollment = await api.post<{ class_id: string }>("/classes/join", { join_code: String(fields.get("code")).trim() });
          setClassroom(enrollment.class_id);
          classes.refresh();
        }}>
        <label className="grid gap-1 text-sm">Class code<Input name="code" required minLength={8} maxLength={32} spellCheck={false} /></label>
      </FormPopup>
    </div>
    <LoadStatus error={classes.error} loading={!classes.data} />
    {classes.data?.length === 0 && <p className="text-sm text-muted-foreground">Join a class with a code from your teacher.</p>}
    {!!classes.data?.length && <label className="grid gap-1 text-sm">Class
      <select className={fieldClass} value={selected} onChange={(event) => setClassroom(event.target.value)}>
        {classes.data.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select>
    </label>}
    {selected && <Lectures key={selected} classroomId={selected} select={setLecture} />}
  </>;
}

function Panel() {
  const { api, user, loading, signIn, signOut } = useSession();
  return <>
    <header className="flex items-center justify-between gap-2 border-b bg-card px-4 py-3">
      <Brand context="Student side panel" />
      {user && <Button variant="outline" onClick={signOut}>Sign out</Button>}
    </header>
    <main className="space-y-4 p-4">
      {loading ? <p role="status">Opening ClassSync…</p> : user ? <Dashboard key={user.id} /> : <>
        <h1 className="text-2xl font-semibold">Student sign-in</h1>
        <ActionForm action="Sign in" run={async (fields) => {
          const login = await api.post<Login>("/auth/login", {
            email: String(fields.get("email")).trim(), password: String(fields.get("password")),
          });
          if (login.user.role !== "student") throw new Error("Sign in with a student account for the side panel.");
          signIn(login);
        }}>
          <label className="grid gap-1 text-sm">Email<Input type="email" name="email" autoComplete="username" required /></label>
          <label className="grid gap-1 text-sm">Password<Input type="password" name="password" autoComplete="current-password" required maxLength={128} /></label>
        </ActionForm>
        <a href={`${webBase}/register`} target="_blank" rel="noreferrer" className="text-sm font-semibold text-primary underline">Create a student account</a>
      </>}
    </main>
  </>;
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<SessionProvider><Panel /></SessionProvider>);
