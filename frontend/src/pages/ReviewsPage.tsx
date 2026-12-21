import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { workflowsApi } from "../services/api";

export function ReviewsPage() {
  const qc = useQueryClient();
  const [editedResponse, setEditedResponse] = useState<Record<string, string>>({});

  const { data, isLoading, isError } = useQuery({
    queryKey: ["reviews"],
    queryFn: () => workflowsApi.listReviews(1, 20),
    retry: false,
  });

  const resumeMut = useMutation({
    mutationFn: ({ runId, approved }: { runId: string; approved: boolean }) =>
      workflowsApi.resumeRun(runId, {
        approved,
        final_response: editedResponse[runId] || undefined,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reviews"] }),
  });

  if (isLoading) return <div className="p-6 text-sm text-slate-500">Loading reviews...</div>;
  if (isError) {
    return (
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <p className="text-sm text-slate-500">Human reviews require Admin or Support Agent role.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Human Approval Panel</h1>
      {!data?.items.length ? (
        <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
          No pending human reviews.
        </div>
      ) : (
        <div className="space-y-4">
          {data.items.map((r) => (
            <div
              key={r.id}
              className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm">Run: {r.run_id}</span>
                <span className="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800">{r.status}</span>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">{r.reason}</p>
              <textarea
                placeholder="Optional edited final response..."
                value={editedResponse[r.run_id] || ""}
                onChange={(e) => setEditedResponse((prev) => ({ ...prev, [r.run_id]: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <div className="flex gap-2">
                <button
                  onClick={() => resumeMut.mutate({ runId: r.run_id, approved: true })}
                  className="px-4 py-1.5 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700"
                >
                  Approve &amp; Resume
                </button>
                <button
                  onClick={() => resumeMut.mutate({ runId: r.run_id, approved: false })}
                  className="px-4 py-1.5 rounded-lg bg-rose-600 text-white text-sm font-medium hover:bg-rose-700"
                >
                  Reject
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
