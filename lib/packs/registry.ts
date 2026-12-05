import { DEVICE_REGISTRY } from "@/lib/network/registry";
import type { PackDomain, PackManifest, PackValidationResult } from "./types";

export const PACKS: PackManifest[] = [
  {
    id: "pack-networking-core",
    domain: "networking",
    name: "Networking Core",
    version: "0.3.0",
    description:
      "Packet, path, and infrastructure reasoning for digital networks.",
    learnerPromise:
      "See why packets move, fail, and recover across links, routers, and services.",
    renderer: "diagram-2d",
    trustLevel: "curated",
    maintainer: "ClassSync Team",
    accentColor: "#38BDF8",
    assetIds: DEVICE_REGISTRY.map((a) => a.id),
    reviewNotes: [
      "Networking-only MVP: LLM builds the canvas with scene tools under PDR.",
      "Best suited for protocol and topology reasoning, not full packet simulation.",
    ],
  },
];

export const PACK_BY_DOMAIN: Record<PackDomain, PackManifest> = {
  networking: PACKS.find((p) => p.domain === "networking")!,
};

export function getPack(domain: PackDomain): PackManifest {
  return PACK_BY_DOMAIN[domain];
}

export function assetsForDomain(domain: PackDomain) {
  const pack = getPack(domain);
  const set = new Set(pack.assetIds);
  return DEVICE_REGISTRY.filter((a) => set.has(a.id));
}

export function validatePack(domain: PackDomain): PackValidationResult {
  const pack = getPack(domain);
  const errors: string[] = [];
  if (!pack.assetIds.length) errors.push("Pack has no assets");
  if (!pack.reviewNotes.length) errors.push("Pack has no review notes");

  const knownAssetIds = new Set(DEVICE_REGISTRY.map((a) => a.id));
  for (const id of pack.assetIds) {
    if (!knownAssetIds.has(id)) errors.push(`Unknown asset id in pack: ${id}`);
  }

  return { ok: errors.length === 0, errors };
}

export function packPromptSummary(domain: PackDomain): string {
  const pack = getPack(domain);
  return [
    `Active pack: ${pack.name} (${pack.domain}) trust=${pack.trustLevel}`,
    `Description: ${pack.description}`,
    `Learner promise: ${pack.learnerPromise}`,
    `Renderer: ${pack.renderer}`,
    `Assets: ${pack.assetIds.join(", ")}`,
  ].join("\n");
}
