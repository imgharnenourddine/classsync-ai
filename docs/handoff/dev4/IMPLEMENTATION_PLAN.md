# Dev 4 implementation plan

Build the ClassSync AI web app, teacher microphone capture, and Chrome student side panel on `feature/frontend-extension`. The web app uses Next.js App Router, TypeScript, Tailwind CSS, and shadcn/ui in light mode. Both clients use the existing FastAPI backend.

## 1. Ship the classroom foundation

- Scaffold `frontend/` with pnpm. Configure shadcn/ui light theme tokens and set the document color scheme to light. Start with Button, Input, Label, Alert, Dialog, Tabs, and Badge. Verify the light appearance with the OS set to dark.
- Derive REST types from [runtime OpenAPI](../../../contracts/openapi.yaml). Add a shared REST client for Bearer authentication, pagination, API errors, and expired sessions. Define public API and WebSocket URLs and configure the exact web origin in backend CORS.
- Implement login, registration, logout, and role-aware navigation. Build the teacher class list and class creation flow, plus the student class list and join-code flow. Add loading, empty, validation, and error states.
- Add class detail pages with lecture lists and PDF resources. Teachers can create lectures, upload materials, and see indexing status. Students can open authorized resources.

**Acceptance:** A teacher creates a class, shares the code, and uploads a PDF. A student joins and opens the class on desktop and at 360 px. An unrelated student cannot access its resources.

## 2. Deliver a live lecture

- Build the teacher and student session pages. Use two panels on desktop and tabs on mobile. Display connection state, transcript history, partial and final text, checkpoints, and a transcript auto-scroll control.
- Implement a shared WebSocket client with first-message authentication and ping/pong. On reconnect, rejoin the stream and reconcile it with paginated REST catch-up using `after_seq`. Deduplicate by sequence and event ID, apply corrections and deletions, and refresh checkpoints and session state.
- Coordinate with Dev 1 on capture. Get teacher consent and microphone permission before starting the lecture. Convert mic samples to mono PCM16 little-endian at 24 kHz, wait for `audio.started`, and send binary frames of at most 32 KiB. Use the server offset on recovery. Send `audio.stop`, wait for normal socket closure, then stop the lecture over REST. Release mic tracks on stop and on startup failure.

**Acceptance:** A consenting teacher can capture a real microphone while Meet is open. Two enrolled students see the transcript, and a disconnected student recovers missed finals without duplicates. Test permission denial, producer disconnect, expired auth, and an unauthorized WebSocket subscription.

## 3. Complete the learning and teaching flows

- Add a persistent student breakpoint action using a known session offset and optional checkpoint. Add private breakpoint history, editing, and resolution.
- Add private Q&A and history. Reuse the same `client_request_id` when retrying a submission. Link citations to the authorized source endpoint for Smart Rewind and display the page or timestamp when supplied.
- Show the escalation action when the API allows it, collect explicit student consent, and let the teacher answer from the session dashboard. Add teacher analytics and reports, plus student learning memory.
- Label PDR as Planned until Dev 3 registers the routes. Once available, wire the available actions, version-aware responses, hints, reveal, and debrief against the published contract.

**Acceptance:** Students can mark and revisit a private breakpoint, ask a cited question, and consent to escalate an unanswered one. The teacher can answer the escalation and view aggregate difficulty and the session report. A second student cannot read the first student's question, breakpoint, or memory.

## 4. Ship the Chrome side panel

- Build the Chrome Manifest V3 side panel using the same REST and WebSocket clients, contract types, and light theme tokens where practical.
- Support student login and logout, class and lecture selection, live transcript, current checkpoint, breakpoint creation, Q&A, and citation links. Link out to the student web app for PDR when available.
- Scope permissions to the side panel and backend origin. Add storage permission only if required for extension sign-in. Teacher microphone capture stays in the web app.

**Acceptance:** Load the unpacked extension, sign in as a demo student, and follow the same lecture as the web app. Verify reconnect, token expiry, logout, and delivery of private updates to the correct student.

## Release checks

- Add unit tests for API errors, auth expiry, reconnect deduplication, transcript corrections, and PCM conversion. Add integration and authorization tests for class access, teacher-only capture, and student-owned data.
- Rehearse the [VLAN/DNS/DHCP demo](../../DEMO_SCENARIO.md) with one teacher and three synthetic student accounts. Label any fallback audio or transcript fixture explicitly. Check the web app at 360 px and verify keyboard access in the web app and side panel.
- Document setup, environment variables, test commands, and extension loading. Keep browser configuration limited to public endpoints and user authentication. Record contract changes in the same PR and coordinate them with the owning developer.

## References

- [Dev 4 scope](../../team/DEVELOPER_4.md) and [handoff](README.md)
- [REST contract](../../API_CONTRACT.md), [WebSocket contract](../../WEBSOCKET_CONTRACT.md), and [database schema](../../DATABASE_SCHEMA.md)
- [Cloud environment](../../CLOUD_ENVIRONMENT.md) and [test criteria](../../TESTING.md)
