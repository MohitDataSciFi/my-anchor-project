"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [magicLink, setMagicLink] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post<{ message: string; magic_link?: string }>("/auth/magic-link", { email });
      setSent(true);
      if (res.magic_link) setMagicLink(res.magic_link);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <div className="w-full max-w-sm animate-slide-up">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-[#6c5ce7] to-[#a29bfe] mb-4">
            <span className="text-3xl">⚓</span>
          </div>
          <h1 className="text-2xl font-bold gradient-text">Anchor</h1>
          <p className="text-sm text-[var(--anchor-text-secondary)] mt-1">Personal Work OS for Data People</p>
        </div>

        {sent ? (
          <div className="glass-card p-6 text-center">
            <p className="text-sm text-[var(--anchor-text-secondary)] mb-4">
              ✨ Magic link sent to <strong className="text-[var(--anchor-text)]">{email}</strong>
            </p>
            {magicLink && (
              <a href={magicLink} className="text-sm text-[var(--anchor-accent)] hover:underline break-all">
                Dev mode: Click here to sign in
              </a>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="glass-card p-6">
            <label className="block text-sm text-[var(--anchor-text-secondary)] mb-2">Email address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-4 py-2.5 text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none focus:border-[var(--anchor-accent)] transition-colors mb-4"
              id="login-email-input"
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] disabled:opacity-50 transition-colors"
              id="login-submit-button"
            >
              {loading ? "Sending..." : "Send Magic Link"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
