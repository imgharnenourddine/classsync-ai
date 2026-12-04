# checkpoints
**Responsable : Dev 1**

## Rôle
Segmentation automatique par concept.

## Fichiers à implémenter
router.py, agent.py, service.py, models.py.

## Contrat et comportement
GET/POST /sessions/{id}/checkpoints, GET/PATCH/DELETE /checkpoints/{id}; detect stable change; save concept, summary, interval, source IDs; professor correction.

## Critères d'acceptation
VLAN to DNS, no duplicate, valid intervals.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
