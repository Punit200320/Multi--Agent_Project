import { ArrowRight, Bot, ShieldCheck, Workflow } from "lucide-react";
import { Link } from "react-router-dom";

export function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white dark:from-slate-950 dark:to-slate-900">
      <header className="max-w-6xl mx-auto px-6 py-6 flex items-center justify-between">
        <span className="text-xl font-bold text-indigo-600 dark:text-indigo-400">AgentFlow AI</span>
        <div className="flex items-center gap-3">
          <Link to="/login" className="px-4 py-2 text-sm font-medium text-slate-700 dark:text-slate-200 hover:underline">
            Sign In
          </Link>
          <Link
            to="/register"
            className="px-4 py-2 text-sm font-medium rounded-lg bg-indigo-600 text-white hover:bg-indigo-700"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-16 text-center">
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Enterprise Multi-Agent AI Orchestration
        </h1>
        <p className="mt-6 text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto">
          Coordinate Supervisor, Technical Support, Billing, Research, Response Generation, and Review agents with
          LangGraph state persistence, RAG citations, and human-in-the-loop approvals.
        </p>
        <div className="mt-8 flex justify-center gap-4">
          <Link
            to="/register"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700"
          >
            Launch Console <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            to="/login"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-slate-300 dark:border-slate-700 font-semibold"
          >
            Sign In
          </Link>
        </div>

        <div className="mt-20 grid grid-cols-1 md:grid-cols-3 gap-6 text-left">
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <Workflow className="w-8 h-8 text-indigo-600 mb-3" />
            <h3 className="font-semibold text-lg">Parallel LangGraph Routing</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Decompose multi-issue customer tickets across specialist agents with real-time trace visualization.
            </p>
          </div>
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <Bot className="w-8 h-8 text-indigo-600 mb-3" />
            <h3 className="font-semibold text-lg">Hybrid Gemini + Groq</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Combine Gemini reasoning &amp; embeddings with Groq GPT-OSS speed, bounded retries, and automatic fallback.
            </p>
          </div>
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <ShieldCheck className="w-8 h-8 text-indigo-600 mb-3" />
            <h3 className="font-semibold text-lg">Human-in-the-Loop</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Pause sensitive billing or policy actions for human review and resume without blocking workers.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
