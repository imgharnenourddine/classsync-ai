# Dev 2 — Business Logic Backend
Branche : `feature/business-backend`.

## Responsabilité
H0 DB/auth/contrats, H1–3 classes/sessions/ressources, H3–5 breakpoints et signaux, H5–6 escalade/mémoire/rapports. Possède migrations, main.py et permissions. Exposer record_signal et record_evidence aux autres. Utiliser indexation Dev1 ; ne pas recréer RAG. Vérifier isolation et agrégation distincte.

## Périmètre
- [core](../../backend/app/core/README.md)
- [auth](../../backend/app/auth/README.md)
- [users](../../backend/app/users/README.md)
- [classrooms](../../backend/app/classrooms/README.md)
- [enrollments](../../backend/app/enrollments/README.md)
- [sessions](../../backend/app/sessions/README.md)
- [resources](../../backend/app/resources/README.md)
- [breakpoints](../../backend/app/breakpoints/README.md)
- [analytics](../../backend/app/analytics/README.md)
- [escalation](../../backend/app/escalation/README.md)
- [learning_memory](../../backend/app/learning_memory/README.md)
- [reports](../../backend/app/reports/README.md)

## Contrats obligatoires
[REST](../API_CONTRACT.md), [DB](../DATABASE_SCHEMA.md), [WebSocket](../WEBSOCKET_CONTRACT.md), [architecture](../ARCHITECTURE.md).

## Livrables
- Implémentation réelle des modules possédés, validation des entrées/sorties, erreurs et autorisations.
- Tests unitaires et d'intégration du périmètre ; fixtures synthétiques.
- Documentation des commandes de lancement et dépendances, PR testée vers main.
- Démo sur VLAN/DNS/DHCP ; lire [scénario](../DEMO_SCENARIO.md).

## Définition de terminé
Le parcours fonctionne avec les autres modules, sans clé exposée ni données privées, tests négatifs inclus. Tout écart de contrat est documenté et validé par les développeurs consommateurs.
