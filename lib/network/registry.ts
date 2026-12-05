import type { DeviceCatalogEntry } from "./types";

/**
 * Central catalog of illustrated network devices.
 * The AI may only reference these `id` values — never invent asset paths.
 */
export const DEVICE_REGISTRY: DeviceCatalogEntry[] = [
  {
    id: "cisco_router",
    type: "router",
    label: "Router",
    asset: "/assets/network/router.png",
    size: [1.8, 1.8],
    ports: [
      { id: "GigabitEthernet0/0", anchor: [-0.55, -0.45, 0.02], media: "ethernet" },
      { id: "GigabitEthernet0/1", anchor: [0, -0.55, 0.02], media: "ethernet" },
      { id: "GigabitEthernet0/2", anchor: [0.55, -0.45, 0.02], media: "ethernet" },
    ],
    capabilities: ["routing", "l3", "nat"],
  },
  {
    id: "switch_l2",
    type: "switch_l2",
    label: "Layer 2 Switch",
    asset: "/assets/network/switch-l2.png",
    size: [2.0, 2.0],
    ports: [
      { id: "FastEthernet0/1", anchor: [-0.7, -0.4, 0.02], media: "ethernet" },
      { id: "FastEthernet0/2", anchor: [-0.35, -0.5, 0.02], media: "ethernet" },
      { id: "FastEthernet0/3", anchor: [0, -0.55, 0.02], media: "ethernet" },
      { id: "FastEthernet0/4", anchor: [0.35, -0.5, 0.02], media: "ethernet" },
      { id: "FastEthernet0/5", anchor: [0.7, -0.4, 0.02], media: "ethernet" },
    ],
    capabilities: ["switching", "vlan", "l2"],
  },
  {
    id: "switch_l3",
    type: "switch_l3",
    label: "Layer 3 Switch",
    asset: "/assets/network/switch-l3.png",
    size: [2.0, 2.0],
    ports: [
      { id: "GigabitEthernet1/0/1", anchor: [-0.7, -0.4, 0.02], media: "ethernet" },
      { id: "GigabitEthernet1/0/2", anchor: [-0.35, -0.5, 0.02], media: "ethernet" },
      { id: "GigabitEthernet1/0/3", anchor: [0, -0.55, 0.02], media: "ethernet" },
      { id: "GigabitEthernet1/0/4", anchor: [0.35, -0.5, 0.02], media: "ethernet" },
      { id: "GigabitEthernet1/0/5", anchor: [0.7, -0.4, 0.02], media: "ethernet" },
    ],
    capabilities: ["switching", "routing", "vlan", "l3"],
  },
  {
    id: "pc",
    type: "pc",
    label: "PC",
    asset: "/assets/network/pc.png",
    size: [1.5, 1.5],
    ports: [{ id: "FastEthernet0", anchor: [0, -0.6, 0.02], media: "ethernet" }],
    capabilities: ["endpoint", "dhcp_client"],
  },
  {
    id: "laptop",
    type: "laptop",
    label: "Laptop",
    asset: "/assets/network/laptop.png",
    size: [1.6, 1.6],
    ports: [
      { id: "FastEthernet0", anchor: [0, -0.55, 0.02], media: "ethernet" },
      { id: "Wireless0", anchor: [0, 0.4, 0.02], media: "wireless" },
    ],
    capabilities: ["endpoint", "wireless", "dhcp_client"],
  },
  {
    id: "server",
    type: "server",
    label: "Server Rack",
    asset: "/assets/network/server.png",
    size: [1.5, 2.1],
    ports: [
      { id: "FastEthernet0", anchor: [-0.2, -0.7, 0.02], media: "ethernet" },
      { id: "FastEthernet1", anchor: [0.2, -0.7, 0.02], media: "ethernet" },
    ],
    capabilities: ["endpoint", "server", "rack"],
  },
  {
    id: "rack",
    type: "rack",
    label: "Network Rack",
    asset: "/assets/network/rack.png",
    size: [1.6, 2.2],
    ports: [
      { id: "uplink0", anchor: [0, -0.7, 0.02], media: "ethernet" },
      { id: "uplink1", anchor: [0.25, -0.7, 0.02], media: "ethernet" },
    ],
    capabilities: ["housing", "server", "rack"],
  },
  {
    id: "firewall",
    type: "firewall",
    label: "Firewall",
    asset: "/assets/network/firewall.png",
    size: [1.6, 1.8],
    ports: [
      { id: "outside", anchor: [-0.45, -0.35, 0.02], media: "ethernet" },
      { id: "inside", anchor: [0.45, -0.35, 0.02], media: "ethernet" },
      { id: "dmz", anchor: [0, -0.55, 0.02], media: "ethernet" },
    ],
    capabilities: ["firewall", "nat", "l3"],
  },
  {
    id: "access_point",
    type: "access_point",
    label: "Wireless Access Point",
    asset: "/assets/network/access-point.png",
    size: [1.5, 1.6],
    ports: [
      { id: "GigabitEthernet0", anchor: [0, -0.55, 0.02], media: "ethernet" },
      { id: "Radio0", anchor: [0, 0.45, 0.02], media: "wireless" },
    ],
    capabilities: ["wireless", "bridge"],
  },
  {
    id: "printer",
    type: "printer",
    label: "Printer",
    asset: "/assets/network/printer.png",
    size: [1.5, 1.5],
    ports: [{ id: "FastEthernet0", anchor: [0, -0.55, 0.02], media: "ethernet" }],
    capabilities: ["endpoint"],
  },
  {
    id: "cloud",
    type: "cloud",
    label: "Internet / Cloud",
    asset: "/assets/network/cloud.png",
    size: [2.2, 2.0],
    ports: [
      { id: "link0", anchor: [-0.6, -0.2, 0.02], media: "ethernet" },
      { id: "link1", anchor: [0.6, -0.2, 0.02], media: "ethernet" },
      { id: "link2", anchor: [0, -0.55, 0.02], media: "ethernet" },
    ],
    capabilities: ["wan", "internet", "cloud"],
  },
  {
    id: "patch_panel",
    type: "patch_panel",
    label: "Patch Panel",
    asset: "/assets/network/patch-panel.png",
    size: [2.2, 1.2],
    ports: [
      { id: "Port1", anchor: [-0.7, -0.2, 0.02], media: "ethernet" },
      { id: "Port2", anchor: [-0.35, -0.2, 0.02], media: "ethernet" },
      { id: "Port3", anchor: [0, -0.2, 0.02], media: "ethernet" },
      { id: "Port4", anchor: [0.35, -0.2, 0.02], media: "ethernet" },
      { id: "Port5", anchor: [0.7, -0.2, 0.02], media: "ethernet" },
    ],
    capabilities: ["patch", "l1"],
  },
  {
    id: "ip_phone",
    type: "ip_phone",
    label: "IP Phone",
    asset: "/assets/network/ip-phone.png",
    size: [1.5, 1.5],
    ports: [{ id: "FastEthernet0", anchor: [0, -0.55, 0.02], media: "ethernet" }],
    capabilities: ["endpoint", "voip"],
  },
];

/** Shared connection textures used by the diagram renderer. */
export const LINK_ASSETS = {
  copper: "/assets/network/cable-copper.png",
} as const;

export const REGISTRY_BY_ID: Record<string, DeviceCatalogEntry> =
  Object.fromEntries(DEVICE_REGISTRY.map((d) => [d.id, d]));

export function getDeviceAsset(assetId: string): DeviceCatalogEntry | undefined {
  return REGISTRY_BY_ID[assetId];
}

export function listAssetIds(): string[] {
  return DEVICE_REGISTRY.map((d) => d.id);
}

/** Compact catalogue text injected into the system prompt. */
export function registryPromptCatalogue(): string {
  return DEVICE_REGISTRY.map((d) => {
    const ports = d.ports.map((p) => p.id).join(", ") || "(none)";
    return `- id="${d.id}" type=${d.type} label="${d.label}" ports=[${ports}] capabilities=[${d.capabilities.join(", ")}]`;
  }).join("\n");
}
