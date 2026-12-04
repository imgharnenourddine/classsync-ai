# Developer 4 — Web, extension and browser capture

The backend supports the integrated classroom workflow. The browser UI and MV3 extension remain your deliverables. The test PCM verifies the backend protocol; actual microphone capture is unverified.

## Start

1. Update from main and use [Cloud setup](../../CLOUD_ENVIRONMENT.md). Verify Node.js 24 and pnpm. Set the public REST and WebSocket addresses and configure the backend's exact CORS origin.
2. Generate or align the client types from [runtime OpenAPI](../../../contracts/openapi.yaml). Use [synthetic event fixtures](../../../demo/fixtures/ai_events.json) and the [WebSocket contract](../../WEBSOCKET_CONTRACT.md).
3. Use Bearer authentication on REST and the first auth message on WebSocket. Recheck access errors and token expiry. On reconnect fetch finals with after_seq and deduplicate by sequence/event ID.
4. Only the consenting teacher captures audio. Convert to signed PCM16 little-endian, 24 kHz mono. Send frames at or below 32 KiB. When stopping, send audio.stop, wait for normal close, then stop the lecture over REST.
5. Keep the extension student-side with narrow host permissions. Keep OpenAI and database credentials server-side. Mark PDR UI as planned until Dev 3 registers it.
6. Execute the networking demo and verify responsive layouts plus browser capture, reconnection and out-of-order events in web and extension clients.
