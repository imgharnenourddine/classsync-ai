# ClassSync AI

Copilote pédagogique en temps réel pour Google Meet — Codex AI Hackathon, ENSA Berrechid

**Statut : backend Dev 1 et Dev 2 intégré. Le moteur PDR, le web et l’extension restent à développer.**

## Vision
Le professeurs enseigne normalement dans Meet ; les étudiants ouvrent la plateforme web responsive ou le panneau latéral Chrome. Une capture autorisée par session produit une transcription horodatée commune. Le RAG combine cette transcription avec les supports du professeur et les réponses validées. Chaque étudiant peut poser des questions sourcées, retrouver un passage, marquer un blocage et apprendre par découverte (PDR). Le professeur reçoit des signaux agrégés et traite les questions non résolues

## Parcours
Avant : professeur crée la classe, importe les supports, partage un code ; étudiant rejoint et consulte les ressources. Pendant : démarrage de session, capture du microo du professeur, diffusion live, indexation progressive, checkpoints automatiques par concept, breakpoints privés, Q&A, rewind, PDR facultatif et escaladee avecc accord. Après : arrêtt de la capture, historiquee, révision des breakpoints, sessions PDR, mémoire et rapport collectif.

## Fonctions et responsabilités
| ID | Fonction | Owner |
|---|---|---|
| F01 | Live Transcription | Dev 1 |
| F02 | Hybrid Live RAG | Dev 1 |
| F03 | Smart Q&A | Dev 1 |
| F04 | Smart Rewind | Dev 1 |
| F05 | Collective Intelligence | Dev 2 |
| F06 | Smart Escalation | Dev 2 |
| F07 | Personal Learning Memory | Dev 2 |
| F08 | PDR Learning Mode | Dev 3 |
| F09 | Automatic Checkpoints | Dev 1 |
| F10 | Personal Breakpoints | Dev 2 |

Dev 2 possède aussi auth, utilisateurs, classes, inscriptions, sessions, supports (métadonnées), rapports et migrations. Dev 4 possède toutes les interfaces, l'extension et la capture navigateur côté professeur ; Dev 1 possède la réception audio et la transcription. Les deux coordinateurs valident ensemble le format audio.

## Documentation
- [Cahier des charges](docs/CAHIER_DES_CHARGES.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API REST](docs/API_CONTRACT.md), [WebSocket](docs/WEBSOCKET_CONTRACT.md), [données](docs/DATABASE_SCHEMA.md)
- [Dev 1](docs/team/DEVELOPER_1.md), [Dev 2](docs/team/DEVELOPER_2.md), [Dev 3](docs/team/DEVELOPER_3.md), [Dev 4](docs/team/DEVELOPER_4.md)
- [Intégration](docs/INTEGRATION_GUIDE.md), [sécurité](docs/SECURITY.md), [tests](docs/TESTING.md), [démo réseaux](docs/DEMO_SCENARIO.md)
- [Instructions Codex](AGENTS.md) et [workflow Git](CONTRIBUTING.md)

## Organisation
```
backend/app/       # modules FastAPI, Dev 1–3
frontend/          # web Next.js, Dev 4
chrome-extension/ # Manifest V3, Dev 4
contracts/         # contrat partagé
database/          # migrations et seeds, Dev 2
demo/              # supports fictifs réseaux
docs/              # spécifications et responsabilités
```



## Choix techniques proposés
Python/FastAPI/Pydantic/SQLAlchemy/Alembic, PostgreSQL + pgvector, Next.js/TypeScript/Tailwind, Chrome MV3 side panel, REST + WebSocket, OpenAI transcription/embeddings/agents. Un seul backend modulaire ; pas de microservices pour le MVP. Vérifier avec les organisateurs l'API agentique exigée et l'accès réel avant de choisir son adaptateur. Ne pas confondre développement avec Codex et intégration agentique du produit.

## Démarrage équipe
```sh
git clone https://github.com/imgharnenourddine/classsync-ai.git
cd classsync-ai
```
Lire AGENTS.md, les contrats puis sa fiche. Branches : feature/ai-rag, feature/business-backend, feature/pdr-engine, feature/frontend-extension. Intégrer tôt par PR. Suivre le [démarrage Codex Cloud](docs/CLOUD_ENVIRONMENT.md) et les fiches de passation [Dev 1](docs/handoff/dev1/README.md), [Dev 2](docs/handoff/dev2/README.md) [Dev 3](docs/handoff/dev3/README.md) et [Dev 4](docs/handoff/dev4/README.md)

## MVP et démo
Cours fictif réseaux (VLAN, DNS, DHCP). Démontrer capture/transcription, RAG avec citations, breakpoint/checkpoint, PDR VLAN, regroupement de questions, escalade puis mémoire. Capturer le microphone du professeur avec consentement ; tester simultanément Meet. Repli explicite : audio de test ou transcription simulée, sans prétendre que c'est du live. Extension étudiante reçoit le flux, elle ne capture pas Meet. Sur mobile utiliser le site responsive.

## Confidentialité et limites
Dépôt public : jamais de secrets, de supports non autorisés ni de transcriptions ou profils réels. Aucun audio conservé sans consentement explicite. Accès filtré par classe et rôle. Le PDR est expérimental ; ne pas annoncer de gains pédagogiques non mesurés. Tous les exemples de données sont fictifs. Le nom, la stack et les contrats initiaux sont des choix de conception à valider en équipe
