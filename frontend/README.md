# Frontend — Dev 4
Next.js TypeScript + Tailwind. Routes /login, /register, /teacher, /teacher/classes/[id], /teacher/sessions/[id], /student, /student/classes/[id], /student/sessions/[id], /student/memory, /student/pdr/[id]. Auth role-aware ; API/WS centralisés. Desktop deux panneaux, mobile onglets ; 360px minimum testé. Live transcript auto-scroll désactivable, checkpoint timeline, bouton breakpoint permanent, Q&A citations, rewind, PDR hint/reveal, mémoire. Professeur : CRUD classe/support/session, capture consentie, analytics, escalades, rapports. Afficher statut d'indexation et connexion, empty/loading/error. Pas de clé OpenAI. Mocks seulement explicitement DEMO_MODE. Voir docs/team/DEVELOPER_4.md.

## Classroom foundation

Run the existing FastAPI backend using the [environment guide](../docs/CLOUD_ENVIRONMENT.md). From `frontend/` run:

```sh
npm ci
npm run dev
npm test
npm run build
```

The web app uses shadcn/ui components with a light theme. Set `NEXT_PUBLIC_API_URL` in `.env.local` to override `http://localhost:8000/api/v1`. Allow the exact Next.js origin in backend `CORS_ORIGINS`. Teacher self-registration requires backend demo mode. The browser stores the expiring bearer token in tab-scoped session storage and validates restored sessions with `GET /users/me`.

Sign in as a teacher, create a classroom and a lecture, then upload a synthetic PDF. Use **Index PDF** to request indexing with the configured backend AI provider. Sign in as a student in a separate browser context, enter the classroom code, and download the PDF. Check that a student outside the classroom cannot open it and that the layout fits 360 px.

See the [Dev 4 implementation plan](../docs/handoff/dev4/IMPLEMENTATION_PLAN.md) for subsequent milestones.

## Live lectures

Open a lecture from the class detail page. The teacher confirms consent and grants microphone access on HTTPS or localhost. An enrolled student can open the same lecture from a different browser context. The session feed shows the connection state, partial and final transcript, and checkpoints. On reconnect, the app refreshes stored transcript rows and checkpoints while buffering incoming events.

The WebSocket base defaults to `/ws` on the API origin. Override it with `NEXT_PUBLIC_WS_URL` if needed. The microphone pipeline requests mono input and converts it to 24 kHz PCM16 little-endian in an AudioWorklet. The teacher can resume capture if the producer disconnects. Use **End lecture** to flush the final audio frame before closing the lecture. The live feed groups adjacent three-second transcription windows into readable passages while retaining their original timestamps. Students can mark each passage or an in-progress partial as a private review point in the web app and Chrome side panel.

Live transcription requires the backend's configured transcription provider. For acceptance, test the teacher's physical microphone while Meet is open, two enrolled student viewers, an unauthorized account, reconnect after a dropped connection, and the transcript and checkpoint views at 360 px.

## Review and teaching workflows

Students can save private timestamp markers, ask questions, open cited passages, and explicitly share eligible unanswered questions with the teacher. **Learning memory** shows saved evidence and lets students edit their notes and preferences. Discovery practice is marked Planned until Dev 3 exposes the PDR API.

Teachers can use **Class settings** to manage class details and enrollments. Lecture pages show collective difficulties, consented questions, and completed-lecture reports.

Build the shared [Chrome side panel](../chrome-extension/README.md) with `npm run build:extension`. This does not change how Next.js runs in development.

## Automatic workspace updates

The top-bar status reflects the authenticated workspace WebSocket. Classes,
lecture cards, materials and indexing status, and review or teaching workflows
refresh their authorized data after backend changes. The lecture transcript
continues to use its dedicated session feed. Restart FastAPI after upgrading
from a version without `/ws/workspace`. The frontend continues to hot-reload.

## Lecture recap and discovery practice

After a lecture ends, open its **Lecture recap** section in the web app or
Chrome side panel. Generating a recap requires the configured backend AI
provider and indexed transcript passages. Sources open through the authorized
rewind endpoint.

The **Discovery practice** screen checks the PDR API, and shows an unavailable
state until those routes are registered. When available, it uses the server's
version and available actions for responses, hints, reveal, and debrief.

## Chat with the lecture

Students can open **Chat with the lecture** as a separate web view or select
**Chat** in the Chrome panel. The live feed keeps the transcript and concept
checkpoints. Students can save a checkpoint as a private review marker and
return to its transcript timestamp later. The default search is scoped to the current
teacher transcript and uses the student's recent private questions to resolve
follow-ups. To include course documents, choose the classroom source option.
Citations open the authorized passage and can jump to its transcript position.
After the teacher ends the session, **Lecture summary** generates a cited
study recap from the indexed transcript.
