"use client";

import { useState } from "react";
import { BookOpenText } from "lucide-react";
import { ActionForm, panelClass } from "@/components/action-form";
import { useSession } from "@/features/auth/session";
import type { LectureRecap as Recap } from "@/types/api";
import { CitationDetails } from "./student-tools";

export function LectureRecap({ id, onJump }: { id: string; onJump?: (offset: number) => void }) {
  const { api } = useSession();
  const [recap, setRecap] = useState<Recap>();

  return <section className={panelClass} aria-labelledby="recap-title">
    <div className="flex items-start gap-3">
      <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-accent text-primary"><BookOpenText size={18} /></span>
      <div>
        <h2 id="recap-title" className="text-xl font-semibold">Lecture recap</h2>
        <p className="mt-1 text-sm text-muted-foreground">Generate a study summary from the saved transcript and open the passages it cites.</p>
      </div>
    </div>
    <ActionForm action={recap ? "Regenerate summary" : "Generate summary"} run={async () => {
      setRecap(undefined);
      setRecap(await api.json<Recap>(`/sessions/${id}/recap`, { method: "POST" }));
    }} />
    {recap?.status === "insufficient_sources" && <p role="status" className="text-sm text-muted-foreground">There isn’t enough indexed transcript evidence for a cited recap yet.</p>}
    {recap?.status === "ready" && <div className="space-y-3 border-t pt-4">
      <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">{recap.summary}</p>
      <ul className="flex flex-wrap gap-2" aria-label="Recap sources">
        {recap.citations.map((citation) => <CitationDetails key={citation.source_id} citation={citation} onJump={onJump} sessionId={id} />)}
      </ul>
    </div>}
  </section>;
}
