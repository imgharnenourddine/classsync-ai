/** Strip legacy action blocks so they never leak into chat markdown. */
export function stripScenarioActions(text: string | undefined): string {
  if (!text) return "";
  return text
    .replace(/\[SCENARIO_ACTION\][\s\S]*?\[\/SCENARIO_ACTION\]/g, "")
    .replace(/\[NETWORK_ACTION\][\s\S]*?\[\/NETWORK_ACTION\]/g, "")
    .replace(/\[3D_OBJECT\][\s\S]*?\[\/3D_OBJECT\]/g, "")
    .replace(/\n{2,}/g, "\n")
    .trim();
}
