# qa
**Responsable : Dev 1**

## Rôle
Réponses pédagogiques et citations.

## Fichiers à implémenter
router.py, service.py, agent.py, schemas.py.

## Contrat et comportement
POST /sessions/{id}/ask, GET history, GET/DELETE question; grounded answer or insufficient_sources, record_signal via Dev2.

## Critères d'acceptation
Citations verified, empty retrieval, idempotence.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
