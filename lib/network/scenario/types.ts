export type ScenarioProtocol =
  | "DNS"
  | "TCP"
  | "TLS"
  | "HTTP"
  | "UDP"
  | "ICMP"
  | "ARP"
  | "OTHER";

export interface ScenarioPacket {
  label: string;
  fromDeviceId: string;
  toDeviceId: string;
  protocol: ScenarioProtocol;
  /** Optional path via intermediate device ids (excluding from/to). */
  via?: string[];
}

export interface ScenarioStep {
  id: string;
  title: string;
  narration: string;
  osiLayer: 1 | 2 | 3 | 4 | 5 | 6 | 7;
  durationMs: number;
  packet?: ScenarioPacket;
  highlightDeviceIds?: string[];
  highlightLinkEndpoints?: [string, string][];
  fields?: Record<string, string>;
}
