import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2, Upload } from "lucide-react";
import React, { useState } from "react";
import { documentsApi } from "../services/api";

export function KnowledgeBasePage() {
  const qc = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["documents"],
    queryFn: () => documentsApi.list(1, 20),
  });

  const uploadMut = useMutation({
    mutationFn: () => {
      if (!file) throw new Error("Select a file");
      return documentsApi.upload(file, title || file.name);
    },
    onSuccess: () => {
      setFile(null);
      setTitle("");
      setError("");
      qc.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: () => setError("Upload failed. Only .pdf and .txt up to 10MB are supported."),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => documentsApi.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });

  const handleUpload = (e: React.FormEvent) => {
    e.preventDefault();
    uploadMut.mutate();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Knowledge Base (RAG)</h1>

      <form
        onSubmit={handleUpload}
        className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4"
      >
        <h2 className="font-semibold">Upload Document (.pdf or .txt)</h2>
        {error && <p className="text-sm text-rose-600">{error}</p>}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <input
            placeholder="Document title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent"
          />
          <input
            type="file"
            accept=".txt,.pdf"
            required
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={uploadMut.isPending}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700"
        >
          <Upload className="w-4 h-4" />
          {uploadMut.isPending ? "Indexing..." : "Upload & Index"}
        </button>
      </form>

      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
        {isLoading ? (
          <div className="p-6 text-sm text-slate-500">Loading documents...</div>
        ) : !data?.items.length ? (
          <div className="p-6 text-sm text-slate-500">No documents uploaded yet.</div>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {data.items.map((d) => (
              <li key={d.id} className="p-4 flex items-center justify-between">
                <div>
                  <div className="font-medium">{d.title}</div>
                  <div className="text-xs text-slate-500 uppercase">{d.source_type}</div>
                </div>
                <button
                  aria-label={`Delete ${d.title}`}
                  onClick={() => deleteMut.mutate(d.id)}
                  className="p-2 text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 rounded-lg"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
