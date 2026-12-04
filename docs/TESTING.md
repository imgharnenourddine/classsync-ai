# Tests et critères de recette
Dev 1 : ingestion PDF et segments, dédup seq, filtre class_id, citations existantes, manque de sources, rewind intervalle, checkpoint concept stable, reconnexion.
Dev 2 : auth, CRUD et états, code classe, isolation entre classes, breakpoint privé, agrégats étudiants distincts, consentement escalade, réponse validée indexée, mémoire idempotente, rapport.
Dev 3 : scénarios VLAN/DNS/DHCP, non-révélation prématurée, défi lié à réponse réelle, alternatives valides, hint gradué, /reveal immédiat, transfert, version concurrente, arrêt après 1–3 défis.
Dev 4 : navigation mobile 360px, web/extension mêmes API, états chargement/vide/erreur, reprise WS, pas de secret navigateur, bouton breakpoint, citations cliquables, PDR contrôles, capture consentie et arrêt.
Intégration : 1 prof + 3 étudiants fictifs, 2 classes pour tests négatifs. Prof A ne voit pas classe B ; étudiant A ne lit pas mémoire de B ; membre non-prof ne démarre pas session ; WS refuse non membre. Test d'échec OpenAI et reconnexion. Mesurer délai segment final et réponse, ne pas inventer mesures.
PDR expérimental : comparer plus tard à explication directe et tutorat questionné avec tâches équivalentes, mesure transfert et rétention, consentement ; aucun résultat scientifique revendiqué.
Definition of done : tests passent, parcours de démo intégré, docs cohérentes, secrets absents.