"use client";

import { useEffect, useState } from "react";
import { sendControl, workspaceSocketUrl } from "@/services/lecture-socket";

const scopes = ["profile", "membership", "classes", "lectures", "materials", "enrollments", "analytics", "reports", "escalations", "questions", "breakpoints", "memory"] as const;
export type WorkspaceScope = typeof scopes[number];
type Revisions = Partial<Record<WorkspaceScope, number>>;

export function useWorkspaceFeed(token: string | undefined, onExpired: () => void) {
  const [revisions, setRevisions] = useState<Revisions>({});
  const [status, setStatus] = useState<"Connecting" | "Live" | "Reconnecting">("Connecting");

  useEffect(() => {
    if (!token) return;
    const authToken = token;
    let cancelled = false;
    let socket: WebSocket | undefined;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let heartbeat: ReturnType<typeof setInterval> | undefined;
    let attempt = 0;
    function invalidate(changed: readonly WorkspaceScope[]) {
      setRevisions((previous) => {
        const next = { ...previous };
        for (const scope of changed) next[scope] = (next[scope] ?? 0) + 1;
        return next;
      });
    }
    function reconnect() {
      setStatus("Reconnecting");
      retry = setTimeout(connect, Math.min(1000 * 2 ** Math.min(attempt++, 4), 15_000));
    }
    function connect() {
      if (cancelled) return;
      let ws: WebSocket;
      try {
        ws = new WebSocket(workspaceSocketUrl());
      } catch {
        reconnect();
        return;
      }
      socket = ws;
      let last = Date.now();
      clearInterval(heartbeat);
      heartbeat = setInterval(() => {
        if (Date.now() - last > 20_000) ws.close();
        else if (ws.readyState === WebSocket.OPEN) sendControl(ws, { type: "ping" });
      }, 7_000);
      ws.onopen = () => sendControl(ws, { type: "auth", token: authToken });
      ws.onmessage = ({ data }) => {
        if (cancelled || typeof data !== "string") return;
        last = Date.now();
        let message;
        try { message = JSON.parse(data); } catch { return; }
        if (message?.type === "workspace.ready") {
          attempt = 0;
          setStatus("Live");
          invalidate(scopes);
        } else if (message?.type === "workspace.changed" && Array.isArray(message.scopes)) {
          invalidate(scopes.filter((scope) => message.scopes.includes(scope)));
        }
      };
      ws.onclose = ({ code }) => {
        clearInterval(heartbeat);
        if (cancelled) return;
        if (code === 4401) onExpired();
        else reconnect();
      };
    }
    setStatus("Connecting");
    connect();
    return () => {
      cancelled = true;
      clearInterval(heartbeat);
      clearTimeout(retry);
      socket?.close();
    };
  }, [token, onExpired]);

  return { revisions, status };
}

export function scopeForPath(path: string): WorkspaceScope {
  const noun = path.split("?")[0].split("/").at(-1);
  switch (noun) {
    case "sessions": return "lectures";
    case "resources": return "materials";
    case "report": return "reports";
    case "enrollments":
    case "analytics":
    case "escalations":
    case "questions":
    case "breakpoints":
    case "memory": return noun;
    default: return "classes";
  }
}
