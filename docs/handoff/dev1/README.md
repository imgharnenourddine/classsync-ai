# Developer 1 — AI and live audio

## Delivered

Teacher PCM audio WebSocket and member events, persisted transcripts, PDF/transcript/validated answer indexing, hybrid retrieval and Smart Rewind, grounded Q&A with verified citations, and automatic checkpoints. The combined app uses real classroom permissions and the shared PostgreSQL schema. Session stop guards transcript and checkpoint writes.

## Continue from main

1. Follow [Cloud setup](../../CLOUD_ENVIRONMENT.md), then run scripts/test-backend.sh and scripts/seed-demo.sh.
2. Use the official OpenAI SDK and the existing provider boundary. The adapter uses streamed Audio Transcriptions over HTTP, Embeddings and Responses, with bounded audio windows.
3. Once the team has approved model IDs, protected credentials and authorization for paid tests, rerun the synthetic live smoke and verify real tool citations. Organizer confirmation of the agent requirement is still needed.
4. Pair with Dev 4 for browser microphone encoding, timing and buffer behavior. Review the [WebSocket contract](../../WEBSOCKET_CONTRACT.md). Q&A currently uses classroom sources and has no personal memory adaptation; scope any future memory lookup to the acting student.

See the [AI integration guide](../../DEV1_INTEGRATION.md) for models, services, and provider boundaries.
