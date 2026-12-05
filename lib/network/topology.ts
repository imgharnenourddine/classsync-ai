import { v4 as uuidv4 } from "uuid";
import { getDeviceAsset } from "./registry";
import type {
  ActionResult,
  DeviceInstance,
  LinkInstance,
  NetworkAction,
  TopologyState,
  Vec3,
} from "./types";
import { validateAction } from "./validate";

export function emptyTopology(): TopologyState {
  return { devices: [], links: [] };
}

export function findDevice(
  topology: TopologyState,
  deviceId: string
): DeviceInstance | undefined {
  return topology.devices.find((d) => d.id === deviceId);
}

export function findLink(
  topology: TopologyState,
  linkId: string
): LinkInstance | undefined {
  return topology.links.find((l) => l.id === linkId);
}

export function isPortOccupied(
  topology: TopologyState,
  deviceId: string,
  portId: string,
  exceptLinkId?: string
): boolean {
  return topology.links.some(
    (l) =>
      l.id !== exceptLinkId &&
      ((l.fromDeviceId === deviceId && l.fromPortId === portId) ||
        (l.toDeviceId === deviceId && l.toPortId === portId))
  );
}

/** Default diagram placements — keep icons + titles from stacking. */
function nextOpenSlot(topology: TopologyState): Vec3 {
  const n = topology.devices.length;
  const cols = 3;
  const col = n % cols;
  const row = Math.floor(n / cols);
  const xGap = 320;
  const yGap = 260;
  return [180 + col * xGap, 0, 160 + row * yGap];
}

export function applyAction(
  topology: TopologyState,
  action: NetworkAction
): ActionResult {
  const validation = validateAction(topology, action);
  if (!validation.ok) {
    return { ok: false, error: validation.error, topology };
  }

  switch (action.action) {
    case "add_device": {
      const asset = getDeviceAsset(action.assetId)!;
      const title =
        (action.hostname && action.hostname.trim()) ||
        (action.label && action.label.trim()) ||
        asset.label;
      const device: DeviceInstance = {
        id: action.deviceId || uuidv4(),
        assetId: asset.id,
        type: asset.type,
        label: action.label?.trim() || asset.label,
        hostname: title,
        position: action.position || nextOpenSlot(topology),
        config: {},
      };
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          devices: [...topology.devices, device],
        },
      };
    }

    case "move_device": {
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          devices: topology.devices.map((d) =>
            d.id === action.deviceId
              ? { ...d, position: action.position }
              : d
          ),
        },
      };
    }

    case "remove_device": {
      return {
        ok: true,
        applied: action,
        topology: {
          devices: topology.devices.filter((d) => d.id !== action.deviceId),
          links: topology.links.filter(
            (l) =>
              l.fromDeviceId !== action.deviceId &&
              l.toDeviceId !== action.deviceId
          ),
        },
      };
    }

    case "rename_device": {
      const title =
        (action.hostname && action.hostname.trim()) ||
        (action.label && action.label.trim());
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          devices: topology.devices.map((d) =>
            d.id === action.deviceId
              ? {
                  ...d,
                  label: action.label?.trim() || d.label,
                  hostname: title || d.hostname || d.label,
                }
              : d
          ),
        },
      };
    }

    case "connect_ports": {
      const link: LinkInstance = {
        id: action.linkId || uuidv4(),
        fromDeviceId: action.fromDeviceId,
        fromPortId: action.fromPortId,
        toDeviceId: action.toDeviceId,
        toPortId: action.toPortId,
        media: action.media || "ethernet",
        status: "up",
        vlan: action.vlan,
      };
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          links: [...topology.links, link],
        },
      };
    }

    case "disconnect": {
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          links: topology.links.filter((l) => l.id !== action.linkId),
        },
      };
    }

    case "set_link_status": {
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          links: topology.links.map((l) =>
            l.id === action.linkId ? { ...l, status: action.status } : l
          ),
        },
      };
    }

    case "set_vlan": {
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          devices: topology.devices.map((d) => {
            if (d.id !== action.deviceId) return d;
            const interfaces = { ...(d.config?.interfaces || {}) };
            interfaces[action.portId] = {
              ...interfaces[action.portId],
              vlan: action.vlan,
            };
            return {
              ...d,
              config: { ...d.config, interfaces },
            };
          }),
          links: topology.links.map((l) => {
            const touches =
              (l.fromDeviceId === action.deviceId &&
                l.fromPortId === action.portId) ||
              (l.toDeviceId === action.deviceId &&
                l.toPortId === action.portId);
            return touches ? { ...l, vlan: action.vlan } : l;
          }),
        },
      };
    }

    case "configure_interface": {
      return {
        ok: true,
        applied: action,
        topology: {
          ...topology,
          devices: topology.devices.map((d) => {
            if (d.id !== action.deviceId) return d;
            const interfaces = { ...(d.config?.interfaces || {}) };
            interfaces[action.portId] = {
              ...interfaces[action.portId],
              ...(action.ip !== undefined ? { ip: action.ip } : {}),
              ...(action.subnetMask !== undefined
                ? { subnetMask: action.subnetMask }
                : {}),
              ...(action.vlan !== undefined ? { vlan: action.vlan } : {}),
              ...(action.status !== undefined ? { status: action.status } : {}),
            };
            return {
              ...d,
              config: { ...d.config, interfaces },
            };
          }),
        },
      };
    }

    case "clear_topology": {
      return {
        ok: true,
        applied: action,
        topology: emptyTopology(),
      };
    }

    default: {
      const _exhaustive: never = action;
      return {
        ok: false,
        error: `Unknown action: ${JSON.stringify(_exhaustive)}`,
        topology,
      };
    }
  }
}

export function applyActions(
  topology: TopologyState,
  actions: NetworkAction[]
): { topology: TopologyState; results: ActionResult[] } {
  let current = topology;
  const results: ActionResult[] = [];
  for (const action of actions) {
    const result = applyAction(current, action);
    results.push(result);
    if (result.ok) current = result.topology;
  }
  return { topology: current, results };
}

/** Resolve a device by id, hostname, or label (case-insensitive). */
export function resolveDeviceRef(
  topology: TopologyState,
  ref: string
): DeviceInstance | undefined {
  const key = ref.trim().toLowerCase();
  return topology.devices.find(
    (d) =>
      d.id.toLowerCase() === key ||
      d.hostname?.toLowerCase() === key ||
      d.label.toLowerCase() === key
  );
}
