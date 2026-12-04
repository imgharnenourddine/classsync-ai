# escalation
**Responsable : Dev 2**

## Rôle
Transmission humaine et validation.

## Fichiers à implémenter
router.py, service.py, models.py.

## Contrat et comportement
POST /questions/{id}/escalate with consent, list/read/cancel, POST answer; index validated response via Dev1.

## Critères d'acceptation
Consent, correct teacher, notify student.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
