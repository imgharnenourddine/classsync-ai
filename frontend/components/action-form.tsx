"use client";

import { useState, type FormEvent, type ReactNode } from "react";
import { Button } from "@/components/ui/button";

export const fieldClass = "w-full rounded-lg border bg-card px-3 py-2 text-base";
export const panelClass = "min-w-0 space-y-4 rounded-xl border bg-card p-4 md:p-5";

export function ActionForm({ action, children, run, variant = "default", disabled = false }: {
  action: string;
  children?: ReactNode;
  run: (fields: FormData) => Promise<unknown>;
  variant?: "default" | "outline";
  disabled?: boolean;
}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    setPending(true);
    setError("");
    try {
      await run(fields);
      form.reset();
    } catch (error) {
      setError(error instanceof Error ? error.message : "Try again.");
    } finally {
      setPending(false);
    }
  }
  return (
    <form onSubmit={submit} className="grid gap-2">
      {children}
      {error && <p className="text-sm text-destructive" role="alert">{error}</p>}
      <Button type="submit" variant={variant} className="w-fit" disabled={pending || disabled}>{pending ? "Please wait…" : action}</Button>
    </form>
  );
}

export function LoadStatus({ error, loading }: { error?: string; loading: boolean }) {
  if (error) return <p role="alert" className="text-sm text-destructive">{error}</p>;
  if (loading) return <p role="status" className="text-sm text-muted-foreground">Loading…</p>;
  return null;
}
