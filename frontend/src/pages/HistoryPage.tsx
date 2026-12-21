import { useQuery } from "@tanstack/react-query";
import { StatusBadge } from "../components/StatusBadge";
import { ticketsApi } from "../services/api";

export function HistoryPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["tickets-history"],
    queryFn: () => ticketsApi.list(1, 50),
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Conversation &amp; Ticket History</h1>
      {isLoading ? (
        <div className="text-sm text-slate-500">Loading history...</div>
      ) : !data?.items.length ? (
        <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
          No historical tickets found.
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((t) => (
            <div
              key={t.id}
              className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between"
            >
              <div>
                <div className="font-semibold">{t.subject}</div>
                <div className="text-sm text-slate-500 line-clamp-1">{t.description}</div>
              </div>
              <StatusBadge status={t.status} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
