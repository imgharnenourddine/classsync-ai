# Dev 4 — Frontend & Chrome Extension
Branche : `feature/frontend-extension`.

## Responsabilité
H0 maquettes/fixtures et capture avec Dev1, H1–3 dashboards + live, H3–5 Q&A/breakpoints/PDR, H5–6 extension et analytics/escalade. Next.js TypeScript/Tailwind et MV3 side panel. Client REST/WS unique ou partagé via types. Extension étudiante ne capture pas audio ; capture micro professeur dans web. Tester 360px, reconnexion, erreurs, auth et intégration.

## Périmètre
- [Frontend](../../frontend/README.md)
- [Extension](../../chrome-extension/README.md)

## Contrats obligatoires
[REST](../API_CONTRACT.md), [DB](../DATABASE_SCHEMA.md), [WebSocket](../WEBSOCKET_CONTRACT.md), [architecture](../ARCHITECTURE.md).

## Livrables
- Implémentation réelle des modules possédés, validation des entrées/sorties, erreurs et autorisations.
- Tests unitaires et d'intégration du périmètre ; fixtures synthétiques.
- Documentation des commandes de lancement et dépendances, PR testée vers main.
- Démo sur VLAN/DNS/DHCP ; lire [scénario](../DEMO_SCENARIO.md).

## Définition de terminé
Le parcours fonctionne avec les autres modules, sans clé exposée ni données privées, tests négatifs inclus. Tout écart de contrat est documenté et validé par les développeurs consommateurs.
