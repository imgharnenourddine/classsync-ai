# enrollments
**Responsable : Dev 2**

## Rôle
Inscription et appartenance.

## Fichiers à implémenter
router.py, service.py, models.py.

## Contrat et comportement
POST /classes/join, GET/DELETE /classes/{id}/enrollments; unique membership.

## Critères d'acceptation
Idempotent join, revoked access.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
