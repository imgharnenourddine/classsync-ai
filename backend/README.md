# Backend ClassSync AI

Le monolithe FastAPI expose la santé, l’inscription, la connexion et le profil de l’utilisateur connecté. Le point d’entrée unique est `app.main:create_app`. Les contrats REST et WebSocket se trouvent dans [docs](../docs).

## Démarrer dans Codex Cloud

Depuis la racine du dépôt, démarrez PostgreSQL avec l’environnement préparé, puis installez les dépendances verrouillées sous Python 3.12 :

```bash
/workspace/.classsync/start-db.sh
source /workspace/.classsync/activate.sh
python -m pip install -r backend/requirements.txt
```

Configurez `JWT_SECRET` dans les paramètres protégés de l’environnement. Utilisez une clé aléatoire d’au moins 32 octets. Les variables d’environnement priment sur le fichier local `.env` ignoré par Git. Consultez [le modèle .env](../.env.example) pour les noms de variables.

```bash
cd backend
alembic upgrade head
uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

Dans un autre terminal, `curl --fail http://127.0.0.1:8000/api/v1/health` doit retourner `{"status":"ok"}`. La route renvoie 503 si la base, la table des utilisateurs ou pgvector est indisponible. La migration initialise les utilisateurs et active pgvector. Si le rôle de migration ne peut pas installer cette extension, faites-la activer dans la base cible par un administrateur. Le downgrade conserve l’extension, qui peut être partagée avec d’autres migrations.

`DEMO_MODE=false` réserve l’inscription publique aux étudiants. Avec `DEMO_MODE=true`, elle accepte aussi les enseignants. Limitez le débit d’inscription et de connexion à la passerelle avant une exposition publique. Les tests de ce socle n’appellent aucun service OpenAI.

## Tests

Depuis `backend/`, exportez `TEST_DATABASE_URL` vers une base PostgreSQL distincte dont le nom se termine par `_test`, avec pgvector et un rôle autorisé à créer un schéma. L’activation Cloud renseigne cette URL. Les tests créent puis suppriment des schémas uniques dans cette base. Les tests d’intégration sont ignorés si cette variable est absente.

```bash
python -m pytest
ruff check --config pyproject.toml . ../database/migrations
```

## Interfaces partagées pour Dev 1 et Dev 3

| Import | Utilisation |
| --- | --- |
| `app.core.config.Settings`, `get_settings` | Configuration commune et dépendance FastAPI `Depends(get_settings)`. |
| `app.core.database.Base`, `UUIDTimestampMixin` | Base déclarative unique. Le mixin fournit un UUID et des dates PostgreSQL avec fuseau, rendues en UTC. |
| `app.core.database.get_db`, `DbSession` | `db: DbSession` ou `Depends(get_db)`. Une session SQLAlchemy **synchrone** par requête. |
| `app.core.dependencies.require_user`, `CurrentUser` | `user: CurrentUser` ou `Depends(require_user)`. Charge l’utilisateur courant depuis son JWT Bearer. |
| `app.core.dependencies.require_class_member`, `require_teacher` | `Depends(require_class_member)` ou `Depends(require_teacher)` si le paramètre de chemin est `class_id`. Pour un ID résolu côté serveur, appelez la fonction avec `(class_id, user, db)`. Les deux fonctions refusent l’accès tant que les tables de classes et d’inscriptions ne permettent pas de vérifier l’appartenance ou la propriété. |
| `app.core.dependencies.require_user_from_token` | `require_user_from_token(token, db, settings)` pour l’authentification WebSocket après réception du premier message. |
| `app.core.errors.APIError`, `app.core.schemas.ErrorResponse` | Erreurs JSON communes. |
| `app.users.models.User`, `UserRole`, `app.users.schemas.UserRead` | Identité, rôle et représentation publique sans hash. |

Utilisez des handlers REST `def` pour les opérations SQL. Le service coordonne la transaction et décide du commit. Le repository exécute les requêtes sans commit. La dépendance ferme la session et annule toute transaction encore ouverte. Pour un handler WebSocket asynchrone, exécutez chaque unité SQL synchrone dans un thread de travail et ouvrez puis fermez la session dans ce même thread. Retournez les données utiles au handler et fermez la session avant de reprendre la boucle WebSocket. Les services métier des classes et sessions arriveront dans les missions suivantes.
