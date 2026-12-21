import { Background, Controls, ReactFlow, type Edge, type Node } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { AgentRunDTO } from "../../types/api";

export function WorkflowGraph({ run }: { run: AgentRunDTO | null }) {
  const executedAgents = new Set((run?.events_json || []).map((e) => e.agent));
  const isFailed = run?.status === "FAILED";
  const isAwaitingReview = run?.status === "AWAITING_REVIEW";

  const nodeStyle = (agentId: string) => {
    if (agentId === "human_review" && isAwaitingReview) {
      return { background: "#fef3c7", border: "2px solid #d97706", color: "#92400e" };
    }
    if (executedAgents.has(agentId)) {
      return isFailed
        ? { background: "#fee2e2", border: "2px solid #dc2626", color: "#991b1b" }
        : { background: "#d1fae5", border: "2px solid #059669", color: "#065f46" };
    }
    return { background: "#f8fafc", border: "1px solid #cbd5e1", color: "#334155" };
  };

  const nodes: Node[] = [
    { id: "supervisor", position: { x: 250, y: 10 }, data: { label: "Supervisor (Gemini)" }, style: nodeStyle("supervisor") },
    { id: "technical_support", position: { x: 20, y: 120 }, data: { label: "Technical Support (Groq)" }, style: nodeStyle("technical_support") },
    { id: "billing", position: { x: 250, y: 120 }, data: { label: "Billing (Groq)" }, style: nodeStyle("billing") },
    { id: "research", position: { x: 480, y: 120 }, data: { label: "Research (Gemini)" }, style: nodeStyle("research") },
    { id: "response_generation", position: { x: 250, y: 230 }, data: { label: "Response Gen (Groq)" }, style: nodeStyle("response_generation") },
    { id: "review", position: { x: 250, y: 330 }, data: { label: "Review (Gemini)" }, style: nodeStyle("review") },
    { id: "human_review", position: { x: 480, y: 330 }, data: { label: "Human Approval" }, style: nodeStyle("human_review") },
  ];

  const edges: Edge[] = [
    { id: "e-sup-tech", source: "supervisor", target: "technical_support", animated: executedAgents.has("technical_support") },
    { id: "e-sup-bill", source: "supervisor", target: "billing", animated: executedAgents.has("billing") },
    { id: "e-sup-res", source: "supervisor", target: "research", animated: executedAgents.has("research") },
    { id: "e-tech-resp", source: "technical_support", target: "response_generation" },
    { id: "e-bill-resp", source: "billing", target: "response_generation" },
    { id: "e-res-resp", source: "research", target: "response_generation" },
    { id: "e-resp-rev", source: "response_generation", target: "review" },
    { id: "e-rev-hr", source: "review", target: "human_review", animated: isAwaitingReview },
  ];

  return (
    <div className="h-[420px] w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}
