"use client";

import { ChatMarkdown } from "@/components/chat/ChatMarkdown";
import { TopologyDiagram } from "@/components/network/TopologyDiagram";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useLiveEvidence } from "@/hooks/useLiveEvidence";
import {
  extractNetworkActions,
  summarizeTopologyForPrompt,
} from "@/lib/network/actions";
import { autoLayout } from "@/lib/network/layout";
import { stripScenarioActions } from "@/lib/network/scenario/parse";
import {
  extractSceneStateFromMessage,
  type EvidenceToolAction,
} from "@/lib/network/tools";
import { applyActions, emptyTopology } from "@/lib/network/topology";
import type { TopologyState } from "@/lib/network/types";
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport } from "ai";
import { Loader2, Send, ShieldCheck, Trash2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

const TOPIC_PROMPTS = [
  "Use PDR to teach me VLANs. My level is beginner. I have 15 minutes.",
  "Start a PDR session in networking. Exploratory mode.",
  "/hint",
  "/reveal",
  "/state",
];

const CHAT_MIN = 360;
const CHAT_MAX = 720;
const CHAT_DEFAULT = 460;

function topologySignature(topology: TopologyState): string {
  return JSON.stringify({
    devices: topology.devices.map((d) => [
      d.id,
      d.hostname,
      d.label,
      d.assetId,
      d.position[0],
      d.position[2],
    ]),
    links: topology.links.map((l) => [
      l.id,
      l.fromDeviceId,
      l.toDeviceId,
      l.status,
      l.vlan ?? null,
    ]),
  });
}

function syncFromAssistantParts(
  parts: Array<{ type: string; output?: unknown }>,
  setTopology: (t: TopologyState) => void,
  topologyRef: React.MutableRefObject<TopologyState>,
  applyEvidence: (e: EvidenceToolAction) => void,
  lastSigRef: React.MutableRefObject<string>,
  lastEvidenceRef: React.MutableRefObject<string>
) {
  const extracted = extractSceneStateFromMessage(parts);
  if (extracted.topology && extracted.topology.devices.length > 0) {
    const sig = topologySignature(extracted.topology);
    if (sig !== lastSigRef.current) {
      lastSigRef.current = sig;
      topologyRef.current = extracted.topology;
      setTopology(extracted.topology);
    }
  }
  if (extracted.evidence) {
    const evSig = JSON.stringify(extracted.evidence);
    if (evSig !== lastEvidenceRef.current) {
      lastEvidenceRef.current = evSig;
      applyEvidence(extracted.evidence);
    }
  }
}

export default function Page() {
  const [topology, setTopology] = useState<TopologyState>(() => emptyTopology());
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null);
  const [actionErrors, setActionErrors] = useState<string[]>([]);
  const [chatWidth, setChatWidth] = useState(CHAT_DEFAULT);
  const topologyRef = useRef(topology);
  topologyRef.current = topology;
  const lastTopologySigRef = useRef("");
  const lastEvidenceSigRef = useRef("");
  const {
    apply: applyEvidence,
    clear: clearEvidence,
    step: evidenceStep,
    progress: evidenceProgress,
  } = useLiveEvidence();
  const dragRef = useRef<{ startX: number; startWidth: number } | null>(null);

  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: "/api/chat",
        prepareSendMessagesRequest: ({ id, messages, body }) => ({
          body: {
            ...body,
            id,
            messages,
            topology: topologyRef.current,
            topologySnapshot: summarizeTopologyForPrompt(topologyRef.current),
            activePack: "networking",
          },
        }),
      }),
    []
  );

  const { messages, sendMessage, status, setMessages } = useChat({
    transport,
    onFinish: ({ message }) => {
      try {
        const meta = message.metadata as
          | { topology?: TopologyState; evidence?: EvidenceToolAction | null }
          | undefined;
        if (meta?.topology && meta.topology.devices.length > 0) {
          const sig = topologySignature(meta.topology);
          if (sig !== lastTopologySigRef.current) {
            lastTopologySigRef.current = sig;
            topologyRef.current = meta.topology;
            setTopology(meta.topology);
          }
        }
        if (meta?.evidence) {
          const evSig = JSON.stringify(meta.evidence);
          if (evSig !== lastEvidenceSigRef.current) {
            lastEvidenceSigRef.current = evSig;
            applyEvidence(meta.evidence);
          }
        }

        syncFromAssistantParts(
          message.parts as Array<{ type: string; output?: unknown }>,
          setTopology,
          topologyRef,
          applyEvidence,
          lastTopologySigRef,
          lastEvidenceSigRef
        );

        const content =
          message.parts.find((part) => part.type === "text")?.text || "";
        const { actions, errors } = extractNetworkActions(content);
        if (errors.length) setActionErrors((prev) => [...prev, ...errors]);
        if (actions.length) {
          const { topology: next, results } = applyActions(
            topologyRef.current,
            actions
          );
          const applyErrors = results
            .filter((r) => !r.ok)
            .map((r) => r.error || "Action failed");
          if (applyErrors.length) {
            setActionErrors((prev) => [...prev, ...applyErrors]);
          }
          const laid = autoLayout(next, "networking");
          const sig = topologySignature(laid);
          lastTopologySigRef.current = sig;
          topologyRef.current = laid;
          setTopology(laid);
        }
      } catch {
        // ignore
      }
    },
  });

  useEffect(() => {
    const last = [...messages].reverse().find((m) => m.role === "assistant");
    if (!last) return;
    syncFromAssistantParts(
      last.parts as Array<{ type: string; output?: unknown }>,
      setTopology,
      topologyRef,
      applyEvidence,
      lastTopologySigRef,
      lastEvidenceSigRef
    );

    const meta = last.metadata as
      | { topology?: TopologyState; evidence?: EvidenceToolAction | null }
      | undefined;
    if (meta?.topology && meta.topology.devices.length > 0) {
      const sig = topologySignature(meta.topology);
      if (sig !== lastTopologySigRef.current) {
        lastTopologySigRef.current = sig;
        topologyRef.current = meta.topology;
        setTopology(meta.topology);
      }
    }
    if (meta?.evidence) {
      const evSig = JSON.stringify(meta.evidence);
      if (evSig !== lastEvidenceSigRef.current) {
        lastEvidenceSigRef.current = evSig;
        applyEvidence(meta.evidence);
      }
    }
  }, [messages, applyEvidence]);

  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      if (!dragRef.current) return;
      const dx = dragRef.current.startX - e.clientX;
      const next = Math.min(
        CHAT_MAX,
        Math.max(CHAT_MIN, dragRef.current.startWidth + dx)
      );
      setChatWidth(next);
    };
    const onUp = () => {
      dragRef.current = null;
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
  }, []);

  const startUserTurn = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setActionErrors([]);
    sendMessage({ text: trimmed });
  };

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const message = formData.get("message") as string;
    if (message.trim()) {
      startUserTurn(message);
      (e.target as HTMLFormElement).reset();
    }
  };

  const clearScene = () => {
    clearEvidence();
    lastTopologySigRef.current = "";
    lastEvidenceSigRef.current = "";
    setTopology(emptyTopology());
    setSelectedDeviceId(null);
    setActionErrors([]);
  };

  const moveDevice = (deviceId: string, position: [number, number, number]) => {
    setTopology((current) => {
      const result = applyActions(current, [
        { action: "move_device", deviceId, position },
      ]);
      lastTopologySigRef.current = topologySignature(result.topology);
      topologyRef.current = result.topology;
      return result.topology;
    });
  };

  const busy = status === "submitted" || status === "streaming";

  return (
    <div className="flex h-screen bg-[#050B14]">
      <div className="relative min-w-0 flex-1">
        <TopologyDiagram
          topology={topology}
          selectedDeviceId={selectedDeviceId}
          onSelectDevice={setSelectedDeviceId}
          onMoveDevice={moveDevice}
          activeStep={evidenceStep}
          packetProgress={evidenceProgress}
        />
        <div className="pointer-events-none absolute bottom-4 left-4 rounded-md border border-sky-900/50 bg-[#07111F]/80 px-3 py-1.5 text-xs text-sky-200/70">
          {topology.devices.length} devices · {topology.links.length} links
        </div>
      </div>

      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="Resize chat"
        className="group relative z-10 w-1.5 shrink-0 cursor-col-resize bg-sky-950/40 hover:bg-sky-500/40"
        onPointerDown={(e) => {
          dragRef.current = { startX: e.clientX, startWidth: chatWidth };
          document.body.style.cursor = "col-resize";
          document.body.style.userSelect = "none";
        }}
      >
        <div className="absolute inset-y-0 -left-1 -right-1" />
      </div>

      <div
        className="flex shrink-0 flex-col border-l border-sky-900/40 bg-background"
        style={{ width: chatWidth }}
      >
        <div className="border-b px-4 py-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <h1 className="font-semibold">PDR Coach</h1>
              <ShieldCheck className="h-4 w-4 text-sky-500" />
            </div>
            <Button
              variant="ghost"
              size="sm"
              className="h-8 gap-1 px-2 text-xs"
              onClick={clearScene}
              title="Clear canvas"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </Button>
          </div>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.length === 0 && !busy && (
            <p className="text-sm text-muted-foreground">
              Start a PDR session: name a networking topic. I&apos;ll frame a
              realistic problem on the canvas, wait for your invention, then
              challenge meaningful weaknesses. Use /hint, /reveal, /state
              anytime.
            </p>
          )}

          {messages.map((message) => {
            const text = message.parts
              .filter((part) => part.type === "text")
              .map((part) =>
                part.type === "text" ? stripScenarioActions(part.text) : ""
              )
              .join("\n")
              .trim();
            if (!text) return null;

            const isUser = message.role === "user";
            return (
              <div
                key={message.id}
                className={`flex ${isUser ? "justify-end" : "justify-start"}`}
              >
                <Card
                  className={`max-w-[92%] py-1 ${
                    isUser ? "bg-primary text-primary-foreground" : ""
                  }`}
                >
                  <CardContent className="px-3 py-2">
                    <ChatMarkdown
                      text={text}
                      tone={isUser ? "user" : "assistant"}
                    />
                  </CardContent>
                </Card>
              </div>
            );
          })}

          {busy && (
            <div className="flex justify-start">
              <Card>
                <CardContent className="px-3 py-2">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Thinking…
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          {actionErrors.length > 0 && (
            <ul className="space-y-1 text-xs text-amber-600">
              {actionErrors.slice(0, 3).map((err, i) => (
                <li key={i}>{err}</li>
              ))}
            </ul>
          )}
        </div>

        <div className="border-t p-4">
          <form onSubmit={handleSubmit} className="flex gap-2">
            <Input
              name="message"
              placeholder="Use PDR to teach me…"
              disabled={busy}
              className="flex-1"
            />
            <Button type="submit" disabled={busy} size="icon">
              <Send className="h-4 w-4" />
            </Button>
          </form>
          <div className="mt-2 flex flex-wrap gap-1">
            {TOPIC_PROMPTS.map((suggestion) => (
              <Button
                key={suggestion}
                variant="outline"
                size="sm"
                className="bg-transparent text-xs"
                onClick={() => startUserTurn(suggestion)}
                disabled={busy}
              >
                {suggestion}
              </Button>
            ))}
            {messages.length > 0 && (
              <Button
                variant="ghost"
                size="sm"
                className="text-xs"
                onClick={() => setMessages([])}
              >
                Reset
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
