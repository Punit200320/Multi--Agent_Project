import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function ProtectedRoute() {
  const { token, loading } = useAuth();
  if (loading) return <div className="p-8 text-center text-sm text-slate-500">Loading session...</div>;
  if (!token) return <Navigate to="/login" replace />;
  return <Outlet />;
}
