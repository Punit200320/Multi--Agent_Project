import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowRight, Bot, CheckCircle2, Clock3, FileText, Plus, Ticket, TriangleAlert, Zap } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { AnalyticsCharts } from "../components/charts/AnalyticsCharts";
import { StatusBadge } from "../components/StatusBadge";
import { systemApi, ticketsApi, workflowsApi } from "../services/api";
import { errorText } from "../services/errors";
export function DashboardPage() {
  const {user}=useAuth();
  const stats=useQuery({queryKey:["analytics"],queryFn:systemApi.analytics, retry:1});
  const tickets=useQuery({queryKey:["tickets","recent"],queryFn:()=>ticketsApi.list(1,5)});
  const runs=useQuery({queryKey:["runs"],queryFn:workflowsApi.listRuns});
  const config=useQuery({queryKey:["config"],queryFn:systemApi.config});
  const d=stats.data;
  const cards=[{label:"Total tickets",value:d?.total_tickets,icon:Ticket,color:"sky"},{label:"Completed runs",value:d?.completed_runs,icon:CheckCircle2,color:"green"},{label:"Awaiting review",value:d?.awaiting_review_runs,icon:Clock3,color:"amber"},{label:"Failed runs",value:d?.failed_runs,icon:TriangleAlert,color:"red"},{label:"Agent runs",value:d?.total_runs,icon:Activity,color:"violet"},{label:"Tokens tracked",value:d?.total_tokens_used,icon:Zap,color:"cyan"}];
  return <div className="space-y-6">
    <section className="hero-panel"><div className="hero-content"><div className="eyebrow"><Activity size={14}/> OPERATIONS CENTER</div><h1>Welcome, {user?.full_name.split(" ")[0] || "operator"}.</h1><p>Coordinate support tickets, specialist agents and human review in one workspace.</p><div className="flex flex-wrap gap-3 mt-6"><Link to="/tickets" className="primary-action"><Plus size={17}/> New ticket</Link><Link to="/workflows" className="secondary-action">Explore workflows <ArrowRight size={16}/></Link></div></div><div className="hero-orbit"><Bot size={68} strokeWidth={1.2}/><span className="orbit-dot one"/><span className="orbit-dot two"/><span className="orbit-dot three"/></div><div className="hero-status"><span className={config.data?"status-dot":"status-dot offline"}/>{config.data?.mode==="mock"?"Simulation mode":config.data?"Live models":"Checking connection"}</div></section>
    {stats.isError && <div className="error-panel">{errorText(stats.error)} <button onClick={()=>stats.refetch()} className="underline">Retry</button></div>}
    <div className="grid grid-cols-2 xl:grid-cols-3 gap-3 md:gap-4">{cards.map(({label,value,icon:Icon,color})=><div className="metric-card" key={label}><div className="flex justify-between items-center gap-2"><span className="text-sm text-slate-500 dark:text-slate-400">{label}</span><span className={"metric-icon "+color}><Icon size={19}/></span></div><div className="text-3xl font-bold mt-3 tracking-tight">{value===undefined?"—":value.toLocaleString()}</div></div>)}</div>
    <div className="grid lg:grid-cols-2 gap-5"><section className="panel p-5"><div className="flex justify-between items-center"><h2 className="font-semibold flex items-center gap-2"><FileText size={18}/> Recent tickets</h2><Link to="/tickets" className="text-indigo-600 text-sm">View all →</Link></div><div className="divide-y divide-slate-200 dark:divide-slate-800 mt-3">{tickets.data?.items.map(t=><div key={t.id} className="py-3 flex gap-3 justify-between items-center"><div className="min-w-0"><p className="font-medium truncate">{t.subject}</p><p className="text-xs text-slate-500">{new Date(t.created_at).toLocaleString()}</p></div><StatusBadge status={t.status}/></div>)}{!tickets.data?.items.length&&<p className="text-sm text-slate-500 py-5">{tickets.isError?errorText(tickets.error):tickets.isLoading?"Loading…":"No tickets yet. Create a ticket to begin."}</p>}</div></section>
    <section className="panel p-5"><div className="flex justify-between items-center"><h2 className="font-semibold flex gap-2 items-center"><Activity size={18}/> Recent workflows</h2><Link to="/workflows" className="text-indigo-600 text-sm">View all →</Link></div><div className="divide-y divide-slate-200 dark:divide-slate-800 mt-3">{runs.data?.slice(0,5).map(r=><Link key={r.id} to={"/workflows?runId="+r.id} className="py-3 flex justify-between gap-2 items-center hover:text-indigo-500"><span className="font-mono text-sm">Run {r.id.slice(0,8)}</span><StatusBadge status={r.status}/><ArrowRight size={16}/></Link>)}{!runs.data?.length&&<p className="text-sm text-slate-500 py-5"> {runs.isError?errorText(runs.error):runs.isLoading?"Loading…":"No executions yet."}</p>}</div></section></div>
    {d&&<AnalyticsCharts data={d}/>}
  </div>
}
