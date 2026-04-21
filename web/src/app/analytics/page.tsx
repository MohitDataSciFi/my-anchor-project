"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BarChart3, TrendingUp, Clock, Target, BrainCircuit, Activity, AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface DashboardData {
  period_days: number;
  completion_rate: number;
  tasks_completed: number;
  tasks_created: number;
  avg_task_age_days: number;
  status_breakdown: Record<string, number>;
  study_heatmap: { date: string; hours: number }[];
  cognitive_load: {
    load_score: number;
    wip_count: number;
    status: string;
    warning?: string;
  };
  patterns: string[];
}

export default function AnalyticsPage() {
  const { token } = useAuthStore();
  const [days, setDays] = useState(30);

  const { data: dashboard, isLoading } = useQuery<DashboardData>({
    queryKey: ["analytics", "dashboard", days],
    queryFn: () => api.get(`/analytics/dashboard?days=${days}`, { token: token! }),
    enabled: !!token,
  });

  if (isLoading || !dashboard) {
    return (
      <div className="min-h-screen p-6 lg:p-8 flex items-center justify-center">
        <div className="animate-pulse flex items-center gap-2 text-[var(--anchor-text-secondary)]">
          <Activity className="w-5 h-5 animate-spin" />
          Loading analytics...
        </div>
      </div>
    );
  }

  // Study heatmap rendering helpers
  const maxStudyHours = Math.max(1, ...dashboard.study_heatmap.map((d) => d.hours));
  const heatmapDays = dashboard.study_heatmap.slice(-14); // Show last 14 days for UI clarity

  return (
    <div className="min-h-screen p-6 lg:p-8 flex flex-col gap-6">
      <div className="flex items-center justify-between mb-2 animate-fade-in">
        <div className="flex items-center gap-3">
          <BarChart3 className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Analytics & Intelligence</h1>
        </div>
        <select
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          className="bg-black/20 border border-[var(--anchor-border)] rounded-lg px-3 py-1.5 text-sm font-medium focus:outline-none focus:border-[var(--anchor-accent)]"
        >
          <option value={7}>Last 7 Days</option>
          <option value={30}>Last 30 Days</option>
          <option value={90}>Last 90 Days</option>
        </select>
      </div>

      {/* Top Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 animate-slide-up">
        <div className="glass-card p-5 flex flex-col gap-2 relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-[var(--anchor-text-secondary)]">Completion Rate</span>
            <Target className="w-4 h-4 text-[var(--anchor-accent)]" />
          </div>
          <div className="text-3xl font-bold flex items-baseline gap-2">
            {dashboard.completion_rate}%
            <span className="text-xs font-normal text-[var(--anchor-text-secondary)]">
              ({dashboard.tasks_completed} of {dashboard.tasks_created})
            </span>
          </div>
          <div className="absolute bottom-0 left-0 h-1 bg-[var(--anchor-accent)]" style={{ width: `${dashboard.completion_rate}%` }} />
        </div>

        <div className="glass-card p-5 flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-[var(--anchor-text-secondary)]">Avg Task Age</span>
            <Clock className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-3xl font-bold">{dashboard.avg_task_age_days} <span className="text-sm font-normal">days</span></div>
          <p className="text-xs text-[var(--anchor-text-secondary)]">Time from creation to closure</p>
        </div>

        <div className="glass-card p-5 flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-[var(--anchor-text-secondary)]">Cognitive Load</span>
            <BrainCircuit className={`w-4 h-4 ${dashboard.cognitive_load.status === 'high' ? 'text-red-400' : 'text-green-400'}`} />
          </div>
          <div className="text-3xl font-bold">{dashboard.cognitive_load.load_score} <span className="text-sm font-normal">/ 100</span></div>
          <p className={`text-xs ${dashboard.cognitive_load.status === 'high' ? 'text-red-400' : 'text-[var(--anchor-text-secondary)]'}`}>
            WIP limit: {dashboard.cognitive_load.wip_count} active tasks
          </p>
        </div>

        <div className="glass-card p-5 flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-[var(--anchor-text-secondary)]">Patterns Detected</span>
            <TrendingUp className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-3xl font-bold">{dashboard.patterns.length}</div>
          <p className="text-xs text-[var(--anchor-text-secondary)]">Behavioral insights found</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 flex-1 animate-slide-up" style={{ animationDelay: "100ms" }}>
        
        {/* Behavioral Patterns */}
        <div className="glass-card p-6 flex flex-col">
          <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
            <Activity className="w-5 h-5 text-purple-400" />
            Behavioral Patterns
          </h2>
          {dashboard.patterns.length > 0 ? (
            <ul className="space-y-4">
              {dashboard.patterns.map((pattern, i) => (
                <li key={i} className="flex gap-3 bg-white/5 p-4 rounded-lg border border-[var(--anchor-border)]">
                  <div className="mt-0.5"><AlertTriangle className="w-4 h-4 text-yellow-500" /></div>
                  <span className="text-sm text-[var(--anchor-text-secondary)] leading-relaxed">{pattern}</span>
                </li>
              ))}
            </ul>
          ) : (
            <div className="m-auto text-center text-[var(--anchor-text-secondary)] py-8">
              <p>No strong patterns detected yet.</p>
              <p className="text-xs mt-1">Keep using Anchor to generate behavioral data.</p>
            </div>
          )}
        </div>

        {/* Study Heatmap */}
        <div className="glass-card p-6 flex flex-col">
          <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-blue-400" />
            Study Heatmap (Last 14 Days)
          </h2>
          <div className="flex-1 flex items-end gap-2 px-2 pb-4">
            {heatmapDays.map((day, i) => {
              const heightPct = Math.max(5, (day.hours / maxStudyHours) * 100);
              return (
                <div key={i} className="flex-1 flex flex-col items-center gap-2 group">
                  <div className="w-full flex-1 flex flex-col justify-end relative">
                    <div 
                      className="w-full bg-[var(--anchor-accent)] rounded-t-sm opacity-80 group-hover:opacity-100 transition-all duration-300"
                      style={{ height: `${heightPct}%` }}
                    />
                    <div className="absolute -top-8 left-1/2 -translate-x-1/2 bg-black text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-10 transition-opacity">
                      {day.hours} hrs
                    </div>
                  </div>
                  <span className="text-[10px] text-[var(--anchor-text-secondary)] uppercase">
                    {new Date(day.date).toLocaleDateString([], { weekday: 'short' }).charAt(0)}
                  </span>
                </div>
              );
            })}
          </div>
          <div className="mt-4 flex justify-between text-xs text-[var(--anchor-text-secondary)] px-2 pt-4 border-t border-[var(--anchor-border)]">
            <span>Peak: {maxStudyHours} hours</span>
            <span>Total: {dashboard.study_heatmap.reduce((acc, curr) => acc + curr.hours, 0)} hours</span>
          </div>
        </div>

      </div>
    </div>
  );
}
