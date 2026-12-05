"use client";

import { useCallback, useEffect, useState } from "react";
import { scopeForPath } from "@/hooks/use-workspace-feed";
import { useSession } from "@/features/auth/session";

export function useResource<T>(path: string, list = false, activity = 0) {
  const { api, workspace } = useSession();
  const scope = workspace.revisions[scopeForPath(path)];
  const membership = workspace.revisions.membership;
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>({ path });
  const [revision, setRevision] = useState(0);
  const refresh = useCallback(() => setRevision((value) => value + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    const request = list
      ? api.list<unknown>(path, controller.signal) as Promise<T>
      : api.json<T>(path, { signal: controller.signal });
    void request.then(
      (data) => { if (!controller.signal.aborted) setResult({ path, data }); },
      (error: Error) => { if (!controller.signal.aborted) setResult({ path, error: error.message }); },
    );
    return () => controller.abort();
  }, [api, path, list, revision, activity, scope, membership]);

  return { ...(result.path === path ? result : {}), refresh };
}
