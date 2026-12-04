# resources
**Responsable : Dev 2**

## Rôle
Upload et métadonnées des supports.

## Fichiers à implémenter
router.py, storage.py, models.py.

## Contrat et comportement
Multipart upload/list, download, patch/delete; call Dev1 ingest_resource; pending/indexing/ready/failed.

## Critères d'acceptation
File limits, ownership, delete vectors.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 2](../../../docs/DEV2_INTEGRATION.md) pour les commandes, le périmètre vérifié et les interfaces.
