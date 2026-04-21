"use client";

import { useState, useEffect, useCallback } from "react";
import { BookOpen, Plus, ChevronRight, Clock, Star, Loader2, X } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import Link from "next/link";

interface StudyTopic {
  id: string;
  title: string;
  description: string | null;
  icon: string | null;
  color: string | null;
  status: string;
  confidence: number;
  target_hours_per_week: number | null;
  needs_review: boolean;
  last_studied_at: string | null;
  parent_topic_id: string | null;
}

interface TopicProgress {
  topic_id: string;
  title: string;
  total_hours: number;
  session_count: number;
  confidence: number;
}

const STATUS_COLORS: Record<string, string> = {
  not_started: "#636378",
  in_progress: "#6c5ce7",
  review_needed: "#fdcb6e",
  mastered: "#00b894",
};

const DEFAULT_COLORS = ["#E25A1C", "#4A90D9", "#6c5ce7", "#00b894", "#e17055", "#fdcb6e"];

export default function StudyPage() {
  const { token } = useAuthStore();
  const [topics, setTopics] = useState<StudyTopic[]>([]);
  const [progress, setProgress] = useState<Record<string, TopicProgress>>({});
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);

  // Create form state
  const [newTitle, setNewTitle] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [newIcon, setNewIcon] = useState("📚");
  const [newColor, setNewColor] = useState(DEFAULT_COLORS[0]);

  const fetchTopics = useCallback(async () => {
    if (!token) return;
    try {
      const data = await api.get<StudyTopic[]>("/study/topics", { token });
      setTopics(data);

      // Fetch progress for each topic
      const progressMap: Record<string, TopicProgress> = {};
      for (const topic of data) {
        try {
          const p = await api.get<TopicProgress>(`/study/topics/${topic.id}/progress`, { token });
          progressMap[topic.id] = p;
        } catch { /* skip */ }
      }
      setProgress(progressMap);
    } catch (err) {
      console.error("Failed to fetch topics:", err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchTopics();
  }, [fetchTopics]);

  const handleCreate = async () => {
    if (!token || !newTitle.trim()) return;
    setCreating(true);
    try {
      await api.post("/study/topics", {
        title: newTitle.trim(),
        description: newDescription.trim() || null,
        icon: newIcon,
        color: newColor,
      }, { token });
      setShowCreate(false);
      setNewTitle("");
      setNewDescription("");
      await fetchTopics();
    } catch (err) {
      console.error("Create topic failed:", err);
    } finally {
      setCreating(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-[var(--anchor-accent)]" />
      </div>
    );
  }

  return (
    <div className="min-h-screen p-6 lg:p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8 animate-fade-in">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[var(--anchor-accent-glow)] flex items-center justify-center">
            <BookOpen className="w-5 h-5 text-[var(--anchor-accent)]" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">Study Library</h1>
            <p className="text-sm text-[var(--anchor-text-muted)]">
              {topics.length} topic{topics.length !== 1 ? "s" : ""} · Track what you're learning
            </p>
          </div>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-all hover:shadow-lg hover:shadow-[var(--anchor-accent-glow)]"
        >
          <Plus className="w-4 h-4" />
          New Topic
        </button>
      </div>

      {/* Topic Grid */}
      {topics.length === 0 ? (
        <div className="glass-card p-12 text-center animate-fade-in">
          <BookOpen className="w-12 h-12 mx-auto mb-4 text-[var(--anchor-text-muted)]" />
          <h3 className="text-lg font-semibold mb-2">No topics yet</h3>
          <p className="text-[var(--anchor-text-muted)] mb-4">Start tracking what you're learning</p>
          <button
            onClick={() => setShowCreate(true)}
            className="px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors"
          >
            Create your first topic
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {topics.map((topic, i) => {
            const p = progress[topic.id];
            const color = topic.color || DEFAULT_COLORS[i % DEFAULT_COLORS.length];
            const confidencePercent = ((topic.confidence || 1) / 5) * 100;
            const hours = p?.total_hours || 0;

            return (
              <Link href={`/study/${topic.id}`} key={topic.id}>
                <div
                  className="glass-card p-5 cursor-pointer animate-slide-up group"
                  style={{ animationDelay: `${i * 80}ms` }}
                >
                  {/* Top row */}
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <span className="text-2xl">{topic.icon || "📚"}</span>
                      <div>
                        <h3 className="font-semibold group-hover:text-[var(--anchor-accent)] transition-colors">
                          {topic.title}
                        </h3>
                        {topic.description && (
                          <p className="text-xs text-[var(--anchor-text-muted)] mt-0.5 line-clamp-1">
                            {topic.description}
                          </p>
                        )}
                      </div>
                    </div>
                    <span
                      className="px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap"
                      style={{ background: `${STATUS_COLORS[topic.status] || color}20`, color: STATUS_COLORS[topic.status] || color }}
                    >
                      {topic.status.replace("_", " ")}
                    </span>
                  </div>

                  {/* Confidence bar */}
                  <div className="mb-3">
                    <div className="flex items-center justify-between text-xs text-[var(--anchor-text-muted)] mb-1">
                      <span>Confidence</span>
                      <span>{topic.confidence}/5</span>
                    </div>
                    <div className="w-full h-1.5 rounded-full bg-[var(--anchor-bg-elevated)]">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{ width: `${confidencePercent}%`, background: color }}
                      />
                    </div>
                  </div>

                  {/* Stats */}
                  <div className="flex items-center justify-between text-xs text-[var(--anchor-text-muted)]">
                    <div className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      <span>{hours}h studied</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <Star className="w-3 h-3" />
                      <span>{"⭐".repeat(Math.min(topic.confidence, 5))}</span>
                    </div>
                    {topic.needs_review && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] bg-[rgba(253,203,110,0.15)] text-[#fdcb6e]">
                        Review
                      </span>
                    )}
                  </div>

                  {/* Hover arrow */}
                  <div className="flex justify-end mt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                    <ChevronRight className="w-4 h-4 text-[var(--anchor-accent)]" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="glass-card p-6 w-full max-w-md mx-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">New Study Topic</h2>
              <button onClick={() => setShowCreate(false)} className="p-1 rounded-lg hover:bg-[var(--anchor-bg-elevated)]">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">Title</label>
                <input
                  type="text"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Apache Spark"
                  className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none transition-colors"
                  autoFocus
                />
              </div>

              <div>
                <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">Description</label>
                <textarea
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  placeholder="What are you learning?"
                  rows={2}
                  className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm focus:border-[var(--anchor-accent)] focus:outline-none transition-colors resize-none"
                />
              </div>

              <div className="flex gap-4">
                <div className="flex-1">
                  <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">Icon</label>
                  <input
                    type="text"
                    value={newIcon}
                    onChange={(e) => setNewIcon(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] text-sm text-center text-xl focus:border-[var(--anchor-accent)] focus:outline-none"
                  />
                </div>
                <div className="flex-1">
                  <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">Color</label>
                  <div className="flex gap-1.5 flex-wrap">
                    {DEFAULT_COLORS.map((c) => (
                      <button
                        key={c}
                        onClick={() => setNewColor(c)}
                        className="w-7 h-7 rounded-full border-2 transition-all"
                        style={{
                          background: c,
                          borderColor: newColor === c ? "white" : "transparent",
                          transform: newColor === c ? "scale(1.1)" : "scale(1)",
                        }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <button
                onClick={handleCreate}
                disabled={!newTitle.trim() || creating}
                className="w-full py-2.5 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              >
                {creating && <Loader2 className="w-4 h-4 animate-spin" />}
                Create Topic
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
