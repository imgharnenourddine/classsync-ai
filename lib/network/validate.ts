import { getDeviceAsset } from "./registry";
import { findDevice, findLink, isPortOccupied } from "./topology";
import type { NetworkAction, TopologyState, Vec3 } from "./types";

const ACTIONS = new Set([
  "add_device",
  "move_device",
  "remove_device",
  "rename_device",
  "connect_ports",
  "disconnect",
  "set_link_status",
  "set_vlan",
  "configure_interface",
  "clear_topology",
]);

function isVec3(v: unknown): v is Vec3 {
  return (
    Array.isArray(v) &&
    v.length === 3 &&
    v.every((n) => typeof n === "number" && Number.isFinite(n))
  );
}

export function parseNetworkAction(raw: unknown): {
  ok: boolean;
  action?: NetworkAction;
  error?: string;
} {
  if (!raw || typeof raw !== "object") {
    return { ok: false, error: "Action must be an object" };
  }
  const obj = raw as Record<string, unknown>;
  if (typeof obj.action !== "string" || !ACTIONS.has(obj.action)) {
    return {
      ok: false,
      error: `Unsupported action "${String(obj.action)}". Allowed: ${[...ACTIONS].join(", ")}`,
    };
  }

  // Structural checks only — semantic checks happen in validateAction.
  switch (obj.action) {
    case "add_device": {
      if (typeof obj.assetId !== "string") {
        return { ok: false, error: "add_device requires assetId" };
      }
      if (obj.position !== undefined && !isVec3(obj.position)) {
        return { ok: false, error: "position must be [x,y,z] numbers" };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "move_device": {
      if (typeof obj.deviceId !== "string" || !isVec3(obj.position)) {
        return {
          ok: false,
          error: "move_device requires deviceId and position [x,y,z]",
        };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "remove_device":
    case "rename_device": {
      if (typeof obj.deviceId !== "string") {
        return { ok: false, error: `${obj.action} requires deviceId` };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "connect_ports": {
      const required = [
        "fromDeviceId",
        "fromPortId",
        "toDeviceId",
        "toPortId",
      ] as const;
      for (const key of required) {
        if (typeof obj[key] !== "string") {
          return { ok: false, error: `connect_ports requires ${key}` };
        }
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "disconnect":
    case "set_link_status": {
      if (typeof obj.linkId !== "string") {
        return { ok: false, error: `${obj.action} requires linkId` };
      }
      if (
        obj.action === "set_link_status" &&
        !["up", "down", "error"].includes(String(obj.status))
      ) {
        return {
          ok: false,
          error: 'set_link_status status must be "up"|"down"|"error"',
        };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "set_vlan": {
      if (
        typeof obj.deviceId !== "string" ||
        typeof obj.portId !== "string" ||
        typeof obj.vlan !== "number"
      ) {
        return {
          ok: false,
          error: "set_vlan requires deviceId, portId, and numeric vlan",
        };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "configure_interface": {
      if (typeof obj.deviceId !== "string" || typeof obj.portId !== "string") {
        return {
          ok: false,
          error: "configure_interface requires deviceId and portId",
        };
      }
      return { ok: true, action: obj as NetworkAction };
    }
    case "clear_topology":
      return { ok: true, action: { action: "clear_topology" } };
    default:
      return { ok: false, error: "Unknown action" };
  }
}

export function validateAction(
  topology: TopologyState,
  action: NetworkAction
): { ok: boolean; error?: string } {
  switch (action.action) {
    case "add_device": {
      const asset = getDeviceAsset(action.assetId);
      if (!asset) {
        return {
          ok: false,
          error: `Unknown assetId "${action.assetId}". Use only registry ids.`,
        };
      }
      if (action.deviceId && findDevice(topology, action.deviceId)) {
        return { ok: false, error: `deviceId "${action.deviceId}" already exists` };
      }
      if (action.position && !isVec3(action.position)) {
        return { ok: false, error: "Invalid position" };
      }
      return { ok: true };
    }

    case "move_device":
    case "remove_device":
    case "rename_device": {
      if (!findDevice(topology, action.deviceId)) {
        return { ok: false, error: `Device "${action.deviceId}" not found` };
      }
      return { ok: true };
    }

    case "connect_ports": {
      const from = findDevice(topology, action.fromDeviceId);
      const to = findDevice(topology, action.toDeviceId);
      if (!from) {
        return { ok: false, error: `fromDeviceId "${action.fromDeviceId}" not found` };
      }
      if (!to) {
        return { ok: false, error: `toDeviceId "${action.toDeviceId}" not found` };
      }
      if (action.fromDeviceId === action.toDeviceId) {
        return { ok: false, error: "Cannot connect a device to itself" };
      }
      const fromAsset = getDeviceAsset(from.assetId);
      const toAsset = getDeviceAsset(to.assetId);
      if (!fromAsset?.ports.some((p) => p.id === action.fromPortId)) {
        return {
          ok: false,
          error: `Port "${action.fromPortId}" not on asset "${from.assetId}"`,
        };
      }
      if (!toAsset?.ports.some((p) => p.id === action.toPortId)) {
        return {
          ok: false,
          error: `Port "${action.toPortId}" not on asset "${to.assetId}"`,
        };
      }
      if (isPortOccupied(topology, action.fromDeviceId, action.fromPortId)) {
        return {
          ok: false,
          error: `Port ${action.fromDeviceId}/${action.fromPortId} already connected`,
        };
      }
      if (isPortOccupied(topology, action.toDeviceId, action.toPortId)) {
        return {
          ok: false,
          error: `Port ${action.toDeviceId}/${action.toPortId} already connected`,
        };
      }
      return { ok: true };
    }

    case "disconnect":
    case "set_link_status": {
      if (!findLink(topology, action.linkId)) {
        return { ok: false, error: `Link "${action.linkId}" not found` };
      }
      return { ok: true };
    }

    case "set_vlan":
    case "configure_interface": {
      const device = findDevice(topology, action.deviceId);
      if (!device) {
        return { ok: false, error: `Device "${action.deviceId}" not found` };
      }
      const asset = getDeviceAsset(device.assetId);
      if (!asset?.ports.some((p) => p.id === action.portId)) {
        return {
          ok: false,
          error: `Port "${action.portId}" not on asset "${device.assetId}"`,
        };
      }
      if (action.action === "set_vlan" && (action.vlan < 1 || action.vlan > 4094)) {
        return { ok: false, error: "VLAN must be 1–4094" };
      }
      return { ok: true };
    }

    case "clear_topology":
      return { ok: true };

    default:
      return { ok: false, error: "Unknown action" };
  }
}
