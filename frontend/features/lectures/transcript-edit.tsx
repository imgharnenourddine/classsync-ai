"use client";

import { ActionForm, fieldClass } from "@/components/action-form";
import { useSession } from "@/features/auth/session";
import type { Checkpoint } from "@/types/api";

export function EditCheckpoint({ checkpoint }: { checkpoint: Checkpoint }) {
  const { api } = useSession();
  const path = `/checkpoints/${checkpoint.id}`;
  return <details className="space-y-2">
    <summary className="cursor-pointer text-sm text-primary">Edit checkpoint</summary>
    <ActionForm key={JSON.stringify([checkpoint.concept, checkpoint.summary])} action="Save checkpoint" variant="outline" run={async (fields) => {
      await api.patch(path, { concept: String(fields.get("concept")).trim(), summary: String(fields.get("summary")).trim() });
    }}>
      <label className="grid gap-1 text-sm">Concept<input className={fieldClass} name="concept" required maxLength={120} defaultValue={checkpoint.concept} /></label>
      <label className="grid gap-1 text-sm">Summary<textarea className={fieldClass} name="summary" required maxLength={1200} defaultValue={checkpoint.summary} /></label>
    </ActionForm>
    <ActionForm action="Delete checkpoint" variant="outline" run={() => api.remove(path)}>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" required /> Confirm delete</label>
    </ActionForm>
  </details>;
}
