import { apiBase } from "./api";

function socketUrl(path: string) {
  const configured = process.env.NEXT_PUBLIC_WS_URL;
  const base = new URL(configured ?? apiBase);
  base.protocol = ["https:", "wss:"].includes(base.protocol) ? "wss:" : "ws:";
  if (!configured) base.pathname = "/ws";
  base.pathname = `${base.pathname.replace(/\/$/, "")}${path}`;
  return base.href;
}

export function lectureSocketUrl(id: string, audio = false) {
  return socketUrl(`/sessions/${encodeURIComponent(id)}${audio ? "/audio" : ""}`);
}

export function workspaceSocketUrl() {
  return socketUrl("/workspace");
}

export function sendControl(socket: WebSocket, message: object) {
  socket.send(JSON.stringify(message));
}
