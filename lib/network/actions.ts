import type { NetworkAction } from "./types";
import { parseNetworkAction } from "./validate";

const ACTION_RE = /\[NETWORK_ACTION\]([\s\S]*?)\[\/NETWORK_ACTION\]/g;

/**
 * Extract and parse structured topology instructions from AI text.
 * Invalid blocks are skipped (not applied).
 */
export function extractNetworkActions(response: string): {
  actions: NetworkAction[];
  errors: string[];
} {
  const actions: NetworkAction[] = [];
  const errors: string[] = [];
  let match: RegExpExecArray | null;

  const re = new RegExp(ACTION_RE.source, "g");
  while ((match = re.exec(response)) !== null) {
    const jsonText = match[1]?.trim();
    if (!jsonText) continue;
    try {
      const raw = JSON.parse(jsonText);
      const items = Array.isArray(raw) ? raw : [raw];
      for (const item of items) {
        const parsed = parseNetworkAction(item);
        if (parsed.ok && parsed.action) {
          actions.push(parsed.action);
        } else {
          errors.push(parsed.error || "Invalid action");
        }
      }
    } catch {
      errors.push("Malformed JSON in NETWORK_ACTION block");
    }
  }

  return { actions, errors };
}

export function stripNetworkActions(text: string | undefined): string {
  if (!text) return "";
  return text
    .replace(/\[SCENARIO_ACTION\][\s\S]*?\[\/SCENARIO_ACTION\]/g, "")
    .replace(/\[NETWORK_ACTION\][\s\S]*?\[\/NETWORK_ACTION\]/g, "")
    .replace(/\[3D_OBJECT\][\s\S]*?\[\/3D_OBJECT\]/g, "")
    .replace(/\n{2,}/g, "\n")
    .trim();
}

/** Compact topology summary for the AI /state and chat context. */
export function summarizeTopologyForPrompt(topology: {
  devices: {
    id: string;
    assetId: string;
    label: string;
    hostname?: string;
    position: number[];
  }[];
  links: {
    id: string;
    fromDeviceId: string;
    fromPortId: string;
    toDeviceId: string;
    toPortId: string;
    status: string;
    vlan?: number;
  }[];
}): string {
  if (topology.devices.length === 0 && topology.links.length === 0) {
    return "Topology is empty.";
  }
  const devices = topology.devices
    .map(
      (d) =>
        `  - ${d.id}: asset=${d.assetId} title="${d.hostname || d.label}" label="${d.label}"` +
        ` pos=[${d.position[0].toFixed(0)},${d.position[2].toFixed(0)}]`
    )
    .join("\n");
  const links = topology.links
    .map(
      (l) =>
        `  - ${l.id}: ${l.fromDeviceId}/${l.fromPortId} ↔ ${l.toDeviceId}/${l.toPortId} (${l.status}` +
        (l.vlan != null ? `, vlan ${l.vlan}` : "") +
        `)`
    )
    .join("\n");
  return `Devices:\n${devices || "  (none)"}\nLinks:\n${links || "  (none)"}`;
}
