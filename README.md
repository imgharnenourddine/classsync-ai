# ClassSync AI

PDR (Problem-Driven Reinvention) networking coach with a live topology canvas.

The LLM frames realistic networking problems, paints evidence on the canvas with scene tools, challenges the learner’s inventions, and only names the target concept at Reveal.

## Features

- PDR Skill Lab facilitation (Frame → Invent → Challenge → Reveal)
- SVG topology canvas with titled Packet Tracer–style devices
- Server-side scene tools (add / move / rename / connect / highlight / animate)
- Markdown chat with a resizable panel
- Networking asset registry under `public/assets/network/`

## Quick start

```bash
npm install
cp .env.example .env.local
# add OPENAI_API_KEY
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

**Flow:** Chat → `/api/chat` (PDR + asset catalogue + tools) → tool calls mutate server topology → client syncs the canvas.

## Asset registry

Devices live under `public/assets/network/` and are catalogued in `lib/network/registry.ts`. Add a PNG, then register `id`, ports, and capabilities. The system prompt is generated from that catalogue.

## PDR skill

Runtime protocol is inlined in `prompts/system/pdrProtocol.ts`. Source materials are mirrored under `prompts/pdr/` and `pdr-skill/`.
