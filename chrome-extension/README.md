# Extension Chrome — Dev 4
Manifest V3, side panel (Chrome desktop). Bouton ouvre panneau pendant Meet ; login via backend, code classe/session, transcript live, checkpoint courant, breakpoint en un clic, Q&A et citations, lien vers PDR web. Pas de capture audio étudiante, pas de lecture DOM Meet nécessaire au MVP. Permissions minimales sidePanel, storage si nécessaire, host_permissions limitées à backend ; éviter all_urls. Ne jamais stocker clé OpenAI. Tester Load unpacked, reconnexion, logout et invalidation token. Web mobile reste alternative.

## Load locally

Keep the FastAPI backend available at `http://localhost:8000`. From the repository root, run:

```sh
npm ci --prefix frontend
npm run build:extension --prefix frontend
```

Open `chrome://extensions` in Chrome 116 or newer, enable **Developer mode**, and select **Load unpacked**. Choose `chrome-extension/dist`. Pin **ClassSync AI** and click its toolbar button from the Meet tab.

Sign in with a student account, select a class and lecture, and keep the side panel open while the teacher captures audio from the ClassSync web app. Use **Mark for review** to save a private timestamp, or **Questions & review** to ask a question and inspect citations. **Open lecture on the web** opens the same lecture in the student app. Live transcription and AI answers need the backend's configured provider.

The side panel shares the web app's REST client, WebSocket subscription, student tools, types, and light theme. It requests only the side-panel permission and access to the configured backend host. For a remote instance, set public `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL`, and `NEXT_PUBLIC_WEB_URL` before building. Reload the unpacked extension after rebuilding. The web dev server continues to hot-reload independently.
