# Modèle relationnel proposé
UUID PK par défaut, created_at/updated_at UTC, FK explicites, index sur FK. Dev 2 propriétaire des migrations ; Dev 1/3 soumettent modèles. Soft delete/archivage pour classe/session si dépendances ; purge réelle des données personnelles sur demande selon politique. Ne pas exposer password_hash.
| Table | Colonnes essentielles / contraintes |
|---|---|
| users | id,email UNIQUE,password_hash,display_name,role teacher/student |
| classrooms | id,teacher_id FK users,name,description,join_code UNIQUE,archived_at |
| enrollments | id,class_id,student_id,status; UNIQUE(class_id,student_id) |
| lecture_sessions | id,class_id,title,status draft/live/completed,started_at,ended_at,consent_recorded_at,audio_retained=false; une live par classe pour MVP |
| resources | id,class_id,title,filename,mime_type,storage_key,status pending/indexing/ready/failed,version |
| transcript_chunks | id,session_id,seq,start_ms,end_ms,text,language,version; UNIQUE(session_id,seq), end_ms>=start_ms |
| checkpoints | id,session_id,concept,summary,start_ms,end_ms,status draft/final,generated_by,source_chunk_ids (relation ou JSON validé) |
| source_chunks | id,class_id,session_id nullable,resource_id nullable,transcript_id nullable,validated_answer_id nullable,source_type,text,page nullable,start_ms nullable,end_ms nullable,embedding vector(1536),version; une source d'origine cohérente |
| breakpoints | id,student_id,session_id,checkpoint_id nullable,timestamp_ms,note,reason,status pending/resolved |
| questions | id,student_id,session_id,text,concept,status pending/answered/insufficient_sources/escalated,client_request_id; unique par étudiant+request |
| answers | id,question_id,author_type ai/teacher,text,grounding_status,citations JSON (IDs validés),validated_at nullable |
| escalations | id,question_id UNIQUE,status pending/resolved/cancelled,consented_at,teacher_answer_id nullable |
| concept_signals | id,class_id,session_id,student_id,concept_key,kind question/breakpoint/pdr,evidence_id; unique(kind,evidence_id,concept_key) |
| learning_memory | id,student_id,class_id,concept_key,status unknown/practicing/needs_review/demonstrated,evidence_count,last_seen; UNIQUE(student_id,class_id,concept_key) |
| learning_evidence | id,memory_id,source_type,source_id,outcome,summary; unique(memory_id,source_type,source_id) |
| pdr_sessions | id,student_id,session_id,concept,checkpoint_id nullable,phase,status active/completed/cancelled,challenge_count,objective,time_budget_seconds,state JSON,version |
| pdr_interactions | id,pdr_session_id,turn_index,role,content,phase,assessment JSON nullable; UNIQUE(pdr_session_id,turn_index) |
| session_reports | id,session_id UNIQUE,status,aggregate_json,generated_at |
## Cardinalités
Teacher 1:N classrooms ; classroom 1:N sessions/resources ; students N:M classrooms via enrollments ; session 1:N transcript/checkpoints/questions/breakpoints/PDR ; question 1:N answers et 0:1 escalation ; memory 1:N evidence ; PDR 1:N interactions. Les IDs de sources doivent appartenir à la même classe.
## Cycle de vie
Session draft -> live -> completed (start/stop idempotents). Ressource pending -> indexing -> ready/failed (retry). Escalade pending -> resolved/cancelled. PDR active -> completed/cancelled. Aucun PATCH arbitraire de rôle, owner, score, état ou timestamp serveur. Corrections de transcription/support entraînent réindexation et invalidation des anciennes citations ; suppression source retire ses vecteurs. Vecteurs 1536 seulement si modèle/dimension concordent.