"use client";

import { useEffect, useState } from "react";
import { CheckSquare, Clock, Zap, TrendingUp, Plus, BookOpen, AlertCircle } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface TaskItem {
  id: string;
  title: string;
  status: string;
  energy_required: string | null;
  priority: number;
  project_id: string | null;
  outcome: string;
}

interface TodayData {
  top_tasks: TaskItem[];
  wip_count: number;
  wip_limit: number;
  stats: {
    active: number;
    doing: number;
    todo: number;
    blocked: number;
    done: number;
    stale: number;
    closure_rate: number;
  };
}

const STATUS_COLORS: Record<string, string> = {
  doing: "badge-doing",
  blocked: "badge-blocked",
  todo: "badge-todo",
  done: "badge-done",
  parked: "badge-parked",
  killed: "badge-killed",
};

export default function HomePage() {
  const { token } = useAuthStore();
  const [data, setData] = useState<TodayData | null>(null);
  const [captureText, setCaptureText] = useState("");
  const [capturing, setCapturing] = useState(false);
  const [captureResult, setCaptureResult] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api.get<TodayData>("/tasks/today", { token })
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [token]);

  const handleCapture = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!captureText.trim() || !token) return;

    setCapturing(true);
    setCaptureResult(null);
    try {
      const res = await api.post<{ classification?: { entity_type: string; title: string } }>(
        "/captures", { raw_text: captureText, channel: "web" }, { token }
      );
      const type = res.classification?.entity_type || "item";
      setCaptureResult(`✨ Captured as ${type}: "${res.classification?.title || captureText.slice(0, 50)}"`);
      setCaptureText("");
      // Refresh today data
      const refreshed = await api.get<TodayData>("/tasks/today", { token });
      setData(refreshed);
    } catch (err) {
      setCaptureResult("❌ Failed to capture. Check your connection.");
    } finally {
      setCapturing(false);
      setTimeout(() => setCaptureResult(null), 4000);
    }
  };

  // Mock stats for when not authenticated
  const stats = data?.stats || { active: 0, doing: 0, stale: 0, closure_rate: 0 };
  const tasks = data?.top_tasks || [];
  const wip = data?.wip_count || 0;
  const wipLimit = data?.wip_limit || 5;

  const now = new Date();
  const hour = now.getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";

  return (
    <div className="min-h-screen p-6 lg:p-8">
      {/* Header */}
      <div className="mb-8 animate-fade-in">
        <h1 className="text-2xl font-bold mb-1">
          {greeting}, <span className="gradient-text">Anchor</span> 👋
        </h1>
        <p className="text-[var(--anchor-text-secondary)] text-sm">
          {now.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" })}
          {" · "}
          {stats.active} active tasks · {stats.stale} stale items
        </p>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: "Active Tasks", value: String(stats.active), icon: CheckSquare, color: "#6c5ce7" },
          { label: "In Progress", value: String(stats.doing), icon: Clock, color: "#00b894" },
          { label: "Stale Items", value: String(stats.stale), icon: AlertCircle, color: stats.stale > 0 ? "#e17055" : "#636378" },
          { label: "Closure Rate", value: `${stats.closure_rate}%`, icon: TrendingUp, color: "#74b9ff" },
        ].map((stat, i) => (
          <div key={stat.label} className="glass-card p-4 animate-slide-up" style={{ animationDelay: `${i * 50}ms` }}>
            <div className="flex items-center justify-between mb-2">
              <stat.icon className="w-4 h-4" style={{ color: stat.color }} />
              <span className="text-xs text-[var(--anchor-text-muted)]">{stat.label}</span>
            </div>
            <p className="text-2xl font-bold" style={{ color: stat.color }}>
              {stat.value}
            </p>
          </div>
        ))}
      </div>

      {/* Top 3 Today */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Zap className="w-5 h-5 text-[var(--anchor-accent)]" />
            Top 3 Today
          </h2>
          <span className="text-xs px-2 py-1 rounded-full bg-[var(--anchor-accent-glow)] text-[var(--anchor-accent)]">
            WIP: {wip}/{wipLimit}
          </span>
        </div>

        {tasks.length > 0 ? (
          <div className="space-y-3">
            {tasks.map((task, i) => (
              <div
                key={task.id}
                className="glass-card p-4 flex items-center gap-4 animate-slide-up cursor-pointer"
                style={{ animationDelay: `${i * 100}ms` }}
              >
                <span className="text-lg font-bold text-[var(--anchor-text-muted)] w-6">
                  {i + 1}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm truncate">{task.title}</p>
                  <p className="text-xs text-[var(--anchor-text-muted)] mt-0.5 truncate">
                    DoD: {task.outcome}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[task.status] || ""}`}>
                    {task.status}
                  </span>
                  {task.energy_required && (
                    <span className="text-xs text-[var(--anchor-text-muted)] capitalize">
                      {task.energy_required}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="glass-card p-8 text-center animate-slide-up">
            <CheckSquare className="w-10 h-10 text-[var(--anchor-text-muted)] mx-auto mb-3" />
            <p className="text-sm text-[var(--anchor-text-secondary)]">
              {token ? "No active tasks. Capture something to get started!" : "Sign in to see your tasks"}
            </p>
          </div>
        )}
      </div>

      {/* Quick Capture Bar */}
      <div className="fixed bottom-6 left-1/2 -translate-x-1/2 w-full max-w-xl px-6 z-40">
        {captureResult && (
          <div className="mb-2 px-4 py-2 rounded-lg bg-[var(--anchor-bg-card)] border border-[var(--anchor-border)] text-sm text-[var(--anchor-text-secondary)] animate-slide-up">
            {captureResult}
          </div>
        )}
        <form onSubmit={handleCapture} className="glass-card flex items-center gap-3 px-4 py-3">
          <Plus className="w-5 h-5 text-[var(--anchor-accent)]" />
          <input
            type="text"
            value={captureText}
            onChange={(e) => setCaptureText(e.target.value)}
            placeholder="Quick capture — dump anything here..."
            className="flex-1 bg-transparent text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none"
            id="quick-capture-input"
            disabled={capturing}
          />
          {capturing ? (
            <span className="text-xs text-[var(--anchor-accent)] animate-pulse">Classifying...</span>
          ) : (
            <kbd className="hidden sm:inline-flex px-2 py-0.5 rounded bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-muted)] font-mono text-[10px]">
              Enter
            </kbd>
          )}
        </form>
      </div>
    </div>
  );
}
