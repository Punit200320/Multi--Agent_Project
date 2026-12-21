import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import { WorkflowGraph } from "../components/workflow/WorkflowGraph";
import { workflowsApi } from "../services/api";

export function WorkflowsPage() {
  const [params] = useSearchParams();
  const [runId, setRunId] = useState(params.get("runId") || "");

  const { data: run } = useQuery({
    queryKey: ["run", runId],
    queryFn: () => workflowsApi.getRun(runId),
    enabled: Boolean(runId),
    refetchInterval: (q) => {
      const st = q.state.data?.status;
      return st === "QUEUED" || st === "RUNNING" ? 3000 : false;
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Workflow Visualization</h1>
        <input
          placeholder="Enter Run UUID..."
          value={runId}
          onChange={(e) => setRunId(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm w-full sm:w-80"
        />
      </div>

      {run && (
        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div>
            <div className="text-xs text-slate-500">Thread ID: {run.thread_id}</div>
            <div className="text-sm font-medium mt-1">{run.final_response || "Processing..."}</div>
          </div>
          <StatusBadge status={run.status} />
        </div>
      )}

      <WorkflowGraph run={run || null} />

      {run && run.events_json.length > 0 && (
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <h2 className="font-semibold mb-3">Execution Trace</h2>
          <div className="space-y-2 text-sm">
            {run.events_json.map((ev, idx) => (
              <div key={idx} className="flex items-start gap-3 border-b border-slate-100 dark:border-slate-800 pb-2">
                <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                  {ev.agent}
                </span>
                <span className="flex-1">{ev.message}</span>
                <span className="text-xs text-slate-400">{new Date(ev.timestamp).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
