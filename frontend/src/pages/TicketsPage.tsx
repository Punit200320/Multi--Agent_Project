import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import { ticketsApi } from "../services/api";

export function TicketsPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("normal");

  const { data, isLoading } = useQuery({
    queryKey: ["tickets"],
    queryFn: () => ticketsApi.list(1, 20),
  });

  const createMut = useMutation({
    mutationFn: () => ticketsApi.create({ subject, description, priority }),
    onSuccess: () => {
      setSubject("");
      setDescription("");
      qc.invalidateQueries({ queryKey: ["tickets"] });
    },
  });

  const processMut = useMutation({
    mutationFn: (id: string) => ticketsApi.process(id),
    onSuccess: (run) => {
      qc.invalidateQueries({ queryKey: ["tickets"] });
      navigate(`/workflows?runId=${run.id}`);
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    createMut.mutate();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Ticket Management</h1>

      <form
        onSubmit={handleCreate}
        className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4"
      >
        <h2 className="font-semibold">Create Support Ticket</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <input
            required
            placeholder="Subject"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="md:col-span-2 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
          />
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          >
            <option value="low">Low</option>
            <option value="normal">Normal</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </div>
        <textarea
          required
          rows={3}
          placeholder="Describe your issue..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
        />
        <button
          type="submit"
          disabled={createMut.isPending}
          className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700"
        >
          {createMut.isPending ? "Creating..." : "Create Ticket"}
        </button>
      </form>

      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
        {isLoading ? (
          <div className="p-6 text-sm text-slate-500">Loading tickets...</div>
        ) : !data?.items.length ? (
          <div className="p-6 text-sm text-slate-500">No tickets yet.</div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="p-4">Subject</th>
                <th className="p-4">Priority</th>
                <th className="p-4">Status</th>
                <th className="p-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((t) => (
                <tr key={t.id} className="border-b border-slate-100 dark:border-slate-800/60">
                  <td className="p-4 font-medium">{t.subject}</td>
                  <td className="p-4 capitalize">{t.priority}</td>
                  <td className="p-4"><StatusBadge status={t.status} /></td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => processMut.mutate(t.id)}
                      disabled={processMut.isPending}
                      className="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 text-xs font-semibold hover:bg-indigo-100 disabled:opacity-50"
                    >
                      {processMut.isPending && processMut.variables === t.id ? "Running..." : "Run AI Workflow"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
