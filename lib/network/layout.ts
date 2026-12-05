import type { PackDomain } from "@/lib/packs/types";
import type { DeviceInstance, DeviceType, TopologyState, Vec3 } from "./types";

const DIAGRAM = {
  width: 1400,
  height: 900,
  icon: 148,
};

type Role = "endpoint" | "access" | "core" | "wan" | "service";

function roleOf(type: DeviceType): Role {
  switch (type) {
    case "pc":
    case "laptop":
    case "printer":
    case "ip_phone":
      return "endpoint";
    case "switch_l2":
    case "access_point":
    case "patch_panel":
      return "access";
    case "router":
    case "switch_l3":
    case "firewall":
      return "core";
    case "cloud":
      return "wan";
    case "server":
    case "rack":
      return "service";
    default:
      return "endpoint";
  }
}

function layoutNetworking(topology: TopologyState): TopologyState {
  const buckets: Record<Role, DeviceInstance[]> = {
    endpoint: [],
    access: [],
    core: [],
    wan: [],
    service: [],
  };
  for (const d of topology.devices) buckets[roleOf(d.type)].push(d);

  const positioned = new Map<string, Vec3>();
  const placeColumn = (
    devices: DeviceInstance[],
    x: number,
    top = 160,
    bottom = DIAGRAM.height - 140,
    minGap = 260
  ) => {
    if (devices.length === 0) return;
    if (devices.length === 1) {
      positioned.set(devices[0].id, [x, 0, (top + bottom) / 2]);
      return;
    }
    const needed = minGap * (devices.length - 1);
    const span = Math.max(bottom - top, needed);
    const start = (top + bottom) / 2 - span / 2;
    devices.forEach((d, i) => {
      const t = i / (devices.length - 1);
      positioned.set(d.id, [x, 0, start + span * t]);
    });
  };

  placeColumn(buckets.endpoint, 200);
  placeColumn(buckets.access, 520);
  placeColumn(buckets.core, 840);
  if (buckets.service.length && buckets.wan.length) {
    placeColumn(buckets.service, 1160, 140, 380);
    placeColumn(buckets.wan, 1160, 520, 760);
  } else {
    placeColumn([...buckets.service, ...buckets.wan], 1160, 180, 720);
  }

  let fallbackI = 0;
  for (const d of topology.devices) {
    if (!positioned.has(d.id)) {
      positioned.set(d.id, [240 + fallbackI * 280, 0, 420]);
      fallbackI += 1;
    }
  }

  return {
    ...topology,
    devices: topology.devices.map((d) => ({
      ...d,
      position: positioned.get(d.id) || d.position,
    })),
  };
}

export function autoLayout(
  topology: TopologyState,
  domain: PackDomain = "networking"
): TopologyState {
  void domain;
  if (topology.devices.length === 0) return topology;
  return layoutNetworking(topology);
}

export function contentBounds(topology: TopologyState, pad = 160) {
  if (topology.devices.length === 0) {
    return { minX: 0, minY: 0, width: DIAGRAM.width, height: DIAGRAM.height };
  }
  const xs = topology.devices.map((d) => d.position[0]);
  const ys = topology.devices.map((d) => d.position[2]);
  const half = DIAGRAM.icon / 2 + 56;
  const titlePad = 90;
  const minX = Math.min(...xs) - half - pad;
  const maxX = Math.max(...xs) + half + pad;
  const minY = Math.min(...ys) - half - pad;
  const maxY = Math.max(...ys) + half + titlePad + pad;
  return {
    minX,
    minY,
    width: Math.max(maxX - minX, 720),
    height: Math.max(maxY - minY, 520),
  };
}

export const DIAGRAM_ICON_SIZE = DIAGRAM.icon;
