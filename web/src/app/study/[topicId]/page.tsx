"use client";

import { useState, useEffect, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft, BookOpen, Plus, Clock, Star, Play, Pause, Square,
  Edit3, Trash2, ChevronRight, Loader2, X, FileText, Code, AlertTriangle,
  HelpCircle, Link as LinkIcon,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface StudyTopic {
  id: string;
  title: string;
  description: string | null;
  icon: string | null;
  color: string | null;
  status: string;
  confidence: number;
  parent_topic_id: string | null;
  needs_review: boolean;
  last_studied_at: string | null;
}

interface ContentBlock {
  id: string;
  topic_id: string;
  block_type: string;
  title: string | null;
  content_md: string | null;
  source_url: string | null;
  position: number;
}

interface StudySession {
  id: string;
  topic_id: string;
  started_at: string;
  ended_at: string | null;
  duration_minutes: number | null;
  mode: string;
  notes: string | null;
  manual_entry: boolean;
}

interface TopicProgress {
  topic_id: string;
  title: string;
  total_hours: number;
  session_count: number;
  confidence: number;
  children: TopicProgress[];
}

const BLOCK_ICONS: Record<string, React.ReactNode> = {
  concept: <FileText className="w-4 h-4" />,
  code: <Code className="w-4 h-4" />,
  gotcha: <AlertTriangle className="w-4 h-4" />,
  question: <HelpCircle className="w-4 h-4" />,
  resource: <LinkIcon className="w-4 h-4" />,
};

const BLOCK_COLORS: Record<string, string> = {
  concept: "#6c5ce7",
  code: "#00b894",
  gotcha: "#e17055",
  question: "#fdcb6e",
  resource: "#74b9ff",
};

const MODE_LABELS: Record<string, string> = {
  reading: "📖 Reading",
  watching: "🎥 Watching",
  practicing: "💻 Practicing",
  reviewing: "🔁 Reviewing",
  project: "🏗️ Project",
};

export default function TopicDetailPage() {
  const params = useParams();
  const router = useRouter();
  const topicId = params.topicId as string;
  const { token } = useAuthStore();

  const [topic, setTopic] = useState<StudyTopic | null>(null);
  const [children, setChildren] = useState<StudyTopic[]>([]);
  const [progress, setProgress] = useState<TopicProgress | null>(null);
  const [sessions, setSessions] = useState<StudySession[]>([]);
  const [loading, setLoading] = useState(true);

  // Timer state
  const [activeSession, setActiveSession] = useState<StudySession | null>(null);
  const [timerSeconds, setTimerSeconds] = useState(0);
  const [timerMode, setTimerMode] = useState("reading");
  const [showTimer, setShowTimer] = useState(false);

  // Create sub-topic modal
  const [showCreateChild, setShowCreateChild] = useState(false);
  const [childTitle, setChildTitle] = useState("");
  const [childIcon, setChildIcon] = useState("📝");

  // Add content modal
  const [showAddContent, setShowAddContent] = useState(false);
  const [contentType, setContentType] = useState("concept");
  const [contentTitle, setContentTitle] = useState("");
  const [contentMd, setContentMd] = useState("");
  const [contentUrl, setContentUrl] = useState("");

  const fetchTopic = useCallback(async () => {
    if (!token || !topicId) return;
    try {
      const [t, childList, prog, sess] = await Promise.all([
        api.get<StudyTopic>(`/study/topics/${topicId}`, { token }),
        api.get<StudyTopic[]>(`/study/topics?parent_id=${topicId}`, { token }),
        api.get<TopicProgress>(`/study/topics/${topicId}/progress`, { token }),
        api.get<StudySession[]>(`/study/sessions?topic_id=${topicId}`, { token }),
      ]);
      setTopic(t);
      setChildren(childList);
      setProgress(prog);
      setSessions(sess);
    } catch (err) {
      console.error("Failed to fetch topic:", err);
    } finally {
      setLoading(false);
    }
  }, [token, topicId]);

  useEffect(() => { fetchTopic(); }, [fetchTopic]);

  // Timer tick
  useEffect(() => {
    if (!activeSession) return;
    const interval = setInterval(() => setTimerSeconds((s) => s + 1), 1000);
    return () => clearInterval(interval);
  }, [activeSession]);

  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = secs % 60;
    return h > 0
      ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
      : `${m}:${String(s).padStart(2, "0")}`;
  };

  const startSession = async () => {
    if (!token) return;
    try {
      const session = await api.post<StudySession>("/study/sessions/start", {
        topic_id: topicId,
        mode: timerMode,
      }, { token });
      setActiveSession(session);
      setTimerSeconds(0);
      setShowTimer(true);
    } catch (err) {
      console.error("Start session failed:", err);
    }
  };

  const stopSession = async () => {
    if (!token || !activeSession) return;
    try {
      await api.post(`/study/sessions/${activeSession.id}/stop`, {}, { token });
      setActiveSession(null);
      setTimerSeconds(0);
      setShowTimer(false);
      await fetchTopic();
    } catch (err) {
      console.error("Stop session failed:", err);
    }
  };

  const createChild = async () => {
    if (!token || !childTitle.trim()) return;
    try {
      await api.post("/study/topics", {
        title: childTitle.trim(),
        parent_topic_id: topicId,
        icon: childIcon,
        color: topic?.color,
      }, { token });
      setShowCreateChild(false);
      setChildTitle("");
      await fetchTopic();
    } catch (err) {
      console.error("Create sub-topic failed:", err);
    }
  };

  const addContent = async () => {
    if (!token || !contentTitle.trim()) return;
    try {
      await api.post(`/study/topics/${topicId}/content`, {
        block_type: contentType,
        title: contentTitle.trim(),
        content_md: contentMd.trim() || null,
        source_url: contentUrl.trim() || null,
      }, { token });
      setShowAddContent(false);
      setContentTitle("");
      setContentMd("");
      setContentUrl("");
      await fetchTopic();
    } catch (err) {
      console.error("Add content failed:", err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-[var(--anchor-accent)]" />
      </div>
    );
  }

  if (!topic) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-[var(--anchor-text-muted)]">Topic not found</p>
      </div>
    );
  }

  const color = topic.color || "#6c5ce7";

  return (
    <div className="min-h-screen p-6 lg:p-8">
      {/* Back + Header */}
      <div className="animate-fade-in">
        <button
          onClick={() => topic.parent_topic_id ? router.push(`/study/${topic.parent_topic_id}`) : router.push("/study")}
          className="flex items-center gap-1 text-sm text-[var(--anchor-text-muted)] hover:text-[var(--anchor-text)] mb-4 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" /> Back
        </button>

        <div className="flex items-start justify-between mb-6">
          <div className="flex items-center gap-4">
            <span className="text-4xl">{topic.icon || "📚"}</span>
            <div>
              <h1 className="text-2xl font-bold">{topic.title}</h1>
              {topic.description && (
                <p className="text-sm text-[var(--anchor-text-muted)] mt-1">{topic.description}</p>
              )}
              <div className="flex items-center gap-3 mt-2 text-xs text-[var(--anchor-text-muted)]">
                <span className="px-2 py-0.5 rounded-full" style={{ background: `${color}20`, color }}>
                  {topic.status.replace("_", " ")}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="w-3 h-3" /> {progress?.total_hours || 0}h
                </span>
                <span className="flex items-center gap-1">
                  <Star className="w-3 h-3" /> {topic.confidence}/5
                </span>
              </div>
            </div>
          </div>

          {/* Timer controls */}
          <div className="flex items-center gap-2">
            {!activeSession ? (
              <div className="flex items-center gap-2">
                <select
                  value={timerMode}
                  onChange={(e) => setTimerMode(e.target.value)}
                  className="px-2 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-xs focus:outline-none"
                >
                  {Object.entries(MODE_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>{v}</option>
                  ))}
                </select>
                <button
                  onClick={startSession}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[var(--anchor-success)] text-white text-sm font-medium hover:brightness-110 transition-all"
                >
                  <Play className="w-4 h-4" /> Start
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-3">
                <div className="px-4 py-2 rounded-xl glass-card text-lg font-mono font-bold" style={{ color }}>
                  {formatTime(timerSeconds)}
                </div>
                <button
                  onClick={stopSession}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[var(--anchor-danger)] text-white text-sm font-medium hover:brightness-110 transition-all"
                >
                  <Square className="w-4 h-4" /> Stop
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Sub-topics */}
      <div className="mb-8 animate-slide-up" style={{ animationDelay: "100ms" }}>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-[var(--anchor-text-secondary)] uppercase tracking-wider">
            Sub-topics ({children.length})
          </h2>
          <button
            onClick={() => setShowCreateChild(true)}
            className="flex items-center gap-1 text-xs text-[var(--anchor-accent)] hover:text-[var(--anchor-accent-hover)] transition-colors"
          >
            <Plus className="w-3 h-3" /> Add
          </button>
        </div>

        {children.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {children.map((child) => (
              <button
                key={child.id}
                onClick={() => router.push(`/study/${child.id}`)}
                className="glass-card p-4 text-left group flex items-center justify-between"
              >
                <div className="flex items-center gap-3">
                  <span className="text-lg">{child.icon || "📝"}</span>
                  <div>
                    <h3 className="text-sm font-medium group-hover:text-[var(--anchor-accent)] transition-colors">
                      {child.title}
                    </h3>
                    <span className="text-xs text-[var(--anchor-text-muted)]">
                      Confidence: {child.confidence}/5
                    </span>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-[var(--anchor-text-muted)] group-hover:text-[var(--anchor-accent)] transition-colors" />
              </button>
            ))}
          </div>
        ) : (
          <div className="glass-card p-6 text-center text-sm text-[var(--anchor-text-muted)]">
            No sub-topics yet. Break this topic into sub-topics for better tracking.
          </div>
        )}
      </div>

      {/* Recent Sessions */}
      <div className="mb-8 animate-slide-up" style={{ animationDelay: "200ms" }}>
        <h2 className="text-sm font-semibold text-[var(--anchor-text-secondary)] uppercase tracking-wider mb-3">
          Recent Sessions ({sessions.length})
        </h2>
        {sessions.length > 0 ? (
          <div className="space-y-2">
            {sessions.slice(0, 5).map((s) => (
              <div key={s.id} className="glass-card px-4 py-3 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-sm">{MODE_LABELS[s.mode] || s.mode}</span>
                  <span className="text-xs text-[var(--anchor-text-muted)]">
                    {new Date(s.started_at).toLocaleDateString()}
                  </span>
                  {s.manual_entry && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-muted)]">
                      manual
                    </span>
                  )}
                </div>
                <span className="text-sm font-mono" style={{ color }}>
                  {s.duration_minutes ? `${s.duration_minutes}min` : "In progress..."}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="glass-card p-6 text-center text-sm text-[var(--anchor-text-muted)]">
            No sessions yet. Start studying to log time.
          </div>
        )}
      </div>

      {/* Floating Timer Overlay */}
      {activeSession && showTimer && (
        <div className="fixed bottom-6 right-6 z-50 animate-slide-up">
          <div className="glass-card p-4 flex items-center gap-4 shadow-2xl" style={{ borderColor: color }}>
            <div className="w-3 h-3 rounded-full animate-pulse" style={{ background: color }} />
            <div>
              <p className="text-xs text-[var(--anchor-text-muted)]">Studying: {topic.title}</p>
              <p className="text-xl font-mono font-bold" style={{ color }}>
                {formatTime(timerSeconds)}
              </p>
            </div>
            <button
              onClick={stopSession}
              className="p-2 rounded-lg bg-[var(--anchor-danger)] text-white hover:brightness-110 transition-all"
            >
              <Square className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Create Sub-topic Modal */}
      {showCreateChild && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="glass-card p-6 w-full max-w-sm mx-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">New Sub-topic</h2>
              <button onClick={() => setShowCreateChild(false)} className="p-1 rounded-lg hover:bg-[var(--anchor-bg-elevated)]">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-3">
              <input
                type="text"
                value={childTitle}
                onChange={(e) => setChildTitle(e.target.value)}
                placeholder="Sub-topic title"
                className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none"
                autoFocus
              />
              <input
                type="text"
                value={childIcon}
                onChange={(e) => setChildIcon(e.target.value)}
                className="w-20 px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm text-center text-xl focus:border-[var(--anchor-accent)] focus:outline-none"
              />
              <button
                onClick={createChild}
                disabled={!childTitle.trim()}
                className="w-full py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors disabled:opacity-50"
              >
                Create
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Add Content Modal */}
      {showAddContent && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="glass-card p-6 w-full max-w-lg mx-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Add Content Block</h2>
              <button onClick={() => setShowAddContent(false)} className="p-1 rounded-lg hover:bg-[var(--anchor-bg-elevated)]">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-3">
              <div className="flex gap-2">
                {Object.entries(BLOCK_ICONS).map(([type, icon]) => (
                  <button
                    key={type}
                    onClick={() => setContentType(type)}
                    className="px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all"
                    style={{
                      background: contentType === type ? `${BLOCK_COLORS[type]}20` : "var(--anchor-bg-elevated)",
                      color: contentType === type ? BLOCK_COLORS[type] : "var(--anchor-text-muted)",
                      borderWidth: 1,
                      borderColor: contentType === type ? BLOCK_COLORS[type] : "var(--anchor-border)",
                    }}
                  >
                    {icon} {type}
                  </button>
                ))}
              </div>
              <input
                type="text"
                value={contentTitle}
                onChange={(e) => setContentTitle(e.target.value)}
                placeholder="Block title"
                className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none"
                autoFocus
              />
              <textarea
                value={contentMd}
                onChange={(e) => setContentMd(e.target.value)}
                placeholder="Content (markdown)"
                rows={4}
                className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none font-mono resize-none"
              />
              <input
                type="url"
                value={contentUrl}
                onChange={(e) => setContentUrl(e.target.value)}
                placeholder="Source URL (optional)"
                className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none"
              />
              <button
                onClick={addContent}
                disabled={!contentTitle.trim()}
                className="w-full py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors disabled:opacity-50"
              >
                Add Block
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
