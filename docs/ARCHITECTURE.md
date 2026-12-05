# Architecture

## Runtime path

1. Learner chats in `app/page.tsx`.
2. `POST /api/chat` builds a PDR system prompt (`prompts/system`) and runs `streamText` with networking scene tools (`lib/network/tools.ts`).
3. Tools mutate a per-chat topology session on the server.
4. Tool outputs (topology + optional evidence) stream back; the client syncs `TopologyDiagram`.
5. Chat text stays coaching-only (markdown). Legacy `[NETWORK_ACTION]` / `[SCENARIO_ACTION]` blocks are stripped if present.

## Canvas

`components/network/TopologyDiagram.tsx` renders an SVG topology:

- Device icons from `public/assets/network/`
- Titles from `hostname` / `label`
- Links as copper cable paths
- Optional highlight rings and packet chips from `useLiveEvidence`

## Packs

MVP is **networking-only** (`lib/packs`). Scene construction is tool-driven; there is no fixed scenario autoplay player.

## Key modules

| Path | Role |
|------|------|
| `app/api/chat/route.ts` | Chat + tools |
| `lib/network/tools.ts` | Scene tool definitions |
| `lib/network/topology.ts` | Logical topology mutations |
| `lib/network/registry.ts` | Allowed device catalogue |
| `lib/network/layout.ts` | Optional auto-arrange + view bounds |
| `prompts/system/*` | PDR + canvas instructions |
| `hooks/useLiveEvidence.ts` | Highlight / flow evidence for the diagram |
