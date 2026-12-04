# rag
**Responsable : Dev 1**

## Rôle
Ingestion PDF et transcript, retrieval hybride.

## Fichiers à implémenter
ingestion.py, chunking.py, embeddings.py, retrieval.py, models.py.

## Contrat et comportement
POST /resources/{id}/reindex; search_context(class_id,session_id,query,limit); semantic+lexical fusion, page and timestamps; index validated answer.

## Critères d'acceptation
Isolation classe, incremental ingestion, source deletion.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.

Voir le [guide d’intégration Dev 1](../../../docs/DEV1_INTEGRATION.md) pour le code disponible, les tests et les dépendances requises.
