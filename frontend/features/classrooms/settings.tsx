"use client";

import { ActionForm, fieldClass, LoadStatus } from "@/components/action-form";
import { Settings2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Popup } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useSession } from "@/features/auth/session";
import { useResource } from "@/hooks/use-resource";
import type { Classroom } from "@/types/api";

type EnrollmentRow = { id: string; student_id: string; status: string };

export function ClassroomSettings({ classroom, refresh }: { classroom: Classroom; refresh: () => void }) {
  const { api } = useSession();
  const path = `/classes/${classroom.id}`;
  const roster = useResource<EnrollmentRow[]>(`${path}/enrollments`, true);
  return <Popup title="Class settings" description="Update the class details or manage student access."
    trigger={<Button variant="outline"><Settings2 size={16} />Settings</Button>}>
    <div className="grid items-start gap-5">
      <div className="space-y-4">
        <ActionForm key={JSON.stringify([classroom.name, classroom.description])} action="Save class" run={async (fields) => {
          await api.patch(path, { name: String(fields.get("name")).trim(), description: String(fields.get("description")).trim() });
          refresh();
        }}>
          <label className="grid gap-1 text-sm">Class name<Input name="name" required maxLength={120} defaultValue={classroom.name} /></label>
          <label className="grid gap-1 text-sm">Description<textarea className={fieldClass} name="description" maxLength={4000} defaultValue={classroom.description} /></label>
        </ActionForm>
        <ActionForm action="Archive class" variant="outline" run={async () => {
          await api.remove(path);
          refresh();
        }}>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" required /> Confirm class archive</label>
        </ActionForm>
      </div>
      <section className="min-w-0 space-y-2">
        <h2 className="font-semibold">Enrollments</h2>
        <LoadStatus error={roster.error} loading={!roster.data} />
        {roster.data?.length === 0 && <p className="text-sm text-muted-foreground">No students have joined.</p>}
        {roster.data?.map((entry) => <div key={entry.id} className="space-y-2 border-t pt-2">
          <p className="break-all text-sm">Student {entry.student_id}</p>
          <p className="text-sm capitalize text-muted-foreground">{entry.status}</p>
          {entry.status === "active" && <ActionForm action="Revoke access" variant="outline" run={async () => {
            await api.remove(`${path}/enrollments/${entry.id}`);
            roster.refresh();
          }}>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" required /> Confirm revoke access</label>
          </ActionForm>}
        </div>)}
      </section>
    </div>
  </Popup>;
}
