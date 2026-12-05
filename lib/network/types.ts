export type DeviceType =
  | "router"
  | "switch_l2"
  | "switch_l3"
  | "pc"
  | "laptop"
  | "server"
  | "firewall"
  | "access_point"
  | "rack"
  | "printer"
  | "cloud"
  | "patch_panel"
  | "ip_phone";

export type Vec3 = [number, number, number];

export interface PortDefinition {
  id: string;
  /** Local offset from device center (world units). */
  anchor: Vec3;
  media?: "ethernet" | "serial" | "wireless";
}

export interface DeviceCatalogEntry {
  id: string;
  type: DeviceType;
  label: string;
  asset: string;
  /** Plane size [width, height] in world units. */
  size: [number, number];
  ports: PortDefinition[];
  capabilities: string[];
}

export interface DeviceInstance {
  id: string;
  assetId: string;
  type: DeviceType;
  label: string;
  position: Vec3;
  /** Optional hostname / display name override. */
  hostname?: string;
  config?: DeviceConfig;
}

export interface DeviceConfig {
  interfaces?: Record<
    string,
    {
      ip?: string;
      subnetMask?: string;
      vlan?: number;
      status?: "up" | "down";
    }
  >;
  vlans?: number[];
  notes?: string;
}

export type LinkStatus = "up" | "down" | "error";

export interface LinkInstance {
  id: string;
  fromDeviceId: string;
  fromPortId: string;
  toDeviceId: string;
  toPortId: string;
  media?: "ethernet" | "serial" | "wireless";
  status: LinkStatus;
  vlan?: number;
}

export interface TopologyState {
  devices: DeviceInstance[];
  links: LinkInstance[];
}

export type NetworkAction =
  | {
      action: "add_device";
      assetId: string;
      position?: Vec3;
      label?: string;
      hostname?: string;
      deviceId?: string;
    }
  | {
      action: "move_device";
      deviceId: string;
      position: Vec3;
    }
  | {
      action: "remove_device";
      deviceId: string;
    }
  | {
      action: "rename_device";
      deviceId: string;
      label?: string;
      hostname?: string;
    }
  | {
      action: "connect_ports";
      fromDeviceId: string;
      fromPortId: string;
      toDeviceId: string;
      toPortId: string;
      media?: "ethernet" | "serial" | "wireless";
      vlan?: number;
      linkId?: string;
    }
  | {
      action: "disconnect";
      linkId: string;
    }
  | {
      action: "set_link_status";
      linkId: string;
      status: LinkStatus;
    }
  | {
      action: "set_vlan";
      deviceId: string;
      portId: string;
      vlan: number;
    }
  | {
      action: "configure_interface";
      deviceId: string;
      portId: string;
      ip?: string;
      subnetMask?: string;
      vlan?: number;
      status?: "up" | "down";
    }
  | {
      action: "clear_topology";
    };

export interface ActionResult {
  ok: boolean;
  error?: string;
  topology: TopologyState;
  applied?: NetworkAction;
}
