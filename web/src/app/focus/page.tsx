"use client";

import { useEffect, useState } from "react";
import { Shield, Moon, Palmtree, Clock, Save } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

export default function FocusPage() {
  const { token } = useAuthStore();
  const [startTime, setStartTime] = useState("22:00");
  const [endTime, setEndTime] = useState("07:00");
  const [quietEnabled, setQuietEnabled] = useState(false);
  const [vacationActive, setVacationActive] = useState(false);
  const [vacationEnd, setVacationEnd] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    api.get<{ start_time: string; end_time: string; enabled: boolean }>("/focus/quiet-hours", { token })
      .then((res) => {
        setStartTime(res.start_time);
        setEndTime(res.end_time);
        setQuietEnabled(res.enabled);
      })
      .catch(() => {});
  }, [token]);

  const saveQuietHours = async () => {
    if (!token) return;
    setSaving(true);
    try {
      await api.put("/focus/quiet-hours", {
        start_time: startTime,
        end_time: endTime,
        enabled: quietEnabled,
      }, { token });
      setSaved("quiet");
      setTimeout(() => setSaved(null), 2000);
    } catch {}
    setSaving(false);
  };

  const toggleVacation = async () => {
    if (!token) return;
    const newActive = !vacationActive;
    try {
      await api.put("/focus/vacation", {
        active: newActive,
        end_date: vacationEnd || null,
      }, { token });
      setVacationActive(newActive);
      setSaved("vacation");
      setTimeout(() => setSaved(null), 2000);
    } catch {}
  };

  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center gap-3 mb-6 animate-fade-in">
        <Shield className="w-6 h-6 text-[var(--anchor-accent)]" />
        <h1 className="text-2xl font-bold">Focus &amp; Sustainability</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Quiet Hours */}
        <div className="glass-card p-6 animate-slide-up">
          <div className="flex items-center gap-2 mb-4">
            <Moon className="w-5 h-5 text-[#a29bfe]" />
            <h2 className="font-semibold">Quiet Hours</h2>
          </div>
          <p className="text-xs text-[var(--anchor-text-muted)] mb-4">
            No notifications will be sent during these hours.
          </p>

          <div className="flex items-center gap-3 mb-4">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={quietEnabled}
                onChange={(e) => setQuietEnabled(e.target.checked)}
                className="w-4 h-4 accent-[var(--anchor-accent)]"
              />
              <span className="text-sm">Enabled</span>
            </label>
          </div>

          <div className="grid grid-cols-2 gap-3 mb-4">
            <div>
              <label className="block text-xs text-[var(--anchor-text-muted)] mb-1">Start</label>
              <input
                type="time"
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)]"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--anchor-text-muted)] mb-1">End</label>
              <input
                type="time"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)]"
              />
            </div>
          </div>

          <button
            onClick={saveQuietHours}
            disabled={saving}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] disabled:opacity-50 transition-colors"
          >
            <Save className="w-4 h-4" />
            {saved === "quiet" ? "✓ Saved!" : "Save"}
          </button>
        </div>

        {/* Vacation Mode */}
        <div className="glass-card p-6 animate-slide-up" style={{ animationDelay: "100ms" }}>
          <div className="flex items-center gap-2 mb-4">
            <Palmtree className="w-5 h-5 text-[#00b894]" />
            <h2 className="font-semibold">Vacation Mode</h2>
          </div>
          <p className="text-xs text-[var(--anchor-text-muted)] mb-4">
            Suppress all notifications. You&apos;ll get a &quot;welcome back&quot; summary when you return.
          </p>

          <div className={`px-4 py-3 rounded-lg mb-4 text-sm font-medium ${
            vacationActive
              ? "bg-[rgba(0,184,148,0.15)] text-[#00b894]"
              : "bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-muted)]"
          }`}>
            {vacationActive ? "🏖️ Vacation mode is ON" : "Currently working"}
          </div>

          <div className="mb-4">
            <label className="block text-xs text-[var(--anchor-text-muted)] mb-1">Return date (optional)</label>
            <input
              type="date"
              value={vacationEnd}
              onChange={(e) => setVacationEnd(e.target.value)}
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)]"
            />
          </div>

          <button
            onClick={toggleVacation}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              vacationActive
                ? "bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text)] hover:bg-[var(--anchor-border)]"
                : "bg-[#00b894] text-white hover:bg-[#00a381]"
            }`}
          >
            <Palmtree className="w-4 h-4" />
            {vacationActive ? "End Vacation" : "Start Vacation"}
            {saved === "vacation" && " ✓"}
          </button>
        </div>

        {/* Cognitive Load (upcoming) */}
        <div className="glass-card p-6 animate-slide-up" style={{ animationDelay: "200ms" }}>
          <div className="flex items-center gap-2 mb-4">
            <Clock className="w-5 h-5 text-[#fdcb6e]" />
            <h2 className="font-semibold">Interruption Log</h2>
          </div>
          <p className="text-sm text-[var(--anchor-text-secondary)]">
            Track context switches and interruptions to understand your focus patterns. Coming in Phase 4.
          </p>
        </div>
      </div>
    </div>
  );
}
