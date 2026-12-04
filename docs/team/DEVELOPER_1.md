# Dev 1 — AI & RAG Backend
Branche : `feature/ai-rag`.

## Responsabilité
H0 tester audio avec Dev4, H1–3 transcript/ingestion/retrieval, H3–5 Q&A citations/checkpoints, H5 rewind et correction. Fournir search_context à Dev3 et ingest_validated_answer à Dev2. Consommer auth/session/resource services Dev2. Définir source IDs, offsets et séquences ; tester deux classes et absence de source.

## Périmètre
- [transcription](../../backend/app/transcription/README.md)
- [rag](../../backend/app/rag/README.md)
- [qa](../../backend/app/qa/README.md)
- [rewind](../../backend/app/rewind/README.md)
- [checkpoints](../../backend/app/checkpoints/README.md)
- [agents](../../backend/app/agents/README.md)
- [websocket](../../backend/app/websocket/README.md)

## Contrats obligatoires
[REST](../API_CONTRACT.md), [DB](../DATABASE_SCHEMA.md), [WebSocket](../WEBSOCKET_CONTRACT.md), [architecture](../ARCHITECTURE.md).

## Livrables
- Implémentation réelle des modules possédés, validation des entrées/sorties, erreurs et autorisations.
- Tests unitaires et d'intégration du périmètre ; fixtures synthétiques.
- Documentation des commandes de lancement et dépendances, PR testée vers main.
- Démo sur VLAN/DNS/DHCP ; lire [scénario](../DEMO_SCENARIO.md).

## Définition de terminé
Le parcours fonctionne avec les autres modules, sans clé exposée ni données privées, tests négatifs inclus. Tout écart de contrat est documenté et validé par les développeurs consommateurs.
