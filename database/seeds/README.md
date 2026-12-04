# Données de développement

[networking.json](networking.json) contient les données synthétiques utilisées par le parcours d’intégration. Après activation de l’environnement et configuration de la base de test dédiée, exécuter `python -m pytest -q tests/test_business.py -k networking_demo` depuis `backend/`. Le test crée un schéma isolé, génère des comptes temporaires et un PDF, vérifie les API, puis supprime le schéma de test. Aucun appel OpenAI réel ni mot de passe prédéfini.
