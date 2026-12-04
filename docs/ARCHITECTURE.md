# Architecture
Monorepo, monolithe modulaire FastAPI. PostgreSQL+pgvector pour métier et vecteurs, stockage local privé en démo (adaptateur stockage objet ensuite). Next.js TS, extension Chrome MV3. Un processus backend pour MVP ; bus WS en mémoire (Redis/pubsub à prévoir avant plusieurs workers).
```mermaid
flowchart TD
T[Professeur web + micro] --> A[API audio]
A --> S[Transcription OpenAI]
S --> DB[(Postgres + pgvector)]
D[PDF professeur] --> I[Extraction et indexation]
I --> DB
S --> W[WebSocket]
S --> C[Agent checkpoints]
C --> DB
U[Étudiant web ou extension] --> Q[Agent Q&A]
Q --> DB
U --> P[Agent PDR + état]
P --> DB
Q --> G[Analytics et escalade]
P --> M[Mémoire personnelle]
G --> W
W --> U
W --> T
```
## Interfaces inter-modules (Python)
- Dev 2 : require_user(), require_class_member(class_id,user), require_teacher(class_id,user), session_service.get_live(id), resource_service.get_authorized(id), transaction et repos communs.
- Dev 1 : ingest_resource(resource_id), ingest_final_segment(session_id,seq,start_ms,end_ms,text,language), search_context(class_id,session_id,query,limit=6), ask(user_id,session_id,question), resolve_citation(source_id). Recherche limitée à classe et ressources READY ; renvoie source_type/source_id/excerpt/page/start_ms/end_ms.
- Dev 3 : start_pdr(user_id,session_id,concept_id,checkpoint_id?), respond(pdr_id,user_id,text), reveal(pdr_id,user_id), get_state(pdr_id). Utilise search_context, pas de base indépendante.
- Dev 2 : record_signal(class_id,session_id,student_id,concept,evidence_id,kind), memory_service.record_evidence(...), escalation_service.create(...), report_service.generate(session_id).
- WS : publish_session(event), publish_teacher(event), publish_user(user_id,event). Ne jamais diffuser données privées sur session.
## Audio
Dev 4 capture microphone du professeur depuis navigateur avec accord et test Meet simultané ; Dev 1 reçoit WS audio binaire. Contrat MVP : PCM signed 16-bit little endian mono 24 kHz, séquences et offsets calculés sur échantillons ; confirmer format réel accepté par adaptateur OpenAI. Si changement, documenter avant intégration. Une seule source active par session. Les étudiants n'enregistrent rien. Extension étudiante side panel.
## OpenAI
Adaptateurs server-side transcription, embeddings, agents. Q&A dispose d'outil retrieval et propose escalation, checkpoint agent segmente, PDR dispose de retrieval et évaluation structurée, analytics regroupe. Valider technologie agentique imposée avec jury ; ne pas affirmer que SDK suffit. Timeouts, retries bornés, limites par utilisateur. Aucun secret côté client.
## Déploiement
MVP local : backend 8000, frontend 3000, PostgreSQL 5432. HTTPS/WSS en déploiement distant, origins explicites, migrations avant lancement. Les commandes exactes d'installation dépendent des manifests à implémenter.