# websocket
**Responsable : Dev 1**

## Rôle
Transport partagé et canaux autorisés.

## Fichiers à implémenter
router.py, manager.py, events.py.

## Contrat et comportement
WS /ws/sessions/{id}; auth first, broadcast member/teacher/user channels; Dev2 permissions.

## Critères d'acceptation
Private events not leaked, reconnect.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
