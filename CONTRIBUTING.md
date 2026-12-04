# Travail à quatre
Branches feature/ai-rag (Dev 1), feature/business-backend (Dev 2), feature/pdr-engine (Dev 3), feature/frontend-extension (Dev 4).
1. Cloner, checkout sa branche, lire AGENTS.md et sa fiche.
2. Valider contrats et schéma ensemble avant le code. Dev 2 seul fusionne les migrations ; Dev 1 et Dev 3 fournissent leurs modèles.
3. PR petites et testées vers main ; réintégrer main régulièrement. Ne pas force-push main. Un collègue valide chaque PR si possible.
4. Commits explicites : feat(rag), fix(auth), docs(api), test(pdr).
5. En cas de changement de contrat, prévenir Dev 4 et mettre à jour les types/fixtures dans la même PR.
Definition of done : fonctionnalité testée, isolation des classes vérifiée, erreurs gérées, documentation à jour, parcours intégré. Ne pas committer .env ni enregistrements.