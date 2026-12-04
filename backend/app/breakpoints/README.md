# breakpoints
**Responsable : Dev 2**

## Rôle
Marqueurs personnels manuels.

## Fichiers à implémenter
router.py, service.py, models.py.

## Contrat et comportement
POST/GET /sessions/{id}/breakpoints, GET/PATCH/DELETE /breakpoints/{id}, resolve; save current offset even without checkpoint.

## Critères d'acceptation
Private ownership, resolve, resume.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
