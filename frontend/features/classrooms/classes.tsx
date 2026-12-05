"use client";

import { ArrowRight, BookOpen, Clock3, Copy, FileText, KeyRound, Plus, Search, Video } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ActionForm } from "@/components/action-form";
import { FormPopup } from "@/components/form-popup";
import { PageHeading } from "@/components/page-heading";
import { Popup } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useSession } from "@/features/auth/session";
import { ClassroomSettings } from "./settings";
import type { Classroom, Enrollment, Lecture, Resource } from "@/types/api";

const panel = "rounded-xl border bg-card p-5";
const label = "grid gap-1 text-sm font-medium";
const message = (error: unknown) => error instanceof Error ? error.message : "Try again.";

function useData<T>(load: (signal: AbortSignal) => Promise<T>, updates: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    load(controller.signal).then(
      (value) => { if (!controller.signal.aborted) setData(value); },
      (error) => { if (!controller.signal.aborted) setError(message(error)); },
    );
    return () => controller.abort();
  }, [load, revision, updates]);
  return { data, error, refresh: () => setRevision((value) => value + 1) };
}

export function ClassList() {
  const { api, user, workspace } = useSession();
  const router = useRouter();
  const teacher = user?.role === "teacher";
  const role = teacher ? "teacher" : "student";
  const load = useCallback((signal: AbortSignal) => api.list<Classroom>("/classes", signal), [api]);
  const { data, error, refresh } = useData(load, `${workspace.revisions.classes}:${workspace.revisions.membership}`);

  async function save(fields: FormData) {
    if (teacher) {
      const classroom = await api.post<Classroom>("/classes", {
        name: String(fields.get("name")).trim(),
        description: String(fields.get("description")).trim(),
      });
      router.push(`/teacher/classes/${classroom.id}`);
    } else {
      const enrollment = await api.post<Enrollment>("/classes/join", { join_code: String(fields.get("join_code")).trim() });
      router.push(`/student/classes/${enrollment.class_id}`);
    }
  }

  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<"active" | "archived">("active");
  const active = data?.filter((item) => !item.archived_at) ?? [];
  const archived = data?.filter((item) => item.archived_at) ?? [];
  const visible = (filter === "active" ? active : archived).filter((item) =>
    `${item.name} ${item.description}`.toLowerCase().includes(search.trim().toLowerCase()),
  );
  const action = teacher ? "Create class" : "Join class";

  return <>
    <PageHeading title="Your classes" description={teacher ? "Manage teaching materials and open your next lecture." : "Open a class to follow lectures and find course materials."} action={
      <FormPopup title={teacher ? "Create a class" : "Join a class"} description={teacher ? "Give your class a name to get a code you can share with students." : "Enter the class code shared by your teacher."}
        action={action} run={save} trigger={<Button>{teacher ? <Plus size={17} /> : <KeyRound size={16} />}{action}</Button>}>
        {teacher ? <>
          <label className={label}>Class name<Input name="name" required maxLength={120} placeholder="Computer Networks" /></label>
          <label className={label}>Description <textarea name="description" maxLength={4000} rows={3} className="rounded-lg border bg-card p-3 text-base" /></label>
        </> : <label className={label}>Class code<Input name="join_code" required minLength={8} maxLength={32} autoCapitalize="none" spellCheck={false} /></label>}
      </FormPopup>
    } />
    <section className="overflow-hidden rounded-xl border bg-card" aria-label="Class list">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b bg-background/80 p-3 sm:px-5">
        <div className="inline-flex gap-1 rounded-lg border bg-card p-1" aria-label="Filter classes">
          <Button size="small" variant={filter === "active" ? "default" : "ghost"} aria-pressed={filter === "active"} onClick={() => setFilter("active")}>Active{data && ` (${active.length})`}</Button>
          <Button size="small" variant={filter === "archived" ? "default" : "ghost"} aria-pressed={filter === "archived"} onClick={() => setFilter("archived")}>Archived{data && ` (${archived.length})`}</Button>
        </div>
        <label className="relative w-full sm:w-60">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input aria-label="Search classes" placeholder="Search classes" value={search} onChange={(event) => setSearch(event.target.value)} className="min-h-10 pl-9 text-sm" />
        </label>
      </div>
      {error && <div className="space-y-2 p-5"><p role="alert" className="text-sm text-destructive">{error}</p><Button variant="outline" onClick={refresh}>Retry</Button></div>}
      {!error && !data && <div className="space-y-3 p-5" role="status"><span className="sr-only">Loading classes…</span><div className="h-12 rounded-lg bg-background motion-safe:animate-pulse" /><div className="h-12 rounded-lg bg-background motion-safe:animate-pulse" /></div>}
      {data && visible.length === 0 && <div className="grid justify-items-center gap-3 px-5 py-12 text-center">
        <span className="grid size-12 place-items-center rounded-xl border bg-accent text-primary"><BookOpen size={22} /></span>
        <p className="font-semibold">{search.trim() ? "No matching classes" : `No ${filter} classes`}</p>
        <p className="max-w-xs text-sm text-muted-foreground">{search.trim() ? "Try a different search." : filter === "active" ? teacher ? "Create a class to share lectures and materials." : "Join with a code from your teacher." : "Archived classes will appear here."}</p>
      </div>}
      {visible.length > 0 && <ul className="divide-y">{visible.map((item) =>
        <li key={item.id}>
          <Link href={`/${role}/classes/${item.id}`} className="group grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-3 px-4 py-4 transition-colors hover:bg-background sm:gap-4 sm:px-5">
            <span className="grid size-10 place-items-center rounded-lg border bg-accent text-primary"><BookOpen size={18} /></span>
            <span className="min-w-0">
              <span className="block break-words font-semibold group-hover:text-primary">{item.name}</span>
              {item.description && <span className="mt-0.5 block truncate text-sm text-muted-foreground">{item.description}</span>}
            </span>
            <ArrowRight size={17} className="text-muted-foreground group-hover:text-primary" aria-hidden="true" />
          </Link>
        </li>,
      )}</ul>}
      {data && visible.length > 0 && <p className="border-t px-5 py-3 text-xs text-muted-foreground">{visible.length} {visible.length === 1 ? "class" : "classes"}</p>}
    </section>
  </>;
}

export function ClassDetail({ id }: { id: string }) {
  const { api, user, workspace } = useSession();
  const path = `/classes/${encodeURIComponent(id)}`;
  const load = useCallback(async (signal: AbortSignal) => {
    const classroom = await api.json<Classroom>(path, { signal });
    const [lectures, resources] = await Promise.all([
      api.list<Lecture>(`${path}/sessions`, signal),
      api.list<Resource>(`${path}/resources`, signal),
    ]);
    return { classroom, lectures, resources };
  }, [api, path]);
  const { revisions } = workspace;
  const { data, error, refresh } = useData(load, `${revisions.classes}:${revisions.membership}:${revisions.lectures}:${revisions.materials}`);
  const [section, setSection] = useState<"lectures" | "materials">("lectures");
  const [downloadError, setDownloadError] = useState("");
  const [copyStatus, setCopyStatus] = useState("");

  async function download(resource: Resource) {
    setDownloadError("");
    try {
      const blob = await api.file(`/resources/${resource.id}/download`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = resource.filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      setDownloadError(message(error));
    }
  }

  if (!data) return error ? <div><p role="alert" className="mb-3 text-destructive">{error}</p><Button variant="outline" onClick={refresh}>Retry</Button></div> : <p role="status">Loading classroom…</p>;
  if (error) return <div><p role="alert" className="mb-3 text-destructive">{error}</p><Button variant="outline" onClick={refresh}>Retry</Button></div>;
  const { classroom, lectures, resources } = data;
  const canEdit = user?.id === classroom.teacher_id && !classroom.archived_at;

  return (
    <>
      <PageHeading title={classroom.name} description={classroom.description} action={
        canEdit && <div className="flex flex-wrap gap-2">
          {classroom.join_code && <Popup title="Invite students" description="Students can use this code from the web app or the Chrome side panel."
            trigger={<Button variant="outline"><KeyRound size={16} />Class code</Button>}>
            <div className="flex flex-wrap items-center gap-2">
              <code className="break-all rounded-lg border bg-background px-3 py-2 text-sm font-semibold">{classroom.join_code}</code>
              <Button onClick={async () => {
                try {
                  await navigator.clipboard.writeText(classroom.join_code!);
                  setCopyStatus("Class code copied.");
                } catch {
                  setCopyStatus("Select the class code to copy it.");
                }
              }}><Copy size={16} /> Copy code</Button>
            </div>
            <p role="status" className="mt-2 text-sm text-muted-foreground">{copyStatus}</p>
          </Popup>}
          <ClassroomSettings classroom={classroom} refresh={refresh} />
        </div>
      }>
        {classroom.archived_at && <span className="rounded-md border bg-background px-2 py-1 text-xs font-semibold">Archived</span>}
      </PageHeading>
      <nav aria-label="Class sections" className="flex flex-wrap gap-2 border-b pb-3">
        <Button size="small" variant={section === "lectures" ? "default" : "ghost"} aria-pressed={section === "lectures"} onClick={() => setSection("lectures")}><Video size={16} />Lectures ({lectures.length})</Button>
        <Button size="small" variant={section === "materials" ? "default" : "ghost"} aria-pressed={section === "materials"} onClick={() => setSection("materials")}><FileText size={16} />Course materials ({resources.length})</Button>
      </nav>
      {section === "lectures" && <section className="space-y-4">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-xl font-semibold"><Video size={19} className="text-primary" />Lectures</h2>
            {canEdit && <FormPopup title="Create a lecture" description="Create a session to open when you are ready to teach." action="Create lecture"
              trigger={<Button size="small"><Plus size={15} />New lecture</Button>} run={async (fields) => {
                await api.post(`${path}/sessions`, { title: String(fields.get("title")).trim() });
                refresh();
              }}><label className={label}>Lecture title<Input name="title" required maxLength={160} /></label></FormPopup>}
          </div>
          {lectures.length ? <ul className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-3">{[...lectures].sort((a, b) => Number(b.status === "live") - Number(a.status === "live")).map((lecture) => (
            <li key={lecture.id} className="flex min-w-0 flex-col overflow-hidden rounded-xl border bg-card">
              <div className="lecture-cover flex items-start justify-between gap-2 border-b p-4">
                <span className="grid size-10 place-items-center rounded-lg border bg-card text-primary"><Video size={19} /></span>
                <span className={`rounded-md border px-2 py-1 text-xs font-semibold capitalize ${lecture.status === "live" ? "bg-primary text-primary-foreground" : "bg-card text-muted-foreground"}`}>{lecture.archived_at ? "Archived" : lecture.status}</span>
              </div>
              <div className="flex flex-1 flex-col gap-2 p-4">
                <h3 className="break-words text-lg font-semibold">{lecture.title}</h3>
                <p className="text-sm text-muted-foreground">{lecture.archived_at ? "Lecture history" : lecture.status === "live" ? "Transcription is in progress." : lecture.status === "completed" ? "Review the transcript and checkpoints." : "This lecture has yet to start."}</p>
                {lecture.started_at && <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Clock3 size={14} /><time dateTime={lecture.started_at}>{new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(lecture.started_at))}</time>
                </p>}
                <Link href={`/${user?.role}/sessions/${lecture.id}`} className="mt-auto flex w-fit items-center gap-2 rounded-md py-2 text-sm font-semibold text-primary hover:underline">
                  {lecture.status === "live" ? "Open live lecture" : lecture.status === "completed" ? "Review lecture" : "Open lecture"} <ArrowRight size={16} />
                </Link>
              {canEdit && !lecture.archived_at && lecture.status === "draft" && <details>
                <summary className="cursor-pointer text-sm text-primary">Edit draft</summary>
                <ActionForm action="Save title" run={async (fields) => {
                  await api.patch(`/sessions/${lecture.id}`, { title: String(fields.get("title")).trim() });
                  refresh();
                }}>
                  <label className={label}>Lecture title<Input key={lecture.title} name="title" defaultValue={lecture.title} required maxLength={160} /></label>
                </ActionForm>
              </details>}
              {canEdit && !lecture.archived_at && lecture.status !== "live" && <details>
                <summary className="cursor-pointer text-sm text-primary">Archive options</summary>
                <ActionForm action="Archive lecture" run={async () => {
                  await api.remove(`/sessions/${lecture.id}`);
                  refresh();
                }}><label className="flex items-center gap-2 text-sm"><input type="checkbox" required /> Confirm archive</label></ActionForm>
              </details>}
              </div>
            </li>
          ))}</ul> : <p className="rounded-xl border border-dashed bg-background p-6 text-sm text-muted-foreground">No lectures yet.</p>}
        </section>}
        {section === "materials" && <section className={panel}>
          <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="flex items-center gap-2 text-xl font-semibold"><FileText size={19} className="text-primary" />Course materials</h2>
            <div className="flex flex-wrap gap-2">
              {canEdit && <FormPopup title="Upload course material" description="Add a PDF that enrolled students can access." action="Upload PDF"
                trigger={<Button size="small"><Plus size={15} />Upload PDF</Button>} run={async (fields) => {
                  fields.set("title", String(fields.get("title")).trim());
                  await api.post(`${path}/resources`, fields);
                  refresh();
                }}>
                <label className={label}>Resource title<Input name="title" required maxLength={160} /></label>
                <label className={label}>PDF file<Input type="file" name="file" accept="application/pdf,.pdf" required /></label>
              </FormPopup>}
            </div>
          </div>
          {downloadError && <p role="alert" className="text-destructive">{downloadError}</p>}
          {resources.length ? <ul className="divide-y">{resources.map((resource) => (
            <li key={resource.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0"><p className="break-words font-medium">{resource.title}</p><p className="text-sm capitalize text-muted-foreground">{resource.status}</p></div>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" onClick={() => void download(resource)}>Download PDF</Button>
                {canEdit && ["pending", "failed"].includes(resource.status) && <ActionForm action={resource.status === "failed" ? "Retry indexing" : "Index PDF"} run={async () => {
                  try {
                    await api.json(`/resources/${resource.id}/reindex`, { method: "POST" });
                  } finally {
                    refresh();
                  }
                }} />}
              </div>
              {canEdit && <details className="w-full space-y-2">
                <summary className="cursor-pointer text-sm text-primary">Manage PDF</summary>
                <ActionForm action="Save PDF title" run={async (fields) => {
                  await api.patch(`/resources/${resource.id}`, { title: String(fields.get("title")).trim() });
                  refresh();
                }}><label className={label}>Title<Input key={resource.title} name="title" defaultValue={resource.title} required maxLength={160} /></label></ActionForm>
                <ActionForm action="Delete PDF" run={async () => {
                  await api.remove(`/resources/${resource.id}`);
                  refresh();
                }}><label className="flex items-center gap-2 text-sm"><input type="checkbox" required /> Confirm delete</label></ActionForm>
              </details>}
            </li>
          ))}</ul> : <p className="text-muted-foreground">No PDFs yet.</p>}

        </section>}
    </>
  );
}
