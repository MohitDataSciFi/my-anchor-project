"use client";

import { useEffect, useState } from "react";
import { MessageSquare, Sparkles, Save } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface StandupData {
  id: string;
  date: string;
  yesterday_md: string | null;
  today_md: string | null;
  blockers_md: string | null;
  ai_prompt: string | null;
}

export default function StandupPage() {
  const { token } = useAuthStore();
  const [data, setData] = useState<StandupData | null>(null);
  const [yesterday, setYesterday] = useState("");
  const [today, setToday] = useState("");
  const [blockers, setBlockers] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api.get<StandupData>("/standups/today", { token })
      .then((res) => {
        setData(res);
        setYesterday(res.yesterday_md || "");
        setToday(res.today_md || "");
        setBlockers(res.blockers_md || "");
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [token]);

  const handleSave = async () => {
    if (!token) return;
    setSaving(true);
    try {
      await api.put("/standups/today", {
        yesterday_md: yesterday,
        today_md: today,
        blockers_md: blockers,
      }, { token });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch {}
    setSaving(false);
  };

  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center gap-3 mb-6 animate-fade-in">
        <MessageSquare className="w-6 h-6 text-[var(--anchor-accent)]" />
        <h1 className="text-2xl font-bold">Daily Standup</h1>
        {data && <span className="text-sm text-[var(--anchor-text-muted)]">{data.date}</span>}
      </div>

      {/* AI Prompt */}
      {data?.ai_prompt && (
        <div className="glass-card p-4 mb-6 border-[var(--anchor-accent)]/30 border animate-slide-up">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="w-4 h-4 text-[var(--anchor-accent)]" />
            <span className="text-xs font-medium text-[var(--anchor-accent)]">AI Standup Prompt</span>
          </div>
          <p className="text-sm text-[var(--anchor-text-secondary)] whitespace-pre-wrap">{data.ai_prompt}</p>
        </div>
      )}

      {loading ? (
        <p className="text-[var(--anchor-text-muted)] animate-pulse">Loading...</p>
      ) : (
        <div className="space-y-5 animate-slide-up">
          {[
            { label: "What did you do yesterday?", value: yesterday, setter: setYesterday },
            { label: "What will you do today?", value: today, setter: setToday },
            { label: "Any blockers?", value: blockers, setter: setBlockers },
          ].map((field) => (
            <div key={field.label}>
              <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1.5 font-medium">{field.label}</label>
              <textarea
                value={field.value}
                onChange={(e) => field.setter(e.target.value)}
                className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2.5 text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none focus:border-[var(--anchor-accent)] transition-colors resize-none h-24"
                placeholder="Type your response..."
              />
            </div>
          ))}

          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 px-6 py-2.5 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] disabled:opacity-50 transition-colors"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : saved ? "✓ Saved!" : "Save Standup"}
          </button>
        </div>
      )}
    </div>
  );
}
