# Pack specification (networking MVP)

ClassSync currently ships one curated pack: **Networking Core**.

## Contract

- Domain: `networking`
- Renderer: `diagram-2d` (`TopologyDiagram`)
- Assets: ids registered in `lib/network/registry.ts`
- Scene construction: LLM scene tools (`lib/network/tools.ts`), not fixed scenario templates

## Adding a device

1. Drop a PNG under `public/assets/network/`.
2. Register it in `lib/network/registry.ts` with ports and capabilities.
3. Restart the dev server so the system prompt catalogue refreshes.

## Future packs

Chemistry and cloud packs were removed from the MVP. Reintroduce them as separate packs with their own asset trees and prompt fragments when needed.
