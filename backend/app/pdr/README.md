# pdr
**Responsable : Dev 3**

## Rôle
Apprentissage par découverte contextualisée.

## Fichiers à implémenter
router.py, engine.py, phase_manager.py, challenge_selector.py, evaluator.py, models.py.

## Contrat et comportement
POST/GET /sessions/{id}/pdr, GET/DELETE /pdr/{id}, respond/hint/reveal/debrief; versioned state, RAG and memory tools.

## Critères d'acceptation
Adaptive challenge, valid alternatives, immediate reveal, transfer.

Respecter [API](../../../docs/API_CONTRACT.md), [DB](../../../docs/DATABASE_SCHEMA.md), [WS](../../../docs/WEBSOCKET_CONTRACT.md) et [sécurité](../../../docs/SECURITY.md). Ne pas modifier les interfaces communes sans coordination. Ce dossier décrit le travail à réaliser, pas du code déjà livré.
