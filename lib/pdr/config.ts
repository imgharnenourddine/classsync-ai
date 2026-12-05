/** Defaults from PDR-Skill-Lab CONFIG.md — learner can override in chat. */
export const PDR_CONFIG = {
  mode: "exploratory" as "targeted" | "exploratory" | "audit" | "article",
  learner_level: "beginner" as "beginner" | "intermediate" | "advanced",
  session_minutes: 20,
  difficulty: "adaptive",
  max_meaningful_challenges: 3,
  primary_questions_per_turn: 1,
  hint_style: "graduated",
  reveal_policy: "conceptual_sufficiency_or_user_request_or_timebox",
  transfer_test: true,
  debrief: true,
  article_mode: "on_request",
  evidence_standard: "distinguish_verified_reasoned_unverified",
  language: "follow_learner",
  tone: "curious_clear_non_patronizing",
  high_stakes_policy: "educational_and_safety_first",
};

export const PDR_CONTROLS = [
  "/start",
  "/hint",
  "/reveal",
  "/easier",
  "/harder",
  "/skip",
  "/state",
  "/debrief",
  "/article",
  "/audit",
  "/sources",
] as const;
