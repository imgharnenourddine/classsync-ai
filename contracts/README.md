# Contrats communs

[openapi.yaml](openapi.yaml) est exporté depuis l’application FastAPI via `python export_openapi.py` dans `backend/`. Il contient les routes exécutables, avec leur préfixe `/api/v1`. Le [contrat REST](../docs/API_CONTRACT.md) documente aussi les flux prévus et le [contrat WebSocket](../docs/WEBSOCKET_CONTRACT.md) couvre le temps réel. Les schémas de conception PDR sont conservés dans [pdr-planned.yaml](schemas/pdr-planned.yaml). Les exemples sont synthétiques.
