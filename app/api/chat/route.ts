import { summarizeTopologyForPrompt } from "@/lib/network/actions";
import { createSceneTools, type SceneSession } from "@/lib/network/tools";
import { emptyTopology } from "@/lib/network/topology";
import type { TopologyState } from "@/lib/network/types";
import { buildSystemPrompt } from "@/prompts/system";
import { openai } from "@ai-sdk/openai";
import {
  convertToModelMessages,
  stepCountIs,
  streamText,
  UIMessage,
} from "ai";

export const maxDuration = 60;

function isTopologyState(value: unknown): value is TopologyState {
  return (
    !!value &&
    typeof value === "object" &&
    Array.isArray((value as TopologyState).devices) &&
    Array.isArray((value as TopologyState).links)
  );
}

export async function POST(req: Request) {
  const body = await req.json();
  const messages: UIMessage[] = body.messages;
  const topologySnapshot: string | undefined = body.topologySnapshot;
  // Networking-only demo for now
  const activePack = "networking" as const;

  const session: SceneSession = {
    domain: activePack,
    topology: isTopologyState(body.topology)
      ? body.topology
      : emptyTopology(),
    evidence: null,
  };

  const tools = createSceneTools(session);
  const canvasEmpty = session.topology.devices.length === 0;

  const messagesWithSysPrompt = convertToModelMessages([
    {
      role: "system",
      parts: [
        {
          text: buildSystemPrompt(
            topologySnapshot || summarizeTopologyForPrompt(session.topology),
            activePack
          ),
          type: "text",
        },
      ],
    },
    ...messages,
  ]);

  const result = streamText({
    model: openai("gpt-4o"),
    messages: messagesWithSysPrompt,
    tools,
    // If the canvas is empty, force tool use so Frame always paints the scene.
    toolChoice: canvasEmpty ? "required" : "auto",
    // Allow large multi-step scene builds — do not artificially cap creativity early.
    stopWhen: stepCountIs(24),
    prepareStep: async ({ stepNumber }) => {
      // Require tools only while the canvas is still empty.
      if (session.topology.devices.length === 0) {
        return { toolChoice: "required" as const };
      }
      // After nodes exist, give full freedom (including pure chat turns).
      if (stepNumber >= 1) {
        return { toolChoice: "auto" as const };
      }
      return { toolChoice: "auto" as const };
    },
  });

  return result.toUIMessageStreamResponse({
    messageMetadata: ({ part }) => {
      // Only publish final scene state — never overwrite with the empty start state.
      if (part.type !== "finish") return undefined;
      return {
        topology: session.topology,
        evidence: session.evidence,
      };
    },
  });
}
