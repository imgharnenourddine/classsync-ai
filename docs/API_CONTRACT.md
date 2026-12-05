# Contrat REST v0.1
Base /api/v1 ; JSON snake_case ; UUID ; UTC ISO 8601 ; offsets millisecondes. Authorization: Bearer <token>. Pagination limit (1–100), offset (>=0). Listes {items:[],total:n,limit:n,offset:n}. Erreur {error:{code,message,details?}}. Codes 200/201/204, 400 invalid_input, 401, 403/404 inaccessible, 409 invalid_state, 422 validation, 429 rate_limit, 502 upstream. Ne jamais faire confiance au student_id fourni : utiliser token.
## Endpoints (propriétaires)
Notation C/R/U/D = POST collection, GET collection+/{id}, PATCH /{id}, DELETE /{id} ; droits détaillés ci-dessous. Les opérations métier sont explicites.
| Méthode et chemin (sans préfixe) | Owner | Entrée / sortie et droits |
|---|---|---|
| POST /auth/register | 2 | email,password,display_name,role -> user (rôle professeur auto-déclaré seulement démo) |
| POST /auth/login | 2 | email,password -> access_token,token_type,expires_in,user |
| GET/PATCH/DELETE /users/me | 2 | profil personnel ; patch nom ; suppression contrôlée |
| POST/GET /classes | 2 | name,description -> classroom ; liste classes accessibles |
| GET/PATCH/DELETE /classes/{id} | 2 | membre lit ; professeur propriétaire modifie/archive |
| POST /classes/join | 2 | join_code -> enrollment ; étudiant |
| GET /classes/{id}/enrollments | 2 | professeur propriétaire |
| DELETE /classes/{id}/enrollments/{enrollment_id} | 2 | professeur ou étudiant concerné |
| POST/GET /classes/{id}/resources | 2 | multipart file,title -> resource pending ; liste membres |
| GET/PATCH/DELETE /resources/{id} | 2 | métadonnées, title, suppression et désindexation ; écriture professeur |
| GET /resources/{id}/download | 2 | fichier autorisé |
| POST /resources/{id}/reindex | 1 | professeur ; retry ingestion |
| POST/GET /classes/{id}/sessions | 2 | title -> session draft ; liste membres |
| GET/PATCH/DELETE /sessions/{id} | 2 | membre lit ; professeur modifie draft/archive |
| POST /sessions/{id}/start | 2 | consent_confirmed:boolean -> live ; professeur |
| POST /sessions/{id}/stop | 2 | -> completed ; professeur |
| GET /sessions/{id}/transcript | 1 | after_seq optionnel ; membres |
| PATCH/DELETE /transcript/{id} | 1 | text / suppression ; professeur, réindexer |
| GET /sessions/{id}/checkpoints | 1 | membres |
| POST /sessions/{id}/checkpoints | 1 | concept,summary,start_ms,end_ms,source_chunk_ids ; professeur ou service interne |
| GET/PATCH/DELETE /checkpoints/{id} | 1 | lire membre, écrire professeur |
| POST/GET /sessions/{id}/breakpoints | 2 | timestamp_ms,checkpoint_id?,reason,note? ; étudiant propriétaire |
| GET/PATCH/DELETE /breakpoints/{id} | 2 | propriétaire ; patch note/status, pas owner |
| POST /breakpoints/{id}/resolve | 2 | -> resolved ; propriétaire |
| POST /sessions/{id}/ask | 1 | question,client_request_id,checkpoint_id? -> question+answer |
| POST /sessions/{id}/chat | 1 | étudiant ; même contrat que ask, recherche limitée à la transcription de cette session ; contexte privé de suivi |
| GET /sessions/{id}/questions | 1 | historique privé étudiant |
| GET/DELETE /questions/{id} | 1 | propriétaire ; suppression contrôlée des signaux liés |
| POST /sessions/{id}/recap | 1 | membre ; session terminée ; résumé à la demande et citations de transcription valides, ou `insufficient_sources` |
| GET /sources/{id} | 1 | citation et passage autorisé (rewind) |
| POST /questions/{id}/escalate | 2 | consent:true -> escalation ; étudiant propriétaire |
| GET /sessions/{id}/escalations | 2 | professeur propriétaire ; étudiant seulement les siennes |
| GET/DELETE /escalations/{id} | 2 | accès concerné ; annulation pending |
| POST /escalations/{id}/answer | 2 | text -> resolved + réponse validée ; professeur |
| GET /sessions/{id}/analytics | 2 | agrégats professeur |
| GET /classes/{id}/memory | 2 | profil étudiant personnel |
| GET/PATCH/DELETE /memory/{id} | 2 | propriétaire ; patch note/préférence ou reset, preuves non falsifiables |
| POST/GET /sessions/{id}/pdr | 3 | concept,checkpoint_id?,level,time_budget_seconds -> state ; étudiant propriétaire |
| GET/DELETE /pdr/{id} | 3 | propriétaire ; annulation/suppression contrôlée |
| POST /pdr/{id}/respond | 3 | text,expected_version,client_request_id -> state+message |
| POST /pdr/{id}/hint | 3 | expected_version -> state+hint |
| POST /pdr/{id}/reveal | 3 | expected_version -> state+explanation |
| POST /pdr/{id}/debrief | 3 | expected_version -> state+summary |
| GET/DELETE /sessions/{id}/report | 2 | professeur ; lecture ou suppression |
| POST /sessions/{id}/report/generate | 2 | professeur ; régénération |
| GET /health | 2 | public ; 200 avec `{"status":"ok"}` si PostgreSQL, les tables requises et pgvector sont prêts ; 503 sinon |
## Socle d’authentification

L’inscription répond 201, 409 pour une adresse déjà inscrite (sans distinction de casse)
et 403 pour une inscription professeur hors mode démo. La connexion répond 200 avec
un jeton Bearer et une durée en secondes, ou 401 pour des identifiants invalides.
`GET /users/me` répond 200 avec `id,email,display_name,role,created_at,updated_at`,
ou 401 si les identifiants Bearer sont absents, invalides ou expirés.
Les routes d’inscription, de connexion et de santé sont publiques.

## Précisions métier

- `DELETE /classes/{id}` et `DELETE /sessions/{id}` archivent les entités et leurs historiques. Une session active doit être arrêtée au préalable.
- `POST /classes/join` est idempotent. La révocation par le professeur bloque l’accès et la réutilisation du code par cet étudiant.
- L’envoi d’un PDF répond 201 avec `status: pending`. Consulter la ressource pour suivre `indexing`, `ready` ou `failed`.
- Une escalade résolue indique séparément `index_status`. Un professeur peut remettre en attente un index en échec en renvoyant sa réponse à l’identique.
- `POST /sessions/{id}/ask` renvoie 429 avec `Retry-After: 60` après 12 demandes par étudiant et par minute sur le worker du MVP.
- Un rapport s’appuie sur les données agrégées persistées. Une présence non mesurée est représentée par `null`.

## Exemples de contrat
POST /sessions/{id}/ask
```json
{"question":"Pourquoi séparer les services avec un VLAN ?","client_request_id":"demo-ask-1","checkpoint_id":null}
```
200 (identifiants abrégés uniquement pour illustration)
```json
{"question_id":"q1","status":"answered","answer":{"text":"Un VLAN sépare les domaines de broadcast logiquement.","citations":[{"source_id":"s1","source_type":"transcript","excerpt":"Un VLAN segmente le réseau local.","start_ms":12000,"end_ms":19000,"page":null}]},"can_escalate":false}
```
Si insuffisant : status insufficient_sources, answer.text explicite, citations éventuellement vides, can_escalate true. Réponse complémentaire IA clairement séparée si autorisée ; pas d'attribution fictive au professeur.
POST /sessions/{id}/breakpoints : {"timestamp_ms":19000,"checkpoint_id":null,"reason":"not_understood","note":"À revoir"} -> {id,session_id,student_id,timestamp_ms,checkpoint_id,reason,note,status}.
POST /sessions/{id}/pdr : {"concept":"VLAN","level":"beginner","time_budget_seconds":180} -> {id,phase:"frame",status:"active",version:1,message:"...",available_actions:["respond","hint","reveal"],sources:[]}. POST respond : {"text":"...","expected_version":1,"client_request_id":"turn-1"}. Retour même forme, version incrémentée ; 409 si version obsolète. Sources détaillées au reveal. Pas de solution cachée dans payload avant reveal.
Analytics : {session_id,groups:[{concept_key,label,distinct_students,signal_count,examples:[...],recommendation}],threshold,min_group_size}. Exemples anonymisés/paraphrasés.
## CRUD
Les ressources utilisateur/classe/support/inscription/session/checkpoint/breakpoint ont CRUD selon droits. Les transcriptions sont créées par ingestion, les questions par ask, la mémoire par preuves, les rapports par generate. Les tours PDR et réponses validées ne sont pas réécrits arbitrairement : actions métier et suppression contrôlée. Les vecteurs sont internes, jamais CRUD public.

Le résumé de révision est disponible à la demande pour une session terminée.
Il utilise un échantillon chronologique de passages indexés et renvoie
`{status,summary,citations}`. Le statut `insufficient_sources` indique
que les passages ou les citations disponibles ne permettent pas de publier un
résumé. La limite par utilisateur est partagée avec les questions.

Le chat de transcription réutilise l’historique privé des questions de
l’étudiant dans la même session pour interpréter les relances. Seuls les
passages de transcription de cette session sont admissibles comme sources.
Les questions précédentes aident à comprendre les références et ne sont
jamais considérées comme des preuves. La limite et l’historique sont communs
avec les questions standard, avec une clé de nouvelle tentative par opération.
