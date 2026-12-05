"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useWorkspaceFeed } from "@/hooks/use-workspace-feed";
import { apiBase, createApi } from "@/services/api";
import type { Login, User } from "@/types/api";

const storageKey = "classsync.session";
type Session = { token: string; expiresAt: number };
const SessionContext = createContext<{
  user: User | null;
  token: string | undefined;
  loading: boolean;
  api: ReturnType<typeof createApi>;
  workspace: ReturnType<typeof useWorkspaceFeed>;
  signIn: (response: Login) => void;
  signOut: () => void;
} | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const signOut = useCallback(() => {
    sessionStorage.removeItem(storageKey);
    setSession(null);
    setUser(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    async function restore() {
      try {
        const stored = JSON.parse(sessionStorage.getItem(storageKey) ?? "null") as Session | null;
        if (!stored || typeof stored.token !== "string" || !(stored.expiresAt > Date.now())) {
          signOut();
          return;
        }
        const profile = await createApi(apiBase, stored.token).json<User>("/users/me", { signal: controller.signal });
        if (!controller.signal.aborted) {
          setSession(stored);
          setUser(profile);
        }
      } catch {
        if (!controller.signal.aborted) signOut();
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void restore();
    return () => controller.abort();
  }, [signOut]);

  useEffect(() => {
    if (!session) return;
    const timer = window.setTimeout(signOut, Math.max(0, session.expiresAt - Date.now()));
    return () => window.clearTimeout(timer);
  }, [session, signOut]);

  const api = useMemo(() => createApi(apiBase, session?.token, session ? signOut : undefined), [session, signOut]);

  const workspace = useWorkspaceFeed(session?.token, signOut);
  const profileRevision = workspace.revisions.profile;
  useEffect(() => {
    if (!session || !profileRevision) return;
    const controller = new AbortController();
    void api.json<User>("/users/me", { signal: controller.signal })
      .then((profile) => { if (!controller.signal.aborted) setUser(profile); })
      .catch(() => {});
    return () => controller.abort();
  }, [api, session, profileRevision]);

  function signIn(response: Login) {
    const next = { token: response.access_token, expiresAt: Date.now() + response.expires_in * 1000 };
    sessionStorage.setItem(storageKey, JSON.stringify(next));
    setSession(next);
    setUser(response.user);
  }

  return <SessionContext.Provider value={{ user, token: session?.token, loading, api, workspace, signIn, signOut }}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const session = useContext(SessionContext);
  if (!session) throw new Error("SessionProvider is required.");
  return session;
}
