"use client";

import { useEffect, useRef, useState } from "react";
import { BookOpenText, MessageSquareText, Send } from "lucide-react";
import { ActionForm, fieldClass, LoadStatus } from "@/components/action-form";
import { FormPopup } from "@/components/form-popup";
import { Button } from "@/components/ui/button";
import { useSession } from "@/features/auth/session";
import { useResource } from "@/hooks/use-resource";
import { cn } from "@/lib/utils";
import type { Escalation, Question } from "@/types/api";
import { CitationDetails } from "./student-tools";

export function LectureChat({ id, activity, archived, onJump, active = true, spacious = false }: {
  id: string;
  activity?: number;
  archived?: boolean;
  active?: boolean;
  spacious?: boolean;
  onJump?: (offset: number) => void;
}) {
  const { api } = useSession();
  const path = `/sessions/${id}`;
  const questions = useResource<Question[]>(`${path}/questions`, true, activity);
  const escalations = useResource<Escalation[]>(`${path}/escalations`, true, activity);
  const retry = useRef<{ text: string; key: string; source: string }>(null);
  const scroll = useRef<HTMLOListElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const [draft, setDraft] = useState("");
  const [source, setSource] = useState("transcript");
  const [sending, setSending] = useState(false);
  const [optimistic, setOptimistic] = useState<Question>();
  const history = questions.data ?? [];
  const hasOptimistic = optimistic && !history.some((item) => item.question_id === optimistic.question_id);
  const turns = hasOptimistic ? [optimistic, ...history] : history;

  useEffect(() => {
    if (active && scroll.current) scroll.current.scrollTop = scroll.current.scrollHeight;
  }, [active, questions.data, optimistic, sending]);

  return <section
    className={cn("min-w-0 overflow-hidden rounded-2xl border bg-card", spacious && "flex h-[max(34rem,calc(100dvh-13rem))] flex-col")}
    aria-label="Lecture chat"
  >
    <header className={cn("lecture-cover flex shrink-0 items-center gap-3 border-b p-4 sm:p-6", spacious && "sm:px-8")}>
      <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary text-primary-foreground"><MessageSquareText size={19} /></span>
      <div className="min-w-0">
        <h2 className={cn("text-lg font-semibold tracking-tight sm:text-xl", spacious && "sm:text-2xl")}>Chat with the lecture</h2>
        <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">Grounded in class sources. Your questions are private.</p>
      </div>
    </header>
    {(questions.error || escalations.error || !questions.data) && <div className="px-4 pt-3"><LoadStatus error={questions.error ?? escalations.error} loading={!questions.data} /></div>}
    {!turns.length && questions.data && <div className={cn("grid min-h-40 place-items-center px-4 py-5 text-center sm:min-h-60", spacious && !sending && "flex-1")}>
      <div className="grid justify-items-center gap-2">
        <BookOpenText className="text-primary" size={22} />
        <p className="font-semibold">What would you like to understand?</p>
        {!archived && <div className="mt-1 flex flex-wrap justify-center gap-2">
          {["Explain the teacher’s example", "What are the key concepts?"].map((prompt) =>
            <Button size="small" variant="outline" key={prompt} disabled={sending} onClick={() => { setDraft(prompt); input.current?.focus(); }}>{prompt}</Button>,
          )}
        </div>}
      </div>
    </div>}
    <ol ref={scroll} aria-label="Recent conversation" className={cn(
      "space-y-5 overflow-y-auto px-4 sm:px-6",
      spacious ? "min-h-0 flex-1 sm:px-8" : "max-h-[54dvh]",
      spacious && !turns.length && questions.data && !sending && "flex-none",
      (turns.length > 0 || sending) && "py-5",
    )}>
      {[...turns].reverse().map((turn) => {
        const escalation = escalations.data?.find((entry) => entry.question_id === turn.question_id);
        return <li key={turn.question_id} className={cn("grid min-w-0 gap-2", spacious && "mx-auto max-w-5xl")}>
          <p className="ml-5 max-w-[90%] sm:max-w-[76%] justify-self-end whitespace-pre-wrap break-words rounded-xl rounded-br-sm bg-primary px-3 py-2 text-sm text-primary-foreground">{turn.question}</p>
          <div className="mr-3 max-w-[95%] justify-self-start space-y-2 rounded-xl sm:max-w-[82%] rounded-bl-sm border bg-background p-3">
            <p className="text-xs font-semibold text-primary">ClassSync AI</p>
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">{turn.answer.text}</p>
            {!!turn.answer.citations.length && <ul className="flex flex-wrap gap-2" aria-label="Answer sources">
              {turn.answer.citations.map((citation) => <CitationDetails key={citation.source_id} citation={citation} onJump={onJump} sessionId={id} />)}
            </ul>}
            {escalation && <p className="break-words text-xs text-muted-foreground">{escalation.answer ? `Teacher: ${escalation.answer}` : `Teacher follow-up: ${escalation.status}`}</p>}
            {!archived && turn.can_escalate && escalations.data && !escalation && <FormPopup title="Share question with your teacher" description="Your teacher will receive the text of this question."
              trigger={<Button size="small" variant="outline"><Send size={14} />Share with teacher</Button>} action="Send to teacher" run={async (fields) => {
                if (!fields.has("consent")) return;
                await api.post(`/questions/${turn.question_id}/escalate`, { consent: true });
                escalations.refresh();
                questions.refresh();
              }}>
              <label className="flex items-start gap-2 text-sm"><input name="consent" type="checkbox" required className="mt-1" /> I agree to share this question with the teacher.</label>
            </FormPopup>}
          </div>
        </li>;
      })}
      {sending && <li role="status" className="rounded-lg bg-background px-3 py-2 text-sm text-muted-foreground">Searching lecture sources…</li>}
    </ol>
    {!archived && <div className={cn("shrink-0 border-t bg-background/50 p-4 sm:p-5", spacious && "sm:px-8")}>
      <ActionForm action="Send question" run={async (fields) => {
        const text = String(fields.get("question")).trim();
        const source = String(fields.get("source"));
        if (!text) throw new Error("Enter a question.");
        if (retry.current?.text !== text || retry.current?.source !== source) retry.current = { text, source, key: crypto.randomUUID() };
        setSending(true);
        try {
          const answer = await api.post<Omit<Question, "question">>(`${path}/${source === "transcript" ? "chat" : "ask"}`, {
            question: text, client_request_id: retry.current.key,
          });
          setOptimistic({ ...answer, question: text });
          setDraft("");
          retry.current = null;
          questions.refresh();
        } finally {
          setSending(false);
        }
      }}>
        <label className="grid gap-1 text-sm font-medium">Your question
          <textarea ref={input} className={cn(fieldClass, spacious && "min-h-24 resize-y sm:min-h-28")} name="question" value={draft} onChange={(event) => setDraft(event.target.value)}
            placeholder="Ask a question or follow up…" required maxLength={2000} rows={2} readOnly={sending} />
        </label>
        <label className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">Search in
          <select className="min-h-8 rounded-md border bg-card px-2 text-sm" name="source" value={source} onChange={(event) => setSource(event.target.value)}>
            <option value="transcript">This lecture’s transcript</option>
            <option value="classroom">Transcript and course materials</option>
          </select>
        </label>
      </ActionForm>
    </div>}
  </section>;
}
