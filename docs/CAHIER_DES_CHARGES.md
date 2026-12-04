# Cahier des charges fonctionnel — v0.1
## Objectif
Éviter que l'étudiant perde le fil du cours, favoriser le raisonnement et informer le professeur des incompréhensions. Web responsive et extension Chrome étudiante, deux rôles. Ne remplace pas Meet. Démo : cours fictif de réseaux (VLAN, DNS, DHCP).
## Acteurs
Professeur : créer/modifier/archiver ses classes, gérer supports, inscriptions, lancer/arrêter session et capture, consulter/corriger checkpoints, consulter tendances et rapports, répondre aux escalades.
Étudiant : rejoindre/quitter classe, consulter supports, suivre transcription, poser question, consulter citations et passages, créer/modifier/résoudre/supprimer ses breakpoints, effectuer PDR, gérer son historique et mémoire.
## Exigences
| ID | Fonction | Critère d'acceptation |
|---|---|---|
| F01 | Transcription live | Un segment final horodaté arrive chez deux étudiants autorisés sans double capture ; reconnexion récupère segments manqués. |
| F02 | Hybrid Live RAG | Recherche dans PDF et transcription de la classe, filtre d'accès avant réponse ; ingestion de nouveau segment sans réindexer tout. |
| F03 | Q&A | Réponse contextualisée et citations vérifiables ou état insufficient_sources ; historique privé. |
| F04 | Rewind | Citation sélectionnée ouvre le bon intervalle ou page ; audio seulement si autorisé et disponible. |
| F05 | Collective Intelligence | Questions proches regroupées, nombre d'étudiants distincts, seuil configurable, pas d'identité affichée ni score de compréhension déduit du silence. |
| F06 | Escalation | Question insuffisamment sourcée peut être transmise avec accord ; professeur répond ; réponse validée devient source ; étudiant notifié. |
| F07 | Memory | Historique des preuves et difficultés par étudiant/classe/concept, mise à jour après PDR ou résolution, accès et suppression par étudiant. |
| F08 | PDR | Scénario contextualisé, proposition, défi adaptatif, révision, révélation, transfert et bilan ; révélation immédiate si demandée. |
| F09 | Checkpoints | Détection de changement de concept, titre, intervalle, sources ; professeur peut corriger/supprimer. |
| F10 | Breakpoints | Un clic pendant live crée un marqueur privé à l'instant courant ; liste après cours ; résolution manuelle. |
## Cycle
Avant : créer classe et code, importer PDF (PPTX optionnel), indexer, rejoindre. Pendant : capture micro professeur consentie, session LIVE, WS transcript, checkpoints, Q&A et marques sans interrompre ; PDR volontaire en pause ou après. Après : COMPLETED, historique, rapport collectif et révision.
## Hors périmètre MVP
Pas de remplacement de Meet, bot Meet automatique, surveillance caméra, notation officielle, marketplace ou application mobile native. Pas d'obligation de stocker audio. Pas de preuve d'efficacité PDR en une journée.
## Priorités
P0 : rôles/classes/session, PDF, capture/transcription, RAG Q&A sourcé, checkpoint/breakpoint, PDR VLAN, dashboard étudiant/professeur. P1 : regroupement, escalade, mémoire, rewind, extension et rapport (tous restent dans le périmètre, simplifier avant d'abandonner). P2 : audio replay, autres formats, raffinements. Tester capture dès H0 ; Dev 4 utilise mocks contractuels en attendant.
## Non fonctionnel
Responsive à 360px, navigation clavier, état de connexion, erreurs lisibles, secrets serveur, consentement et rétention configurable. Objectif de démo : diffusion segment final en quelques secondes et Q&A en moins de 10 s si API disponible ; mesurer plutôt que garantir.