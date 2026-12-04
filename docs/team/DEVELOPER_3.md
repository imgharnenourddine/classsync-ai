# Dev 3 — PDR Learning Engine
Branche : `feature/pdr-engine`.

## Responsabilité
H0 protocole et mock retrieval, H1–3 machine à états et scénario VLAN, H3–5 défi adaptatif, reveal, transfert et sauvegarde, H5 intégration. Lire le PDR-Skill-Lab original fourni par équipe (non republié intégralement dans dépôt public). Utiliser search_context Dev1 et record_evidence Dev2. Donner à Dev4 état/version/actions. Ne jamais exposer solution avant reveal.

## Périmètre
- [pdr](../../backend/app/pdr/README.md)

## Contrats obligatoires
[REST](../API_CONTRACT.md), [DB](../DATABASE_SCHEMA.md), [WebSocket](../WEBSOCKET_CONTRACT.md), [architecture](../ARCHITECTURE.md).

## Livrables
- Implémentation réelle des modules possédés, validation des entrées/sorties, erreurs et autorisations.
- Tests unitaires et d'intégration du périmètre ; fixtures synthétiques.
- Documentation des commandes de lancement et dépendances, PR testée vers main.
- Démo sur VLAN/DNS/DHCP ; lire [scénario](../DEMO_SCENARIO.md).

## Définition de terminé
Le parcours fonctionne avec les autres modules, sans clé exposée ni données privées, tests négatifs inclus. Tout écart de contrat est documenté et validé par les développeurs consommateurs.
