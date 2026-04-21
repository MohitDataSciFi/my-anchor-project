"use client";

import { useEffect, useState } from "react";
import { Settings } from "lucide-react";
import { api } from "@/lib/api";

interface KeyInfo {
  key_hash: string;
  status: string;
  indicator: string;
  tokens_today: number;
  errors_today: number;
  last_used_at: string | null;
}

interface ProviderInfo {
  provider: string;
  total_keys: number;
  active_keys: number;
  cooling_keys: number;
  dead_keys: number;
  capped_keys: number;
  total_tokens_today: number;
  keys: KeyInfo[];
}

export default function LLMSettingsPage() {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // In dev, we'll show mock data since auth isn't connected yet
    setProviders([
      {
        provider: "groq", total_keys: 10, active_keys: 10, cooling_keys: 0, dead_keys: 0, capped_keys: 0,
        total_tokens_today: 0,
        keys: Array.from({ length: 10 }, (_, i) => ({
          key_hash: `groq_key_${i}`, status: "active", indicator: "🟢",
          tokens_today: 0, errors_today: 0, last_used_at: null,
        })),
      },
      {
        provider: "deepseek", total_keys: 1, active_keys: 1, cooling_keys: 0, dead_keys: 0, capped_keys: 0,
        total_tokens_today: 0,
        keys: [{ key_hash: "deepseek_0", status: "active", indicator: "🟢", tokens_today: 0, errors_today: 0, last_used_at: null }],
      },
      {
        provider: "gemini", total_keys: 1, active_keys: 1, cooling_keys: 0, dead_keys: 0, capped_keys: 0,
        total_tokens_today: 0,
        keys: [{ key_hash: "gemini_0", status: "active", indicator: "🟢", tokens_today: 0, errors_today: 0, last_used_at: null }],
      },
    ]);
    setLoading(false);
  }, []);

  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center gap-3 mb-6 animate-fade-in">
        <Settings className="w-6 h-6 text-[var(--anchor-accent)]" />
        <h1 className="text-2xl font-bold">LLM Key Health</h1>
      </div>

      {loading ? (
        <p className="text-[var(--anchor-text-muted)]">Loading...</p>
      ) : (
        <div className="space-y-6">
          {providers.map((prov, pi) => (
            <div key={prov.provider} className="glass-card p-5 animate-slide-up" style={{ animationDelay: `${pi * 100}ms` }}>
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-lg capitalize">{prov.provider}</h3>
                <div className="flex gap-3 text-xs text-[var(--anchor-text-secondary)]">
                  <span>🟢 {prov.active_keys}</span>
                  <span>🟡 {prov.cooling_keys}</span>
                  <span>🔴 {prov.dead_keys}</span>
                  <span>⚫ {prov.capped_keys}</span>
                </div>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-2">
                {prov.keys.map((key) => (
                  <div key={key.key_hash} className="px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border-subtle)]">
                    <div className="flex items-center gap-1.5 mb-1">
                      <span>{key.indicator}</span>
                      <span className="text-xs font-mono text-[var(--anchor-text-muted)] truncate">{key.key_hash}</span>
                    </div>
                    <div className="text-xs text-[var(--anchor-text-muted)]">
                      {key.tokens_today.toLocaleString()} tokens
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
