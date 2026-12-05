"use client";

import { ArrowRight, AudioLines, Captions, PanelRight } from "lucide-react";
import { Brand } from "@/components/brand";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useSession } from "./session";
import type { Login } from "@/types/api";

export function AuthForm({ register = false }: { register?: boolean }) {
  const { api, loading, user, signIn } = useSession();
  const router = useRouter();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const action = register ? "Create account" : "Sign in";

  useEffect(() => {
    if (user) router.replace(`/${user.role}`);
  }, [router, user]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const credentials = { email: String(fields.get("email")).trim(), password: String(fields.get("password")) };
    setPending(true);
    setError("");
    try {
      if (register) {
        await api.post("/auth/register", {
          ...credentials,
          display_name: String(fields.get("display_name")).trim(),
          role: fields.get("role"),
        });
        router.replace("/login");
      } else {
        signIn(await api.post<Login>("/auth/login", credentials));
      }
    } catch (error) {
      setError(error instanceof Error ? error.message : "Try again.");
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="grid min-h-dvh bg-card lg:grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)]">
      <div className="flex min-h-0 flex-col px-6 py-6 sm:px-12 lg:px-16">
        <section aria-labelledby="auth-title" className="mx-auto my-auto w-full max-w-sm py-10">
          <Link href="/login" className="mb-5 inline-flex w-fit rounded-md"><Brand /></Link>
          <h1 id="auth-title" className="text-3xl font-semibold sm:text-4xl">{action}</h1>
          <p className="mb-6 mt-2 text-sm text-muted-foreground">{register ? "Join your class or set up a teaching workspace." : "Open your classroom and pick up with your lectures."}</p>
        <form onSubmit={submit} className="grid gap-4">
          {register && <label className="grid gap-1 text-sm font-medium">Display name<Input name="display_name" autoComplete="name" required maxLength={120} /></label>}
          <label className="grid gap-1 text-sm font-medium">Email<Input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
          <label className="grid gap-1 text-sm font-medium">Password<Input name="password" type="password" autoComplete={register ? "new-password" : "current-password"} required minLength={register ? 8 : 1} maxLength={128} /></label>
          {register && <label className="grid gap-1 text-sm font-medium">Role<select name="role" className="min-h-11 rounded-lg border bg-card px-3 text-base"><option value="student">Student</option><option value="teacher">Teacher (demo registration)</option></select></label>}
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
          <Button type="submit" disabled={pending || loading || !!user}>{pending ? "Please wait…" : action}<ArrowRight size={16} aria-hidden="true" /></Button>
        </form>
        <Link className="mt-5 inline-block text-sm font-semibold text-primary underline" href={register ? "/login" : "/register"}>
          {register ? "Sign in to an existing account" : "Create an account"}
        </Link>
        </section>
      </div>
      <aside className="lecture-cover m-3 hidden flex-col justify-center rounded-2xl border px-10 py-12 lg:flex xl:px-16">
        <div className="mx-auto w-full max-w-md space-y-7">
          <p className="max-w-sm text-4xl font-semibold leading-[1.07] tracking-tight xl:text-5xl">Follow the lecture while it happens.</p>
          <ol className="overflow-hidden rounded-xl border bg-card/95 shadow-lg shadow-primary/5">
            {[
              { Icon: AudioLines, title: "Teacher microphone", detail: "Start capture from your ClassSync lecture." },
              { Icon: Captions, title: "Live transcript", detail: "Follow what the teacher is saying." },
              { Icon: PanelRight, title: "Chrome side panel", detail: "Keep the transcript beside Google Meet." },
            ].map(({ Icon, title, detail }) => <li key={title} className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3 border-b p-4 last:border-b-0">
              <span className="grid size-9 place-items-center rounded-lg bg-accent text-primary"><Icon size={17} /></span>
              <span><span className="block text-sm font-semibold">{title}</span><span className="block text-xs leading-relaxed text-muted-foreground">{detail}</span></span>
            </li>)}
          </ol>
        </div>
      </aside>
    </main>
  );
}
