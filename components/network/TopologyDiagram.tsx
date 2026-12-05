"use client";

import { contentBounds, DIAGRAM_ICON_SIZE } from "@/lib/network/layout";
import { LINK_ASSETS, getDeviceAsset } from "@/lib/network/registry";
import {
  pointAlongPath,
  PROTOCOL_COLOR,
  resolvePacketPath,
} from "@/lib/network/scenario/path";
import type { ScenarioStep } from "@/lib/network/scenario/types";
import type { DeviceInstance, LinkInstance, TopologyState } from "@/lib/network/types";
import { useMemo, useRef, useState } from "react";

interface TopologyDiagramProps {
  topology: TopologyState;
  selectedDeviceId?: string | null;
  onSelectDevice?: (deviceId: string | null) => void;
  onMoveDevice?: (deviceId: string, position: [number, number, number]) => void;
  activeStep?: ScenarioStep | null;
  packetProgress?: number;
}

function primaryIp(device: DeviceInstance): string | undefined {
  return Object.values(device.config?.interfaces || {}).find((i) => i.ip)?.ip;
}

function linkColor(link: LinkInstance): string {
  if (link.status === "down") return "#64748B";
  if (link.status === "error") return "#F87171";
  if (link.vlan != null) {
    const palette = ["#38BDF8", "#A78BFA", "#F472B6", "#FBBF24", "#34D399"];
    return palette[link.vlan % palette.length];
  }
  return "#38BDF8";
}

function isHighlighted(
  deviceId: string,
  step?: ScenarioStep | null
): boolean {
  return !!step?.highlightDeviceIds?.includes(deviceId);
}

/** Sample a quadratic bezier so we can stamp a tileable cable segment along it. */
function sampleQuad(
  x1: number,
  y1: number,
  cx: number,
  cy: number,
  x2: number,
  y2: number,
  segments = 18
): { x: number; y: number }[] {
  const pts: { x: number; y: number }[] = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const u = 1 - t;
    pts.push({
      x: u * u * x1 + 2 * u * t * cx + t * t * x2,
      y: u * u * y1 + 2 * u * t * cy + t * t * y2,
    });
  }
  return pts;
}

function CablePath({
  x1,
  y1,
  x2,
  y2,
  color,
  down,
}: {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  color: string;
  down: boolean;
}) {
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2 - 24;
  const path = `M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`;
  const samples = sampleQuad(x1, y1, mx, my, x2, y2, 20);
  const tiles: {
    x: number;
    y: number;
    angle: number;
    length: number;
  }[] = [];

  for (let i = 0; i < samples.length - 1; i++) {
    const a = samples[i];
    const b = samples[i + 1];
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const length = Math.hypot(dx, dy);
    if (length < 0.5) continue;
    tiles.push({
      x: (a.x + b.x) / 2,
      y: (a.y + b.y) / 2,
      angle: (Math.atan2(dy, dx) * 180) / Math.PI,
      length: length + 1.5,
    });
  }

  return (
    <g opacity={down ? 0.35 : 1}>
      {tiles.map((tile, i) => (
        <image
          key={i}
          href={LINK_ASSETS.copper}
          x={-tile.length / 2}
          y={-7}
          width={tile.length}
          height={14}
          preserveAspectRatio="none"
          transform={`translate(${tile.x} ${tile.y}) rotate(${tile.angle})`}
          opacity={down ? 0.55 : 0.95}
        />
      ))}
      <path
        d={path}
        fill="none"
        stroke={color}
        strokeWidth={2.2}
        strokeOpacity={down ? 0.45 : 0.75}
        strokeDasharray={down ? "8 10" : undefined}
        markerStart="url(#arrow)"
        markerEnd="url(#arrow)"
      />
    </g>
  );
}

export function TopologyDiagram({
  topology,
  selectedDeviceId = null,
  onSelectDevice,
  onMoveDevice,
  activeStep = null,
  packetProgress = 0,
}: TopologyDiagramProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const dragRef = useRef<{
    id: string;
    ox: number;
    oy: number;
    px: number;
    py: number;
  } | null>(null);
  const [dragging, setDragging] = useState(false);

  const bounds = useMemo(() => contentBounds(topology, 180), [topology]);
  const viewBox = `${bounds.minX} ${bounds.minY} ${bounds.width} ${bounds.height}`;

  const packetPos = useMemo(() => {
    if (!activeStep?.packet) return null;
    const points = resolvePacketPath(topology.devices, activeStep.packet);
    if (points.length < 2) return null;
    const pos = pointAlongPath(points, packetProgress);
    return {
      ...pos,
      label: activeStep.packet.label,
      color: PROTOCOL_COLOR[activeStep.packet.protocol] || PROTOCOL_COLOR.OTHER,
      path: points,
    };
  }, [activeStep, packetProgress, topology.devices]);

  const clientToSvg = (clientX: number, clientY: number) => {
    const svg = svgRef.current;
    if (!svg) return { x: 0, y: 0 };
    const pt = svg.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    const ctm = svg.getScreenCTM();
    if (!ctm) return { x: 0, y: 0 };
    const local = pt.matrixTransform(ctm.inverse());
    return { x: local.x, y: local.y };
  };

  return (
    <div
      className="relative h-full w-full overflow-hidden"
      style={{
        background:
          "radial-gradient(1200px 700px at 50% 40%, #0B1F33 0%, #07111F 55%, #050B14 100%)",
      }}
      onClick={() => onSelectDevice?.(null)}
    >
      {topology.devices.length === 0 ? (
        <div className="flex h-full items-center justify-center px-8 text-center">
          <div>
            <p className="text-lg font-medium text-sky-100">
              Canvas is empty
            </p>
            <p className="mt-2 max-w-md text-sm text-sky-200/60">
              Start a PDR topic in the chat. The coach will frame the problem
              here as visual evidence.
            </p>
          </div>
        </div>
      ) : (
        <svg
          ref={svgRef}
          viewBox={viewBox}
          className="h-full w-full touch-none"
          role="img"
          aria-label="Network topology diagram"
          onClick={(e) => e.stopPropagation()}
        >
          <defs>
            <pattern
              id="diag-grid"
              width="40"
              height="40"
              patternUnits="userSpaceOnUse"
            >
              <path
                d="M 40 0 L 0 0 0 40"
                fill="none"
                stroke="#1E3A5F"
                strokeWidth="1"
              />
            </pattern>
            <marker
              id="arrow"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#38BDF8" />
            </marker>
            <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <rect
            x={bounds.minX}
            y={bounds.minY}
            width={bounds.width}
            height={bounds.height}
            fill="url(#diag-grid)"
            opacity={0.55}
          />

          {topology.links.map((link) => {
            const from = topology.devices.find((d) => d.id === link.fromDeviceId);
            const to = topology.devices.find((d) => d.id === link.toDeviceId);
            if (!from || !to) return null;
            return (
              <CablePath
                key={link.id}
                x1={from.position[0]}
                y1={from.position[2]}
                x2={to.position[0]}
                y2={to.position[2]}
                color={linkColor(link)}
                down={link.status === "down" || link.status === "error"}
              />
            );
          })}

          {packetPos?.path && packetPos.path.length >= 2 && (
            <path
              d={packetPos.path
                .map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`)
                .join(" ")}
              fill="none"
              stroke={packetPos.color}
              strokeWidth={4}
              strokeDasharray="6 10"
              opacity={0.55}
              filter="url(#glow)"
            />
          )}

          {topology.devices.map((device) => {
            const asset = getDeviceAsset(device.assetId);
            if (!asset) return null;
            const size = DIAGRAM_ICON_SIZE;
            const x = device.position[0];
            const y = device.position[2];
            const selected = device.id === selectedDeviceId;
            const highlighted = isHighlighted(device.id, activeStep);
            const ip = primaryIp(device);
            const title =
              (device.hostname && device.hostname.trim()) ||
              (device.label && device.label.trim()) ||
              device.id;

            return (
              <g
                key={device.id}
                transform={`translate(${x}, ${y})`}
                style={{ cursor: dragging ? "grabbing" : "grab" }}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectDevice?.(device.id);
                }}
                onPointerDown={(e) => {
                  e.stopPropagation();
                  e.currentTarget.setPointerCapture(e.pointerId);
                  const p = clientToSvg(e.clientX, e.clientY);
                  dragRef.current = {
                    id: device.id,
                    ox: device.position[0],
                    oy: device.position[2],
                    px: p.x,
                    py: p.y,
                  };
                  setDragging(true);
                  onSelectDevice?.(device.id);
                }}
                onPointerMove={(e) => {
                  if (!dragRef.current || dragRef.current.id !== device.id)
                    return;
                  if (!onMoveDevice) return;
                  const p = clientToSvg(e.clientX, e.clientY);
                  const dx = p.x - dragRef.current.px;
                  const dy = p.y - dragRef.current.py;
                  onMoveDevice(device.id, [
                    dragRef.current.ox + dx,
                    0,
                    dragRef.current.oy + dy,
                  ]);
                }}
                onPointerUp={(e) => {
                  e.currentTarget.releasePointerCapture(e.pointerId);
                  dragRef.current = null;
                  setDragging(false);
                }}
              >
                {(selected || highlighted) && (
                  <circle
                    r={size / 2 + 18}
                    fill="none"
                    stroke={highlighted ? "#4ADE80" : "#38BDF8"}
                    strokeWidth={3}
                    opacity={0.9}
                    filter="url(#glow)"
                  />
                )}
                <image
                  href={asset.asset}
                  x={-size / 2}
                  y={-size / 2}
                  width={size}
                  height={size}
                  style={{ pointerEvents: "none" }}
                />
                <rect
                  x={-Math.min(130, 20 + title.length * 6.2)}
                  y={size / 2 + 14}
                  width={Math.min(260, 40 + title.length * 12.4)}
                  height={ip ? 54 : 34}
                  rx={8}
                  fill="#07111F"
                  opacity={0.88}
                />
                <text
                  y={size / 2 + 37}
                  textAnchor="middle"
                  fill="#E0F2FE"
                  fontSize={18}
                  fontWeight={700}
                  fontFamily="ui-sans-serif, system-ui, sans-serif"
                >
                  {title}
                </text>
                {ip && (
                  <text
                    y={size / 2 + 56}
                    textAnchor="middle"
                    fill="#94A3B8"
                    fontSize={13}
                    fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                  >
                    {ip}
                  </text>
                )}
              </g>
            );
          })}

          {packetPos && (
            <g transform={`translate(${packetPos.x}, ${packetPos.y})`}>
              <rect
                x={-8}
                y={-8}
                width={16}
                height={16}
                rx={4}
                fill={packetPos.color}
                filter="url(#glow)"
              />
              <rect
                x={12}
                y={-18}
                rx={6}
                height={28}
                width={Math.min(340, 14 + packetPos.label.length * 9)}
                fill="#07111F"
                stroke={packetPos.color}
                strokeWidth={2}
              />
              <text
                x={22}
                y={2}
                fill={packetPos.color}
                fontSize={14}
                fontWeight={650}
                fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
              >
                {packetPos.label}
              </text>
            </g>
          )}
        </svg>
      )}
    </div>
  );
}
