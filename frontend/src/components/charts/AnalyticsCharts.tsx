import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AnalyticsDTO } from "../../types/api";

const COLORS = ["#10b981", "#f59e0b", "#ef4444"];

export function AnalyticsCharts({ data }: { data: AnalyticsDTO }) {
  const statusData = [
    { name: "Completed", value: data.completed_runs },
    { name: "Awaiting Review", value: data.awaiting_review_runs },
    { name: "Failed", value: data.failed_runs },
  ];

  const volumeData = [
    { metric: "Tickets", count: data.total_tickets },
    { metric: "Runs", count: data.total_runs },
    { metric: "Completed", count: data.completed_runs },
    { metric: "Pending Review", count: data.awaiting_review_runs },
  ];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-white dark:bg-slate-900 p-5 rounded-xl border border-slate-200 dark:border-slate-800">
        <h3 className="font-semibold mb-4">Workflow Execution Breakdown</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={volumeData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
              <XAxis dataKey="metric" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white dark:bg-slate-900 p-5 rounded-xl border border-slate-200 dark:border-slate-800">
        <h3 className="font-semibold mb-4">Resolution vs Escalation</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={statusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                {statusData.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
