# transcription
**Responsable : Dev 1**

## Rôle
Réception audio et transcription live.

## Fichiers à implémenter
router.py, stream.py, adapter.py, models.py.

## Contrat et comportement
WS /ws/sessions/{id}/audio, GET transcript, PATCH/DELETE transcript; persist final only, seq + timestamps; publish final, enqueue RAG.

## Critères d'acceptation
Audio authorized, dedup, reconnect, correction.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
