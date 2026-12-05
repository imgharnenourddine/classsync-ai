export type PackDomain = "networking";

export type PackTrustLevel = "unverified" | "reviewed" | "curated";

export interface PackManifest {
  id: string;
  domain: PackDomain;
  name: string;
  version: string;
  description: string;
  learnerPromise: string;
  renderer: "diagram-2d" | "flow-sequence";
  trustLevel: PackTrustLevel;
  maintainer: string;
  accentColor: string;
  assetIds: string[];
  reviewNotes: string[];
}

export interface PackValidationResult {
  ok: boolean;
  errors: string[];
}
