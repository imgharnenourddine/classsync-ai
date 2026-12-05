"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ActionForm, fieldClass, LoadStatus, panelClass } from "@/components/action-form";
import { PageHeading } from "@/components/page-heading";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useSession } from "@/features/auth/session";
import { ApiError } from "@/services/api";
import type { Lecture, PracticeAction, PracticeState } from "@/types/api";
import { CitationDetails } from "./student-tools";

const actions: Record<Exclude<PracticeAction, "respond">, string> = {
  hint: "Get a hint",
  reveal: "Reveal explanation",
  debrief: "Review what you learned",
};

export function DiscoveryPractice({ id }: { id: string }) {
  const { api } = useSession();
  const [lecture, setLecture] = useState<Lecture>();
  const [practice, setPractice] = useState<PracticeState>();
  const [availability, setAvailability] = useState<"loading" | "ready" | "planned" | "error">("loading");
  const [error, setError] = useState("");
  const retry = useRef<{ id: string; version: number; text: string; key: string }>(null);

  useEffect(() => {
    const controller = new AbortController();
    const signal = controller.signal;
    async function load() {
      try {
        const authorized = await api.json<Lecture>(`/sessions/${id}`, { signal });
        if (signal.aborted) return;
        setLecture(authorized);
        try {
          const history = await api.list<PracticeState>(`/sessions/${id}/pdr`, signal);
          if (signal.aborted) return;
          setPractice(history.find((item) => item.status === "active"));
          setAvailability("ready");
        } catch (error) {
          if (signal.aborted) return;
          if (error instanceof ApiError && (error.status === 404 || error.status === 405)) {
            setAvailability("planned");
          } else {
            throw error;
          }
        }
      } catch (error) {
        if (signal.aborted) return;
        setAvailability("error");
        setError(error instanceof Error ? error.message : "Could not open discovery practice.");
      }
    }
    void load();
    return () => controller.abort();
  }, [api, id]);

  async function turn(action: PracticeAction, fields: FormData) {
    if (!practice || !practice.available_actions.includes(action)) return;
    const version = practice.version;
    const body: { expected_version: number; text?: string; client_request_id?: string } = { expected_version: version };
    if (action === "respond") {
      const text = String(fields.get("answer")).trim();
      if (!text) throw new Error("Enter a response.");
      const attempt = retry.current;
      if (!attempt || attempt.id !== practice.id || attempt.version !== version || attempt.text !== text) {
        retry.current = { id: practice.id, version, text, key: crypto.randomUUID() };
      }
      body.text = text;
      body.client_request_id = retry.current?.key;
    }
    try {
      setPractice(await api.post<PracticeState>(`/pdr/${practice.id}/${action}`, body));
      retry.current = null;
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setPractice(await api.json<PracticeState>(`/pdr/${practice.id}`));
        retry.current = null;
        setError("This practice was updated elsewhere. Review the latest turn and try again.");
        return;
      }
      throw error;
    }
  }

  return <>
    <PageHeading title="Discovery practice" description={lecture?.title}>
      <Link href={lecture ? `/student/sessions/${lecture.id}` : "/student"} className="text-sm font-semibold text-primary hover:underline">← {lecture ? "Back to lecture" : "Your classes"}</Link>
    </PageHeading>
    <LoadStatus loading={availability === "loading"} error={error} />
    {availability === "planned" && <section className={panelClass}>
      <h2 className="text-lg font-semibold">Practice is not enabled for this backend</h2>
      <p className="text-sm text-muted-foreground">Discovery practice will appear here when the PDR engine is available.</p>
    </section>}
    {availability === "ready" && !practice && <section className={panelClass}>
      <h2 className="text-lg font-semibold">Start a practice session</h2>
      <ActionForm action="Start practice" run={async (fields) => {
        const concept = String(fields.get("concept")).trim();
        if (!concept) throw new Error("Enter a topic to practice.");
        setError("");
        setPractice(await api.post<PracticeState>(`/sessions/${id}/pdr`, {
          concept, level: fields.get("level"), time_budget_seconds: 180,
        }));
      }}>
        <label className="grid gap-1 text-sm">Concept<Input name="concept" required maxLength={120} /></label>
        <label className="grid gap-1 text-sm">Level
          <select className={fieldClass} name="level">
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
        </label>
      </ActionForm>
    </section>}
    {availability === "ready" && practice && <section className={panelClass} key={practice.version}>
      <h2 className="text-lg font-semibold capitalize">{practice.phase}</h2>
      <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">{practice.message}</p>
      {!!practice.sources.length && <ul className="flex flex-wrap gap-2" aria-label="Practice sources">
        {practice.sources.map((citation) => <CitationDetails key={citation.source_id} citation={citation} />)}
      </ul>}
      {practice.available_actions.includes("respond") && <ActionForm action="Respond" run={(fields) => turn("respond", fields)}>
        <label className="grid gap-1 text-sm">Your response<textarea className={fieldClass} name="answer" required maxLength={2000} rows={3} /></label>
      </ActionForm>}
      <div className="flex flex-wrap gap-2">
        {(Object.entries(actions) as [keyof typeof actions, string][]).filter(([action]) => practice.available_actions.includes(action)).map(([action, text]) =>
          <ActionForm key={action} action={text} variant="outline" run={(fields) => turn(action, fields)} />,
        )}
      </div>
      {practice.status !== "active" && <Button variant="outline" onClick={() => setPractice(undefined)}>Start another practice</Button>}
    </section>}
  </>;
}
