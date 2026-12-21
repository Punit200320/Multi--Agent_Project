import { useQuery } from "@tanstack/react-query";
import { systemApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

export function SettingsPage() {
  const { user } = useAuth();
  const {data: config} = useQuery({queryKey:["config"],queryFn:systemApi.config});
  const { dark, toggle } = useTheme();

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">System Settings</h1>
      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-medium">Appearance</div>
            <div className="text-sm text-slate-500">Toggle light and dark theme</div>
          </div>
          <button
            onClick={toggle}
            className="px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium"
          >
            {dark ? "Switch to Light" : "Switch to Dark"}
          </button>
        </div>
        <div className="pt-4 border-t border-slate-100 dark:border-slate-800 text-sm space-y-1">
          <div><span className="text-slate-500">AI mode:</span> {config?.mode||"Unavailable"}</div><div><span className="text-slate-500">User:</span> {user?.email}</div>
          <div><span className="text-slate-500">Role:</span> {user?.role}</div>
          <div><span className="text-slate-500">Supervisor / Research / Review:</span> {config?.gemini||"Unavailable"}</div>
          <div><span className="text-slate-500">Tech Support / Billing / Response:</span> {config?.groq||"Unavailable"}</div>
        </div>
      </div>
    </div>
  );
}
