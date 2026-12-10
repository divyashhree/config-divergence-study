import {
  Activity,
  BarChart3,
  BookOpen,
  Database,
  FlaskConical,
  GitBranch,
  History,
  Layers,
  FolderGit2,
  Network,
  PenTool,
  Search,
  TrendingUp,
  Zap,
} from "lucide-react";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

const navGroups = [
  {
    section: "Overview",
    items: [
      { to: "/", label: "Command Center", icon: Activity },
      { to: "/pipeline", label: "Pipeline", icon: GitBranch },
    ],
  },
  {
    section: "Explore",
    items: [
      { to: "/divergences", label: "Divergence Lab", icon: Search },
      { to: "/playground", label: "Config Playground", icon: FlaskConical },
      { to: "/time-machine", label: "Time-Machine", icon: History },
      { to: "/lifecycle", label: "Lifecycle", icon: TrendingUp },
      { to: "/maintenance", label: "Maintenance", icon: Layers },
    ],
  },
  {
    section: "Analysis",
    items: [
      { to: "/classification", label: "Classification", icon: Database },
      { to: "/statistics", label: "Statistics", icon: BarChart3 },
      { to: "/case-studies", label: "Case Studies", icon: BookOpen },
      { to: "/impact", label: "Impact Graph", icon: Network },
    ],
  },
  {
    section: "Models & Input",
    items: [
      { to: "/predictor", label: "Predictor", icon: Zap },
      { to: "/annotations", label: "Annotations", icon: PenTool },
      { to: "/analyze", label: "Repo Analyzer", icon: FolderGit2 },
    ],
  },
];

interface Props {
  runId: string;
  repoId: string;
  children: ReactNode;
}

export function Layout({ runId, repoId, children }: Props) {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="sticky top-0 flex h-screen w-60 shrink-0 flex-col bg-gradient-to-b from-[#0e1a2e] via-[#0c1526] to-[#071f1c] text-white">
        <div className="px-5 pb-3 pt-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-teal to-emerald-500 text-xs font-bold shadow-lg shadow-teal/20">
              CD
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight">ConfigDrift</div>
              <div className="text-[0.58rem] uppercase tracking-[0.18em] text-slate-400">
                Research Platform
              </div>
            </div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-2">
          {navGroups.map((group) => (
            <div key={group.section} className="mb-3">
              <div className="px-2.5 pb-1.5 text-[0.56rem] font-bold uppercase tracking-[0.16em] text-slate-500">
                {group.section}
              </div>
              <div className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={to === "/"}
                    className={({ isActive }) =>
                      `group relative flex items-center gap-2.5 rounded-lg px-2.5 py-[0.44rem] text-[0.8rem] transition-all ${
                        isActive
                          ? "bg-white/10 font-semibold text-white"
                          : "text-slate-300/90 hover:bg-white/[0.06] hover:text-white"
                      }`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        {isActive && (
                          <span className="absolute left-0 top-1/2 h-4 w-[3px] -translate-y-1/2 rounded-full bg-teal" />
                        )}
                        <Icon size={15} className={isActive ? "text-teal-300" : "text-slate-400 group-hover:text-slate-200"} />
                        {label}
                      </>
                    )}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-white/[0.07] px-5 py-3.5">
          <div className="flex items-center gap-1.5">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-emerald-400" />
            </span>
            <span className="text-[0.56rem] font-bold uppercase tracking-[0.14em] text-slate-500">Live Run</span>
          </div>
          <div className="mt-1 truncate font-mono text-[0.68rem] text-slate-300">{runId}</div>
          <div className="mt-1 truncate text-[0.68rem] text-slate-400">{repoId}</div>
          <div className="mt-2.5 text-[0.56rem] text-slate-500">Pilot dataset · Human labels pending</div>
        </div>
      </aside>

      {/* Main */}
      <main className="min-w-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-[1360px] px-7 py-6">{children}</div>
      </main>
    </div>
  );
}
