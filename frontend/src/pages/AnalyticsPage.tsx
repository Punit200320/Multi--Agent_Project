import { useQuery } from "@tanstack/react-query";
import { AnalyticsCharts } from "../components/charts/AnalyticsCharts";
import { systemApi } from "../services/api";

export function AnalyticsPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["analytics"],
    queryFn: systemApi.analytics,
    retry: false,
  });

  if (isLoading) return <div className="text-sm text-slate-500">Loading analytics...</div>;
  if (isError || !data) {
    return (
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
        Analytics are restricted to Admin and Support Agent roles.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Analytics &amp; Telemetry</h1>
      <AnalyticsCharts data={data} />
    </div>
  );
}
