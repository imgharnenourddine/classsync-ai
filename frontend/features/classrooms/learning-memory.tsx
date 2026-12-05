"use client";

import { useState } from "react";
import { ActionForm, fieldClass, LoadStatus, panelClass } from "@/components/action-form";
import { PageHeading } from "@/components/page-heading";
import { Input } from "@/components/ui/input";
import { useSession } from "@/features/auth/session";
import { useResource } from "@/hooks/use-resource";
import type { Classroom, Memory } from "@/types/api";

function ClassMemory({ id }: { id: string }) {
  const { api } = useSession();
  const memory = useResource<Memory[]>(`/classes/${id}/memory`, true);
  return <section className={panelClass}>
    <LoadStatus error={memory.error} loading={!memory.data} />
    {memory.data?.length === 0 && <p className="text-sm text-muted-foreground">No learning evidence has been recorded for this class.</p>}
    {memory.data?.map((entry) => <article className="space-y-2 border-b pb-4 last:border-b-0 last:pb-0" key={entry.id}>
      <h2 className="break-words text-lg font-semibold">{entry.concept_key.replaceAll("_", " ")}</h2>
      <p className="text-sm capitalize text-muted-foreground">{entry.status.replaceAll("_", " ")} · {entry.evidence_count} recorded items</p>
      <ActionForm key={JSON.stringify([entry.note, entry.preference])} action="Save preference and note" variant="outline" run={async (fields) => {
        await api.patch(`/memory/${entry.id}`, {
          note: String(fields.get("note")).trim() || null,
          preference: String(fields.get("preference")).trim() || null,
        });
        memory.refresh();
      }}>
        <label className="grid gap-1 text-sm">Learning preference<Input name="preference" defaultValue={entry.preference ?? ""} maxLength={250} /></label>
        <label className="grid gap-1 text-sm">Personal note<textarea className={fieldClass} name="note" defaultValue={entry.note ?? ""} maxLength={1200} /></label>
      </ActionForm>
    </article>)}
  </section>;
}

export function LearningMemory() {
  const classes = useResource<Classroom[]>("/classes", true);
  const [selection, setSelection] = useState("");
  const selected = classes.data?.find((entry) => entry.id === selection)?.id ?? classes.data?.[0]?.id;
  return <>
    <PageHeading title="Learning memory" description="Review recorded concepts and keep your own notes and learning preferences." />
    <LoadStatus error={classes.error} loading={!classes.data} />
    {classes.data?.length === 0 && <p className="text-muted-foreground">Join a class to view your learning memory.</p>}
    {!!classes.data?.length && <label className="grid max-w-sm gap-1 text-sm">Class
      <select className={fieldClass} value={selected} onChange={(event) => setSelection(event.target.value)}>
        {classes.data.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select>
    </label>}
    {selected && <ClassMemory key={selected} id={selected} />}
  </>;
}
