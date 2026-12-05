import { PACK_PROMPT_FRAGMENTS } from "@/lib/packs/promptFragments";
import { assetsForDomain, packPromptSummary } from "@/lib/packs/registry";
import type { PackDomain } from "@/lib/packs/types";
import { buildPdrProtocolPrompt } from "./pdrProtocol";

/**
 * ClassSync-only appendix: silent canvas evidence for PDR phases.
 * Must not change the chat voice of the PDR skill.
 */
const canvasEvidenceAppendix = `
## ClassSync canvas (silent evidence board) — FULL CONTROL
You control the entire canvas with tools. Do not ask the learner to build or label it.

### Mandatory PDR secrecy (chat + titles)
- Until Reveal, NEVER name the target technology/concept in chat (e.g. do not say VLAN, VXLAN, STP, OSPF, etc. if that is the lesson target).
- Describe problems in plain language: shared traffic, noisy announcements, no separation between teams, etc.
- Device titles may be ordinary names (PC-HR, Leaf 1, Printer) but must NOT spoil the target concept (no title "VLAN Switch" before reveal).

### Canvas ownership
- You may use any asset in the registry below, as many nodes/links as the scenario needs — no artificial size limit.
- Always give every node a clear visible title via add_node.title or rename_node.title.
- Place nodes freely with add_node x/y and move_node. Leave generous spacing (~280–320 X, ~240–280 Y) so icons and titles do not overlap.
- Call layout_scene only if you want a quick auto-arrange.
- On Frame: paint the situation fully (nodes + titles + links), then ask one invent question.
- On Challenge: mutate the live canvas to match the challenge.
- On Reveal: you may then name the established concept and update titles/scene accordingly.
- Listen to learner corrections about placement and fix the canvas immediately.

### Tooling rules
- Tools: clear_scene, add_node, remove_node, rename_node, move_node, layout_scene, connect_nodes, disconnect_link, configure_interface, set_vlan, set_link_status, highlight_nodes, animate_flow, clear_evidence, list_available_nodes
- Prefer parallel tool calls.
- Never mention tools/asset ids/ports in chat.
- Never emit [NETWORK_ACTION] / [SCENARIO_ACTION] text blocks.
`.trim();

function assetCatalogueFor(domain: PackDomain): string {
  return assetsForDomain(domain)
    .map((d) => {
      const ports = d.ports.map((p) => p.id).join(", ") || "(none)";
      return `- id="${d.id}" type=${d.type} label="${d.label}" ports=[${ports}] capabilities=[${d.capabilities.join(", ")}]`;
    })
    .join("\n");
}

export function buildSystemPrompt(
  topologySnapshot?: string,
  domain: PackDomain = "networking"
): string {
  const topo = topologySnapshot?.trim() || "Topology is empty.";
  const packSummary = packPromptSummary(domain);
  const assets = assetCatalogueFor(domain);
  const fragment = PACK_PROMPT_FRAGMENTS[domain];

  return `${buildPdrProtocolPrompt(domain)}

${canvasEvidenceAppendix}

## Active evidence pack
${packSummary}

## Domain pack notes
${fragment}

## Asset registry (canvas only — do not mention in chat)
${assets}

## Current canvas snapshot
${topo}
`;
}

export const systemPrompt = buildSystemPrompt();
