import { useQuery } from "@tanstack/react-query";
import { AnalyticsCharts } from "../components/charts/AnalyticsCharts";
import { systemApi } from "../services/api";

export function DashboardPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["analytics"],
    queryFn: systemApi.analytics,
    retry: false,
  });

  if (isLoading) return <div className="animate-pulse h-40 rounded-xl bg-slate-200 dark:bg-slate-800" />;
  if (isError || !data) {
    return (
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <h2 className="text-xl font-bold mb-2">Operations Dashboard</h2>
        <p className="text-sm text-slate-500">
          Analytics require an Admin or Support Agent role, or the backend is currently offline.
        </p>
      </div>
    );
  }

  const cards = [
    { label: "Total Tickets", value: data.total_tickets },
    { label: "Completed Workflows", value: data.completed_runs },
    { label: "Pending Human Reviews", value: data.awaiting_review_runs },
    { label: "Failed Workflows", value: data.failed_runs },
    { label: "Total Agent Runs", value: data.total_runs },
    { label: "Tokens Consumed", value: data.total_tokens_used.toLocaleString() },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Operations Dashboard</h1>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cards.map((c) => (
          <div
            key={c.label}
            className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
          >
            <div className="text-sm text-slate-500 dark:text-slate-400">{c.label}</div>
            <div className="text-3xl font-bold mt-1">{c.value}</div>
          </div>
        ))}
      </div>
      <AnalyticsCharts data={data} />
    </div>
  );
}
