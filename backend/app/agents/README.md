# agents
**Responsable : Dev 1**

## Rôle
Adaptateur OpenAI partagé (Dev3 possède prompts PDR, Dev2 analytics).

## Fichiers à implémenter
provider.py, tools.py.

## Contrat et comportement
Server-only adapter, structured outputs, timeouts, retries, trace IDs; verify hackathon Agents API requirement.

## Critères d'acceptation
Mock provider, failure handling, no secrets.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
