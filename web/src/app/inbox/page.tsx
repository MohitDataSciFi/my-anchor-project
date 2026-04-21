"use client";

import { useEffect, useState } from "react";
import { Inbox as InboxIcon, MessageSquare, ArrowRight, CheckCircle, X } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface CaptureItem {
  id: string;
  raw_text: string | null;
  channel: string | null;
  resolved_entity_type: string | null;
  clarified: boolean;
  created_at: string;
}

interface ClarifyResult {
  ai_message: string;
  extraction: Record<string, unknown> | null;
  is_complete: boolean;
  conversation_history: Record<string, unknown>[];
}

export default function InboxPage() {
  const { token } = useAuthStore();
  const [captures, setCaptures] = useState<CaptureItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [unclarifiedCount, setUnclarifiedCount] = useState(0);

  // Clarifier state
  const [activeCaptureId, setActiveCaptureId] = useState<string | null>(null);
  const [activeRawText, setActiveRawText] = useState("");
  const [chatMessages, setChatMessages] = useState<{ role: string; content: string }[]>([]);
  const [convHistory, setConvHistory] = useState<Record<string, unknown>[]>([]);
  const [extraction, setExtraction] = useState<Record<string, unknown> | null>(null);
  const [userInput, setUserInput] = useState("");
  const [clarifying, setClarifying] = useState(false);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api.get<{ items: CaptureItem[]; unclarified_count: number }>("/captures/inbox", { token })
      .then((res) => {
        setCaptures(res.items);
        setUnclarifiedCount(res.unclarified_count);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [token]);

  const startClarify = async (capture: CaptureItem) => {
    if (!token) return;
    setActiveCaptureId(capture.id);
    setActiveRawText(capture.raw_text || "");
    setChatMessages([{ role: "user", content: capture.raw_text || "" }]);
    setExtraction(null);
    setClarifying(true);

    try {
      const res = await api.post<ClarifyResult>("/clarifier/start", {
        raw_text: capture.raw_text,
      }, { token });

      setChatMessages((prev) => [...prev, { role: "assistant", content: res.ai_message }]);
      setConvHistory(res.conversation_history);
      if (res.is_complete && res.extraction) {
        setExtraction(res.extraction);
      }
    } catch {
      setChatMessages((prev) => [...prev, { role: "assistant", content: "Sorry, I couldn't process that. Please try again." }]);
    } finally {
      setClarifying(false);
    }
  };

  const sendResponse = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userInput.trim() || !token || clarifying) return;

    const msg = userInput;
    setUserInput("");
    setChatMessages((prev) => [...prev, { role: "user", content: msg }]);
    setClarifying(true);

    try {
      const res = await api.post<ClarifyResult>("/clarifier/respond", {
        user_response: msg,
        conversation_history: convHistory,
      }, { token });

      setChatMessages((prev) => [...prev, { role: "assistant", content: res.ai_message }]);
      setConvHistory(res.conversation_history);
      if (res.is_complete && res.extraction) {
        setExtraction(res.extraction);
      }
    } catch {
      setChatMessages((prev) => [...prev, { role: "assistant", content: "Error — please try again." }]);
    } finally {
      setClarifying(false);
    }
  };

  const createTaskFromExtraction = async () => {
    if (!extraction || !token) return;
    try {
      await api.post("/tasks", {
        title: extraction.title,
        outcome: extraction.outcome,
        energy_required: extraction.energy_required,
        deadline: extraction.deadline,
        estimated_minutes: extraction.estimated_minutes,
        tags: extraction.suggested_tags,
        source_channel: "web",
      }, { token });

      // Remove from inbox
      setCaptures((prev) => prev.filter((c) => c.id !== activeCaptureId));
      setUnclarifiedCount((prev) => prev - 1);
      closeClarifier();
    } catch {
      alert("Failed to create task");
    }
  };

  const closeClarifier = () => {
    setActiveCaptureId(null);
    setChatMessages([]);
    setConvHistory([]);
    setExtraction(null);
    setUserInput("");
  };

  // Clarifier Chat View
  if (activeCaptureId) {
    return (
      <div className="min-h-screen p-6 lg:p-8 flex flex-col">
        <div className="flex items-center justify-between mb-4 animate-fade-in">
          <div className="flex items-center gap-3">
            <MessageSquare className="w-6 h-6 text-[var(--anchor-accent)]" />
            <h1 className="text-xl font-bold">Clarifier</h1>
          </div>
          <button onClick={closeClarifier} className="p-2 rounded-lg hover:bg-[var(--anchor-bg-elevated)] transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Chat Messages */}
        <div className="flex-1 space-y-4 mb-4 overflow-y-auto">
          {chatMessages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"} animate-slide-up`}>
              <div className={`max-w-[80%] px-4 py-3 rounded-xl text-sm ${
                msg.role === "user"
                  ? "bg-[var(--anchor-accent)] text-white rounded-br-sm"
                  : "glass-card rounded-bl-sm"
              }`}>
                <p className="whitespace-pre-wrap">{msg.content}</p>
              </div>
            </div>
          ))}
          {clarifying && (
            <div className="flex justify-start animate-slide-up">
              <div className="glass-card px-4 py-3 rounded-xl rounded-bl-sm">
                <span className="text-sm text-[var(--anchor-text-muted)] animate-pulse">Thinking...</span>
              </div>
            </div>
          )}
        </div>

        {/* Extraction Preview */}
        {extraction && (
          <div className="glass-card p-4 mb-4 animate-slide-up border-[var(--anchor-accent)] border">
            <h3 className="text-sm font-semibold mb-2 text-[var(--anchor-accent)]">📋 Task Ready to Create</h3>
            <div className="space-y-1 text-sm">
              <p><span className="text-[var(--anchor-text-muted)]">Title:</span> {String(extraction.title)}</p>
              <p><span className="text-[var(--anchor-text-muted)]">DoD:</span> {String(extraction.outcome)}</p>
              {extraction.energy_required ? <p><span className="text-[var(--anchor-text-muted)]">Energy:</span> {String(extraction.energy_required)}</p> : null}
              {extraction.first_sub_task ? <p><span className="text-[var(--anchor-text-muted)]">First step:</span> {String(extraction.first_sub_task)}</p> : null}
            </div>
            <button
              onClick={createTaskFromExtraction}
              className="mt-3 w-full py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors flex items-center justify-center gap-2"
            >
              <CheckCircle className="w-4 h-4" />
              Create Task
            </button>
          </div>
        )}

        {/* Input */}
        {!extraction && (
          <form onSubmit={sendResponse} className="glass-card flex items-center gap-3 px-4 py-3">
            <input
              type="text"
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              placeholder="Reply to clarify..."
              className="flex-1 bg-transparent text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none"
              disabled={clarifying}
              autoFocus
            />
            <button type="submit" disabled={clarifying} className="p-1.5 rounded-lg bg-[var(--anchor-accent)] text-white hover:bg-[var(--anchor-accent-hover)] transition-colors disabled:opacity-50">
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        )}
      </div>
    );
  }

  // Inbox List View
  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center gap-3 mb-6 animate-fade-in">
        <InboxIcon className="w-6 h-6 text-[var(--anchor-accent)]" />
        <h1 className="text-2xl font-bold">Inbox</h1>
        <span className="px-2 py-0.5 rounded-full text-xs bg-[var(--anchor-accent-glow)] text-[var(--anchor-accent)]">
          {unclarifiedCount} unclarified
        </span>
      </div>

      {loading ? (
        <p className="text-[var(--anchor-text-muted)] animate-pulse">Loading...</p>
      ) : captures.length === 0 ? (
        <div className="glass-card p-12 text-center animate-slide-up">
          <InboxIcon className="w-12 h-12 text-[var(--anchor-text-muted)] mx-auto mb-4" />
          <h3 className="text-lg font-medium mb-2">Inbox Zero 🎉</h3>
          <p className="text-sm text-[var(--anchor-text-secondary)]">
            {token ? "All captures clarified. Use quick-capture on the Home page to add new items." : "Sign in to view your inbox."}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {captures.map((capture, i) => (
            <div
              key={capture.id}
              onClick={() => startClarify(capture)}
              className="glass-card p-4 flex items-center gap-4 cursor-pointer animate-slide-up"
              style={{ animationDelay: `${i * 50}ms` }}
            >
              <div className="w-8 h-8 rounded-lg bg-[var(--anchor-bg-elevated)] flex items-center justify-center text-sm">
                {capture.resolved_entity_type === "task" ? "📋" :
                 capture.resolved_entity_type === "note" ? "📝" :
                 capture.resolved_entity_type === "bug" ? "🐛" :
                 capture.resolved_entity_type === "question" ? "❓" :
                 capture.resolved_entity_type === "reading" ? "📚" : "💭"}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{capture.raw_text}</p>
                <p className="text-xs text-[var(--anchor-text-muted)] mt-0.5">
                  {capture.channel} · {new Date(capture.created_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-2">
                {capture.resolved_entity_type && (
                  <span className="px-2 py-0.5 rounded-full text-xs bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-secondary)]">
                    {capture.resolved_entity_type}
                  </span>
                )}
                <ArrowRight className="w-4 h-4 text-[var(--anchor-text-muted)]" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
