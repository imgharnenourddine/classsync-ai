"use client";

import type { EvidenceToolAction } from "@/lib/network/tools";
import type { ScenarioProtocol } from "@/lib/network/scenario/types";
import { useCallback, useEffect, useMemo, useState } from "react";

export interface LiveEvidenceState {
  title?: string;
  narration?: string;
  highlightDeviceIds: string[];
  packet?: {
    label: string;
    fromDeviceId: string;
    toDeviceId: string;
    via?: string[];
    protocol: ScenarioProtocol;
  };
  progress: number;
  active: boolean;
}

const EMPTY: LiveEvidenceState = {
  highlightDeviceIds: [],
  progress: 0,
  active: false,
};

export function useLiveEvidence() {
  const [state, setState] = useState<LiveEvidenceState>(EMPTY);
  const [durationMs, setDurationMs] = useState(2400);

  const clear = useCallback(() => {
    setState(EMPTY);
  }, []);

  const apply = useCallback((evidence: EvidenceToolAction) => {
    if (evidence.kind === "clear_evidence") {
      setState(EMPTY);
      return;
    }
    if (evidence.kind === "highlight_nodes") {
      setState({
        title: evidence.title,
        narration: evidence.narration,
        highlightDeviceIds: evidence.deviceIds,
        progress: 0,
        active: true,
      });
      return;
    }
    if (evidence.kind === "animate_flow") {
      setDurationMs(evidence.durationMs || 2400);
      setState({
        title: evidence.title || evidence.label,
        narration: evidence.narration,
        highlightDeviceIds: [
          evidence.fromDeviceId,
          evidence.toDeviceId,
          ...(evidence.via || []),
        ],
        packet: {
          label: evidence.label,
          fromDeviceId: evidence.fromDeviceId,
          toDeviceId: evidence.toDeviceId,
          via: evidence.via,
          protocol: evidence.protocol || "OTHER",
        },
        progress: 0,
        active: true,
      });
    }
  }, []);

  useEffect(() => {
    if (!state.active || !state.packet) return;
    let raf = 0;
    const started = performance.now();
    let alive = true;
    const tick = (now: number) => {
      if (!alive) return;
      const t = Math.min(1, (now - started) / durationMs);
      setState((prev) => ({ ...prev, progress: t }));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => {
      alive = false;
      cancelAnimationFrame(raf);
    };
  }, [state.active, state.packet, durationMs]);

  const step = useMemo(() => {
    if (!state.active) return null;
    return {
      id: "live",
      title: state.title || "Evidence",
      narration: state.narration || "",
      osiLayer: 7 as const,
      durationMs,
      highlightDeviceIds: state.highlightDeviceIds,
      packet: state.packet
        ? {
            label: state.packet.label,
            fromDeviceId: state.packet.fromDeviceId,
            toDeviceId: state.packet.toDeviceId,
            via: state.packet.via,
            protocol: state.packet.protocol,
          }
        : undefined,
    };
  }, [state, durationMs]);

  return {
    state,
    step,
    progress: state.progress,
    apply,
    clear,
  };
}
