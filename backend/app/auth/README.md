# auth
**Responsable : Dev 2**

## Rôle
Inscription/login JWT.

## Fichiers à implémenter
router.py, service.py, schemas.py.

## Contrat et comportement
POST /auth/register, /auth/login; hash passwords, role policy.

## Critères d'acceptation
Wrong password, duplicate email, expiry.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
