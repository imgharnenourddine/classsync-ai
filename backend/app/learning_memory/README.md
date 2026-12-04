# learning_memory
**Responsable : Dev 2**

## Rôle
Mémoire individuelle et preuves.

## Fichiers à implémenter
router.py, service.py, models.py.

## Contrat et comportement
GET /classes/{id}/memory, GET/PATCH/DELETE /memory/{id}; record_evidence from PDR/breakpoint; status not official grade.

## Critères d'acceptation
Idempotent evidence, privacy, reset.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
