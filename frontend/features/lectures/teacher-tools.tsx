"use client";

import { ActionForm, fieldClass, LoadStatus, panelClass } from "@/components/action-form";
import { useSession } from "@/features/auth/session";
import { useResource } from "@/hooks/use-resource";
import type { Analytics, Escalation, Report } from "@/types/api";

function ReportViewer({ path, activity }: { path: string; activity?: number }) {
  const { api } = useSession();
  const report = useResource<Report>(`${path}/report`, false, activity);
  const summary = report.data?.aggregate_json;
  return <section className={panelClass}>
    <h2 className="text-xl font-semibold">Lecture report</h2>
    <LoadStatus error={report.error} loading={!report.data} />
    {summary && <dl className="grid grid-cols-[1fr_auto] gap-2 text-sm">
      <dt>Transcript segments</dt><dd>{summary.transcript_segments}</dd>
      <dt>Checkpoints</dt><dd>{summary.checkpoints}</dd>
      <dt>Questions</dt><dd>{summary.question_count}</dd>
      <dt>Unresolved questions</dt><dd>{summary.unresolved_questions}</dd>
      <dt>Students participating</dt><dd>{summary.participating_students ?? "Unmeasured"}</dd>
    </dl>}
    {!!summary?.recommendations.length && <ul className="list-disc space-y-1 pl-5 text-sm">{summary.recommendations.map((text, index) => <li key={index}>{text}</li>)}</ul>}
    <ActionForm action="Generate report" variant="outline" run={async () => {
      await api.json(`${path}/report/generate`, { method: "POST" });
      report.refresh();
    }} />
  </section>;
}

export function TeacherTools({ id, completed, activity }: { id: string; completed: boolean; activity?: number }) {
  const { api } = useSession();
  const path = `/sessions/${id}`;
  const analytics = useResource<Analytics>(`${path}/analytics`, false, activity);
  const escalations = useResource<Escalation[]>(`${path}/escalations`, true, activity);
  return <>
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <h2 className="text-2xl font-semibold">Teacher dashboard</h2>
    </div>
    <div className="grid items-start gap-4 md:grid-cols-2">
      <section className={panelClass}>
        <h3 className="text-xl font-semibold">Class difficulties</h3>
        <LoadStatus error={analytics.error} loading={!analytics.data} />
        {analytics.data?.groups.length === 0 && <p className="text-sm text-muted-foreground">No difficulty groups meet the minimum of {analytics.data.min_group_size} students.</p>}
        {analytics.data?.groups.map((item) => <article key={item.concept_key} className="space-y-1 border-t pt-3">
          <h4 className="break-words font-semibold">{item.label}</h4>
          <p className="text-sm text-muted-foreground">{item.distinct_students} students · {item.signal_count} signals</p>
          <p className="break-words text-sm">{item.recommendation}</p>
        </article>)}
      </section>
      <section className={panelClass}>
        <h3 className="text-xl font-semibold">Questions shared with you</h3>
        <LoadStatus error={escalations.error} loading={!escalations.data} />
        {escalations.data?.length === 0 && <p className="text-sm text-muted-foreground">No students have shared questions with you.</p>}
        {escalations.data?.map((item) => <article key={item.id} className="space-y-2 border-t pt-3">
          <h4 className="break-words font-semibold">{item.question}</h4>
          <p className="text-sm capitalize text-muted-foreground">{item.status}{item.index_status && ` · Index ${item.index_status}`}</p>
          {item.answer && <p className="whitespace-pre-wrap break-words text-sm">{item.answer}</p>}
          {(item.status === "pending" || item.index_status === "failed") && <ActionForm action={item.answer ? "Retry indexing" : "Send answer"} run={async (fields) => {
            const answer = item.answer ?? String(fields.get("answer")).trim();
            if (!answer) throw new Error("Enter an answer.");
            await api.post(`/escalations/${item.id}/answer`, { text: answer });
            escalations.refresh();
          }}>
            {!item.answer && <label className="grid gap-1 text-sm">Your answer<textarea className={fieldClass} name="answer" required maxLength={8000} rows={3} /></label>}
          </ActionForm>}
        </article>)}
      </section>
      {completed && <ReportViewer path={path} activity={activity} />}
    </div>
  </>;
}
