import { assetsForDomain } from "@/lib/packs/registry";
import type { PackDomain } from "@/lib/packs/types";
import { tool } from "ai";
import { z } from "zod";
import { autoLayout } from "./layout";
import type { ScenarioProtocol } from "./scenario/types";
import { applyActions, emptyTopology } from "./topology";
import type { NetworkAction, TopologyState } from "./types";

/** Live evidence controls emitted by the LLM (not fixed scenarios). */
export type EvidenceToolAction =
  | {
      kind: "highlight_nodes";
      deviceIds: string[];
      title?: string;
      narration?: string;
    }
  | {
      kind: "animate_flow";
      fromDeviceId: string;
      toDeviceId: string;
      via?: string[];
      label: string;
      protocol?: ScenarioProtocol;
      title?: string;
      narration?: string;
      durationMs?: number;
    }
  | {
      kind: "clear_evidence";
    };

export interface SceneSession {
  domain: PackDomain;
  topology: TopologyState;
  evidence: EvidenceToolAction | null;
}

export type SceneToolOutput = {
  ok: boolean;
  error?: string;
  message?: string;
  topology?: TopologyState;
  evidence?: EvidenceToolAction | null;
};

const protocolSchema = z.enum([
  "DNS",
  "TCP",
  "TLS",
  "HTTP",
  "UDP",
  "ICMP",
  "ARP",
  "OTHER",
]);

function applyAndStore(
  session: SceneSession,
  actions: NetworkAction[],
  message: string,
  opts?: { layout?: boolean }
): SceneToolOutput {
  const { topology, results } = applyActions(session.topology, actions);
  const failed = results.find((r) => !r.ok);
  if (failed) {
    return { ok: false, error: failed.error || "Action failed", topology: session.topology };
  }
  // Do not force auto-layout on every edit — the LLM owns canvas placement.
  session.topology = opts?.layout
    ? autoLayout(topology, session.domain)
    : topology;
  return { ok: true, message, topology: session.topology };
}

/**
 * MCP-like scene tools for the active pack.
 * All tools execute on the server against a mutable session so one request
 * can finish building the whole scene without waiting on the browser.
 */
export function createSceneTools(session: SceneSession) {
  const assets = assetsForDomain(session.domain);
  const assetIds = assets.map((a) => a.id);
  const assetIdSchema =
    assetIds.length > 0
      ? z.enum(assetIds as [string, ...string[]])
      : z.string();

  return {
    list_available_nodes: tool({
      description:
        "List the only nodes/assets you may place on the canvas for the active pack. Call once if unsure, then build the scene.",
      inputSchema: z.object({}),
      execute: async (): Promise<SceneToolOutput & { nodes: unknown }> => ({
        ok: true,
        message: "Available nodes listed",
        nodes: assets.map((a) => ({
          assetId: a.id,
          type: a.type,
          label: a.label,
          ports: a.ports.map((p) => p.id),
          capabilities: a.capabilities,
        })),
        topology: session.topology,
      }),
    }),

    clear_scene: tool({
      description:
        "Clear the entire canvas. Use when starting a new PDR topic that needs a fresh scene.",
      inputSchema: z.object({}),
      execute: async (): Promise<SceneToolOutput> => {
        session.topology = emptyTopology();
        session.evidence = { kind: "clear_evidence" };
        return {
          ok: true,
          message: "Scene cleared",
          topology: session.topology,
          evidence: session.evidence,
        };
      },
    }),

    add_node: tool({
      description:
        "Add one node from the asset registry. ALWAYS set title (visible name on canvas). Optionally set x/y diagram coordinates to place it freely.",
      inputSchema: z.object({
        assetId: assetIdSchema,
        deviceId: z
          .string()
          .optional()
          .describe("Stable id used later for connections, e.g. sw1, pc-hr"),
        title: z
          .string()
          .min(1)
          .describe("Visible title on the canvas, e.g. PC-HR, Leaf 1, Printer"),
        x: z
          .number()
          .optional()
          .describe(
            "Optional canvas X (~100–1300). Space nodes ~300 apart horizontally."
          ),
        y: z
          .number()
          .optional()
          .describe(
            "Optional canvas Y (~100–850). Space nodes ~260 apart vertically."
          ),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "add_device",
              assetId: input.assetId,
              deviceId: input.deviceId,
              hostname: input.title,
              label: input.title,
              position:
                typeof input.x === "number" && typeof input.y === "number"
                  ? [input.x, 0, input.y]
                  : undefined,
            },
          ],
          `Added ${input.title}`
        ),
    }),

    remove_node: tool({
      description: "Remove a node and its links from the canvas.",
      inputSchema: z.object({
        deviceId: z.string(),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [{ action: "remove_device", deviceId: input.deviceId }],
          `Removed ${input.deviceId}`
        ),
    }),

    rename_node: tool({
      description:
        "Set or change the visible title of a node on the canvas. Use this so every device has a clear name.",
      inputSchema: z.object({
        deviceId: z.string(),
        title: z.string().min(1).describe("New visible title"),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "rename_device",
              deviceId: input.deviceId,
              hostname: input.title,
              label: input.title,
            },
          ],
          `Titled ${input.deviceId} as ${input.title}`
        ),
    }),

    move_node: tool({
      description:
        "Move a node to an absolute canvas position. Use freely to arrange the whole topology.",
      inputSchema: z.object({
        deviceId: z.string(),
        x: z.number(),
        y: z.number(),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "move_device",
              deviceId: input.deviceId,
              position: [input.x, 0, input.y],
            },
          ],
          `Moved ${input.deviceId}`
        ),
    }),

    layout_scene: tool({
      description:
        "Optional helper: auto-arrange current nodes. Prefer explicit move_node/add_node positions when you want a specific design.",
      inputSchema: z.object({}),
      execute: async (): Promise<SceneToolOutput> => {
        session.topology = autoLayout(session.topology, session.domain);
        return {
          ok: true,
          message: "Scene auto-arranged",
          topology: session.topology,
        };
      },
    }),

    connect_nodes: tool({
      description:
        "Connect two node ports with a link. Port ids must exist on each asset.",
      inputSchema: z.object({
        fromDeviceId: z.string(),
        fromPortId: z.string(),
        toDeviceId: z.string(),
        toPortId: z.string(),
        linkId: z.string().optional(),
        vlan: z.number().int().min(1).max(4094).optional(),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "connect_ports",
              fromDeviceId: input.fromDeviceId,
              fromPortId: input.fromPortId,
              toDeviceId: input.toDeviceId,
              toPortId: input.toPortId,
              linkId: input.linkId,
              vlan: input.vlan,
            },
          ],
          `Connected ${input.fromDeviceId} ↔ ${input.toDeviceId}`
        ),
    }),

    disconnect_link: tool({
      description: "Remove a link by id.",
      inputSchema: z.object({
        linkId: z.string(),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [{ action: "disconnect", linkId: input.linkId }],
          `Disconnected ${input.linkId}`
        ),
    }),

    set_link_status: tool({
      description: "Set a link up/down/error for challenge evidence.",
      inputSchema: z.object({
        linkId: z.string(),
        status: z.enum(["up", "down", "error"]),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "set_link_status",
              linkId: input.linkId,
              status: input.status,
            },
          ],
          `Link ${input.linkId} → ${input.status}`
        ),
    }),

    configure_interface: tool({
      description: "Configure IP/VLAN/status on a node port.",
      inputSchema: z.object({
        deviceId: z.string(),
        portId: z.string(),
        ip: z.string().optional(),
        subnetMask: z.string().optional(),
        vlan: z.number().int().min(1).max(4094).optional(),
        status: z.enum(["up", "down"]).optional(),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "configure_interface",
              deviceId: input.deviceId,
              portId: input.portId,
              ip: input.ip,
              subnetMask: input.subnetMask,
              vlan: input.vlan,
              status: input.status,
            },
          ],
          `Configured ${input.deviceId}/${input.portId}`
        ),
    }),

    set_vlan: tool({
      description: "Assign a VLAN id on a device port / connected link.",
      inputSchema: z.object({
        deviceId: z.string(),
        portId: z.string(),
        vlan: z.number().int().min(1).max(4094),
      }),
      execute: async (input): Promise<SceneToolOutput> =>
        applyAndStore(
          session,
          [
            {
              action: "set_vlan",
              deviceId: input.deviceId,
              portId: input.portId,
              vlan: input.vlan,
            },
          ],
          `VLAN ${input.vlan} on ${input.deviceId}/${input.portId}`
        ),
    }),

    highlight_nodes: tool({
      description:
        "Highlight nodes and show a short narration panel for the current PDR moment.",
      inputSchema: z.object({
        deviceIds: z.array(z.string()).min(1),
        title: z.string().optional(),
        narration: z.string().optional(),
      }),
      execute: async (input): Promise<SceneToolOutput> => {
        session.evidence = {
          kind: "highlight_nodes",
          deviceIds: input.deviceIds,
          title: input.title,
          narration: input.narration,
        };
        return {
          ok: true,
          message: "Nodes highlighted",
          topology: session.topology,
          evidence: session.evidence,
        };
      },
    }),

    animate_flow: tool({
      description:
        "Animate a packet/flow between nodes as evidence during Challenge/Reveal.",
      inputSchema: z.object({
        fromDeviceId: z.string(),
        toDeviceId: z.string(),
        via: z.array(z.string()).optional(),
        label: z.string(),
        protocol: protocolSchema.optional(),
        title: z.string().optional(),
        narration: z.string().optional(),
        durationMs: z.number().int().min(600).max(8000).optional(),
      }),
      execute: async (input): Promise<SceneToolOutput> => {
        session.evidence = {
          kind: "animate_flow",
          fromDeviceId: input.fromDeviceId,
          toDeviceId: input.toDeviceId,
          via: input.via,
          label: input.label,
          protocol: input.protocol || "OTHER",
          title: input.title,
          narration: input.narration,
          durationMs: input.durationMs || 2400,
        };
        return {
          ok: true,
          message: `Flow ${input.label}`,
          topology: session.topology,
          evidence: session.evidence,
        };
      },
    }),

    clear_evidence: tool({
      description: "Clear highlights and flow animation overlays.",
      inputSchema: z.object({}),
      execute: async (): Promise<SceneToolOutput> => {
        session.evidence = { kind: "clear_evidence" };
        return {
          ok: true,
          message: "Evidence cleared",
          topology: session.topology,
          evidence: session.evidence,
        };
      },
    }),
  };
}

export type SceneTools = ReturnType<typeof createSceneTools>;

function asSceneOutput(value: unknown): SceneToolOutput | null {
  if (!value || typeof value !== "object") return null;
  const obj = value as Record<string, unknown>;
  // Some SDK shapes nest the tool result.
  if (obj.topology || obj.evidence || typeof obj.ok === "boolean") {
    return obj as SceneToolOutput;
  }
  if (obj.result && typeof obj.result === "object") {
    return asSceneOutput(obj.result);
  }
  if (obj.value && typeof obj.value === "object") {
    return asSceneOutput(obj.value);
  }
  return null;
}

/** Pull the latest topology/evidence from completed tool outputs in a message. */
export function extractSceneStateFromMessage(
  parts: Array<{ type: string; output?: unknown; state?: string; result?: unknown }>
): {
  topology?: TopologyState;
  evidence?: EvidenceToolAction | null;
} {
  let topology: TopologyState | undefined;
  let evidence: EvidenceToolAction | null | undefined;

  for (const part of parts) {
    if (!part.type.startsWith("tool-")) continue;
    if (part.state && part.state !== "output-available" && part.state !== "result") {
      continue;
    }
    const output =
      asSceneOutput(part.output) ||
      asSceneOutput((part as { result?: unknown }).result);
    if (!output) continue;
    if (output.topology) topology = output.topology;
    if ("evidence" in output) evidence = output.evidence ?? null;
  }

  return { topology, evidence };
}
