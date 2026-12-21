import { useQuery } from "@tanstack/react-query";
import { Bot } from "lucide-react";
import { workflowsApi } from "../services/api";

const DEFAULT_AGENTS = [
  { name: "supervisor", role: "Intent classification, decomposition, delegation", model_provider: "google", model_name: "gemini-3.1-flash-lite" },
  { name: "technical_support", role: "Login, API errors, troubleshooting", model_provider: "groq", model_name: "openai/gpt-oss-20b" },
  { name: "billing", role: "Transactions, subscriptions, refund escalation", model_provider: "groq", model_name: "openai/gpt-oss-20b" },
  { name: "research", role: "RAG semantic search and citations", model_provider: "google", model_name: "gemini-3.1-flash-lite" },
  { name: "response_generation", role: "Combine findings into customer response", model_provider: "groq", model_name: "openai/gpt-oss-20b" },
  { name: "review", role: "Verify claims, policy compliance, HITL trigger", model_provider: "google", model_name: "gemini-3.1-flash-lite" },
];

export function AgentsPage() {
  const { data, isError } = useQuery({
    queryKey: ["agents"],
    queryFn: workflowsApi.listAgents,
    retry: false,
  });

  const agents = data && data.length > 0 ? data : DEFAULT_AGENTS;

  return (
    <div className="space-y-6">
      <h1 className="page-heading">Agent roster</h1>{isError&&<div className="error-panel">Backend unavailable. Showing the planned roster, not live status.</div>}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {agents.map((a) => (
          <div
            key={a.name}
            className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2"
          >
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-indigo-600" />
              <h3 className="font-semibold capitalize">{a.name.replace("_", " ")}</h3>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-400">{a.role}</p>
            <div className="text-xs text-slate-500 pt-2 border-t border-slate-100 dark:border-slate-800">
              Provider: <span className="font-mono">{a.model_provider}</span> · Model:{" "}
              <span className="font-mono">{a.model_name}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
