import type { DeviceInstance } from "../types";
import type { ScenarioPacket } from "./types";

export function resolvePacketPath(
  devices: DeviceInstance[],
  packet: ScenarioPacket
): { x: number; y: number }[] {
  const ids = [
    packet.fromDeviceId,
    ...(packet.via || []),
    packet.toDeviceId,
  ];
  const points: { x: number; y: number }[] = [];
  for (const id of ids) {
    const d = devices.find((dev) => dev.id === id);
    if (d) points.push({ x: d.position[0], y: d.position[2] });
  }
  return points;
}

/** Interpolate along a polyline; t in [0,1]. */
export function pointAlongPath(
  points: { x: number; y: number }[],
  t: number
): { x: number; y: number } {
  if (points.length === 0) return { x: 0, y: 0 };
  if (points.length === 1) return points[0];
  const clamped = Math.max(0, Math.min(1, t));
  const segCount = points.length - 1;
  const scaled = clamped * segCount;
  const i = Math.min(segCount - 1, Math.floor(scaled));
  const local = scaled - i;
  const a = points[i];
  const b = points[i + 1];
  return {
    x: a.x + (b.x - a.x) * local,
    y: a.y + (b.y - a.y) * local,
  };
}

export const PROTOCOL_COLOR: Record<string, string> = {
  DNS: "#38BDF8",
  TCP: "#4ADE80",
  TLS: "#2DD4BF",
  HTTP: "#FACC15",
  UDP: "#A78BFA",
  ICMP: "#FB923C",
  ARP: "#F472B6",
  OTHER: "#94A3B8",
};
