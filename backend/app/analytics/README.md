# analytics
**Responsable : Dev 2**

## Rôle
Regroupement des signaux pédagogiques.

## Fichiers à implémenter
router.py, service.py, agent.py.

## Contrat et comportement
GET /sessions/{id}/analytics; record_signal, normalize concept, distinct student threshold, publish teacher only.

## Critères d'acceptation
Same student not counted twice, no PII.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
