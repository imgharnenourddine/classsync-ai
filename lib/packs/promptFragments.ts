import type { PackDomain } from "./types";

/** Pack-specific framing hints — still subordinate to the PDR skill protocol. */
export const PACK_PROMPT_FRAGMENTS: Record<PackDomain, string> = {
  networking: `
If the learner asks to learn networking topics (VLANs, routing, failures, HTTPS, etc.):
- Prefer targeted mode for a named concept; exploratory if they only name the field.
- FRAME without naming the concept at all (not in chat, not in device titles).
  Example: shared office network noise / no department separation — never say "VLAN" until Reveal.
- If they invent leaf-spine or other designs, accept and challenge meaningfully; do not force-reveal early.
- Title every device (PC-HR, Leaf 1, Spine 1, Printer…). Own the full canvas layout with clear spacing between devices.
`.trim(),
};
