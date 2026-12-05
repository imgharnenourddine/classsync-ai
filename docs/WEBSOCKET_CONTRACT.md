# Contrat temps réel
WS /ws/sessions/{session_id} : abonné membre ; authentification via premier message {type:"auth",token:"..."} dans les 5 secondes, aucun flux avant validation. En production WSS ; ne pas mettre JWT dans URL/logs. Dev 1 possède transport/bus, Dev 2 fournit contrôle d'accès. Reconnexion : REST transcript?after_seq puis WS, dédupliquer seq/event_id ; resynchroniser checkpoints et états. ping/pong périodique.
## Enveloppe serveur
```json
{"type":"transcript.final","event_id":"uuid","session_id":"uuid","occurred_at":"2026-12-05T09:00:00Z","data":{"id":"uuid","seq":12,"start_ms":20000,"end_ms":24000,"text":"Un VLAN ...","language":"fr"}}
```
| Type | Destinataires | data |
|---|---|---|
| session.started/session.ended | membres | status,started_at,ended_at |
| transcript.partial | membres | seq,text,start_ms (éphémère) |
| transcript.final | membres | id,seq,start_ms,end_ms,text,language |
| transcript.corrected | membres | id,seq,text,version |
| checkpoint.created/updated/deleted | membres | checkpoint ou id |
| collective_difficulty.detected | professeur | concept_key,distinct_students,signal_count,recommendation |
| escalation.created | professeur | escalation_id,question paraphrasée,concept |
| escalation.resolved | étudiant concerné + professeur | escalation_id,question_id |
| question.answered | étudiant concerné | question_id,status |
| breakpoint.updated | étudiant concerné | id,status |
| memory.updated | étudiant concerné | concept_key,status |
| report.ready | professeur | report_id |
| error | client concerné | code,message |
## Capture séparée
WS /ws/sessions/{session_id}/audio : professeur propriétaire uniquement, session live + consentement. Auth puis message {type:"audio.start",format:"pcm_s16le",sample_rate:24000,channels:1}. Frames binaires PCM, ordre conservé ; offset en ms basé sur nombre d'échantillons. Audio.stop texte clôture propre. Reconnexion démarre un nouveau flux avec offset communiqué par serveur ; éviter doublons. Ne jamais retransmettre audio brut aux étudiants via ce canal. Pas de persistance par défaut. Test réel de format et permissions avant démo.
## Sécurité
Filtrer à la publication ET à l'abonnement ; aucune question, PDR ou mémoire individuelle dans le broadcast classe. Fermer sur token expiré ou accès retiré. Un seul worker au MVP ; bus distribué plus tard.

L’accusé de réception du producteur est `{"type":"audio.started","offset_ms":0}`.
Le backend traite des fenêtres PCM de trois secondes, avec un maximum de 32 Kio par frame.
Pour arrêter, envoyer `{"type":"audio.stop"}` et attendre la fermeture normale.
Une correction supprimée utilise `transcript.corrected` avec `deleted:true`, un texte vide
et la version suivante. Les messages de contrôle `ping` et `pong` restent hors de l’enveloppe d’événement.

Pour une même clôture de session, la file métier publie `session.ended` avant
`report.ready`, même si leurs horodatages sont identiques.

Le client web envoie un `ping` après le message d'authentification et attend un
`pong` ou un `ping` serveur avant de synchroniser son état. Il met en mémoire
tampon les événements reçus pendant la lecture REST. À la reconnexion, la
lecture paginée avec `after_seq=-1` réconcilie aussi les corrections et
suppressions de segments plus anciens. Les événements en attente sont ensuite
appliqués en tenant compte de la séquence et de la version des segments.

## Workspace

`WS /ws/workspace` est commun au web et à l’extension. Le premier message
est `auth`, comme pour le canal de session. Le serveur répond
`{"type":"workspace.ready"}` après autorisation. Le client envoie un
`ping` périodique et renouvelle ses lectures REST après chaque reconnexion.

Après une transaction, le serveur compare les versions des données visibles
par l’utilisateur et envoie `{"type":"workspace.changed","scopes":["lectures"]}`
si nécessaire. Le message contient uniquement des noms de périmètre. Les données
sont relues via les routes REST autorisées. Selon les droits, les périmètres
couvrent le profil, l’appartenance, les classes, les cours, les supports
(y compris l’indexation), les inscriptions, les questions, les breakpoints,
la mémoire, les escalades, les rapports et les difficultés agrégées. Les signaux
individuels sous le seuil d’agrégation ne déclenchent pas de mise à jour enseignant.

Le réveil après transaction utilise le même processus FastAPI. Le contrôle
périodique de cinq secondes vérifie aussi le jeton et réconcilie les mises à
jour manquées. Le flux de transcription reste sur le canal de session.
À faire relire par Dev 1 (temps réel) et Dev 2 (autorisations et données).
