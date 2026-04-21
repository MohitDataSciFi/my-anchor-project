"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft, CheckSquare, Clock, Zap, Target, Calendar,
  Tag, GitBranch, X, Save, Trash2, Play, Pause, CheckCircle,
  AlertTriangle, Edit3,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface TaskDetail {
  id: string;
  user_id: string;
  project_id: string | null;
  parent_task_id: string | null;
  title: string;
  description: string | null;
  outcome: string;
  status: string;
  priority: number;
  energy_required: string | null;
  deadline: string | null;
  estimated_minutes: number | null;
  actual_minutes: number | null;
  tags: string[] | null;
  source_channel: string | null;
  clarified_at: string | null;
  last_touched_at: string | null;
  stale_at: string | null;
  closed_at: string | null;
  closed_reason: string | null;
  created_at: string;
  updated_at: string;
}

const STATUS_CONFIG: Record<string, { label: string; color: string; bg: string; icon: typeof CheckSquare }> = {
  todo: { label: "To Do", color: "#636378", bg: "rgba(99,99,120,0.15)", icon: CheckSquare },
  doing: { label: "In Progress", color: "#6c5ce7", bg: "rgba(108,92,231,0.15)", icon: Play },
  blocked: { label: "Blocked", color: "#e17055", bg: "rgba(225,112,85,0.15)", icon: AlertTriangle },
  done: { label: "Done", color: "#00b894", bg: "rgba(0,184,148,0.15)", icon: CheckCircle },
  parked: { label: "Parked", color: "#fdcb6e", bg: "rgba(253,203,110,0.15)", icon: Pause },
  killed: { label: "Killed", color: "#d63031", bg: "rgba(214,48,49,0.15)", icon: Trash2 },
};

const ENERGY_ICONS: Record<string, string> = {
  deep: "🧠",
  medium: "⚡",
  light: "☕",
};

export default function TaskDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { token } = useAuthStore();
  const taskId = params.id as string;

  const [task, setTask] = useState<TaskDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  // Edit form state
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editOutcome, setEditOutcome] = useState("");
  const [editPriority, setEditPriority] = useState(0);
  const [editEnergy, setEditEnergy] = useState("");
  const [editEstimate, setEditEstimate] = useState<number | "">("");

  // Close-the-loop state
  const [showClose, setShowClose] = useState(false);
  const [closeReason, setCloseReason] = useState<"done" | "killed" | "parked">("done");
  const [lessonText, setLessonText] = useState("");

  const fetchTask = async () => {
    if (!token) return;
    setLoading(true);
    try {
      const t = await api.get<TaskDetail>(`/tasks/${taskId}`, { token });
      setTask(t);
      setEditTitle(t.title);
      setEditDescription(t.description || "");
      setEditOutcome(t.outcome);
      setEditPriority(t.priority);
      setEditEnergy(t.energy_required || "medium");
      setEditEstimate(t.estimated_minutes || "");
    } catch {
      setTask(null);
    }
    setLoading(false);
  };

  useEffect(() => { fetchTask(); }, [token, taskId]);

  const updateStatus = async (newStatus: string) => {
    if (!token) return;
    try {
      await api.put(`/tasks/${taskId}`, { status: newStatus }, { token });
      fetchTask();
    } catch (err: unknown) {
      const e = err as { status?: number };
      if (e.status === 409) alert("⚠️ WIP limit reached!");
    }
  };

  const saveEdits = async () => {
    if (!token) return;
    setSaving(true);
    try {
      await api.put(`/tasks/${taskId}`, {
        title: editTitle,
        description: editDescription || null,
        outcome: editOutcome,
        priority: editPriority,
        energy_required: editEnergy,
        estimated_minutes: editEstimate || null,
      }, { token });
      setEditing(false);
      fetchTask();
    } catch {}
    setSaving(false);
  };

  const handleClose = async () => {
    if (!token) return;
    try {
      await api.post(`/tasks/${taskId}/close?reason=${closeReason}`, {
        lesson: lessonText || undefined,
        skip_reason: lessonText ? null : "quick close",
      }, { token });
      setShowClose(false);
      fetchTask();
    } catch {}
  };

  const handleDelete = async () => {
    if (!token || !confirm("Permanently delete this task?")) return;
    try {
      await api.delete(`/tasks/${taskId}`, { token });
      router.push("/tasks");
    } catch {}
  };

  if (loading) {
    return (
      <div className="min-h-screen p-6 lg:p-8 flex items-center justify-center">
        <p className="text-[var(--anchor-text-muted)] animate-pulse">Loading task...</p>
      </div>
    );
  }

  if (!task) {
    return (
      <div className="min-h-screen p-6 lg:p-8">
        <button onClick={() => router.push("/tasks")} className="flex items-center gap-2 text-sm text-[var(--anchor-text-secondary)] hover:text-[var(--anchor-text)] mb-6">
          <ArrowLeft className="w-4 h-4" /> Back to Tasks
        </button>
        <div className="glass-card p-12 text-center">
          <p className="text-[var(--anchor-text-secondary)]">Task not found.</p>
        </div>
      </div>
    );
  }

  const statusConf = STATUS_CONFIG[task.status] || STATUS_CONFIG.todo;
  const isActive = ["todo", "doing", "blocked"].includes(task.status);
  const isClosed = ["done", "killed", "parked"].includes(task.status);
  const createdAgo = formatTimeAgo(task.created_at);
  const touchedAgo = task.last_touched_at ? formatTimeAgo(task.last_touched_at) : null;

  return (
    <div className="min-h-screen p-6 lg:p-8">
      {/* Back button */}
      <button onClick={() => router.push("/tasks")} className="flex items-center gap-2 text-sm text-[var(--anchor-text-secondary)] hover:text-[var(--anchor-text)] mb-6 transition-colors animate-fade-in">
        <ArrowLeft className="w-4 h-4" /> Back to Tasks
      </button>

      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="glass-card p-6 mb-4 animate-slide-up">
          <div className="flex items-start justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: statusConf.bg }}>
                <statusConf.icon className="w-5 h-5" style={{ color: statusConf.color }} />
              </div>
              <div>
                <span className="px-2 py-0.5 rounded-full text-xs font-medium" style={{ background: statusConf.bg, color: statusConf.color }}>
                  {statusConf.label}
                </span>
                {task.stale_at && <span className="ml-2 px-2 py-0.5 rounded-full text-xs bg-[rgba(225,112,85,0.15)] text-[#e17055]">Stale</span>}
              </div>
            </div>
            <div className="flex gap-2">
              {!editing && (
                <button onClick={() => setEditing(true)} className="p-2 rounded-lg hover:bg-[var(--anchor-bg-elevated)] transition-colors" title="Edit">
                  <Edit3 className="w-4 h-4 text-[var(--anchor-text-muted)]" />
                </button>
              )}
              <button onClick={handleDelete} className="p-2 rounded-lg hover:bg-[rgba(214,48,49,0.15)] transition-colors" title="Delete">
                <Trash2 className="w-4 h-4 text-[#d63031]" />
              </button>
            </div>
          </div>

          {editing ? (
            <div className="space-y-3">
              <input value={editTitle} onChange={(e) => setEditTitle(e.target.value)} className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-lg font-bold outline-none focus:border-[var(--anchor-accent)]" />
              <textarea value={editDescription} onChange={(e) => setEditDescription(e.target.value)} placeholder="Description (optional)" className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)] h-20 resize-none" />
              <div className="flex gap-2">
                <button onClick={saveEdits} disabled={saving} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm hover:bg-[var(--anchor-accent-hover)] disabled:opacity-50">
                  <Save className="w-4 h-4" />{saving ? "Saving..." : "Save"}
                </button>
                <button onClick={() => setEditing(false)} className="px-4 py-2 rounded-lg text-sm text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)]">Cancel</button>
              </div>
            </div>
          ) : (
            <>
              <h1 className="text-xl font-bold mb-2">{task.title}</h1>
              {task.description && <p className="text-sm text-[var(--anchor-text-secondary)] mb-3">{task.description}</p>}
            </>
          )}
        </div>

        {/* Definition of Done */}
        <div className="glass-card p-5 mb-4 animate-slide-up" style={{ animationDelay: "50ms" }}>
          <div className="flex items-center gap-2 mb-2">
            <Target className="w-4 h-4 text-[var(--anchor-accent)]" />
            <h3 className="text-sm font-semibold text-[var(--anchor-accent)]">Definition of Done</h3>
          </div>
          {editing ? (
            <textarea value={editOutcome} onChange={(e) => setEditOutcome(e.target.value)} className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)] h-16 resize-none" />
          ) : (
            <p className="text-sm text-[var(--anchor-text)]">{task.outcome}</p>
          )}
        </div>

        {/* Metadata Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          {[
            { label: "Priority", value: `P${task.priority}`, icon: Zap, color: task.priority >= 3 ? "#e17055" : "#636378" },
            { label: "Energy", value: task.energy_required ? `${ENERGY_ICONS[task.energy_required] || ""} ${task.energy_required}` : "—", icon: Zap, color: "#a29bfe" },
            { label: "Estimate", value: task.estimated_minutes ? `${task.estimated_minutes}m` : "—", icon: Clock, color: "#74b9ff" },
            { label: "Actual", value: task.actual_minutes ? `${task.actual_minutes}m` : "—", icon: Clock, color: "#00b894" },
          ].map((item, i) => (
            <div key={item.label} className="glass-card p-3 animate-slide-up" style={{ animationDelay: `${100 + i * 30}ms` }}>
              <span className="text-[10px] uppercase tracking-wider text-[var(--anchor-text-muted)]">{item.label}</span>
              <p className="text-sm font-semibold mt-0.5" style={{ color: item.color }}>{item.value}</p>
            </div>
          ))}
        </div>

        {/* Tags */}
        {task.tags && task.tags.length > 0 && (
          <div className="glass-card p-4 mb-4 animate-slide-up" style={{ animationDelay: "200ms" }}>
            <div className="flex items-center gap-2 mb-2">
              <Tag className="w-4 h-4 text-[var(--anchor-text-muted)]" />
              <span className="text-xs text-[var(--anchor-text-muted)]">Tags</span>
            </div>
            <div className="flex gap-1.5 flex-wrap">
              {task.tags.map((tag) => (
                <span key={tag} className="px-2 py-0.5 rounded-full text-xs bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-secondary)]">#{tag}</span>
              ))}
            </div>
          </div>
        )}

        {/* Timeline */}
        <div className="glass-card p-4 mb-4 animate-slide-up" style={{ animationDelay: "250ms" }}>
          <div className="flex items-center gap-2 mb-3">
            <Calendar className="w-4 h-4 text-[var(--anchor-text-muted)]" />
            <span className="text-xs text-[var(--anchor-text-muted)]">Timeline</span>
          </div>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-[var(--anchor-text-muted)]">Created</span>
              <span>{new Date(task.created_at).toLocaleDateString()} ({createdAgo})</span>
            </div>
            {touchedAgo && (
              <div className="flex justify-between">
                <span className="text-[var(--anchor-text-muted)]">Last touched</span>
                <span>{touchedAgo}</span>
              </div>
            )}
            {task.deadline && (
              <div className="flex justify-between">
                <span className="text-[var(--anchor-text-muted)]">Deadline</span>
                <span className="text-[#e17055]">{new Date(task.deadline).toLocaleDateString()}</span>
              </div>
            )}
            {task.closed_at && (
              <div className="flex justify-between">
                <span className="text-[var(--anchor-text-muted)]">Closed</span>
                <span className="text-[#00b894]">{new Date(task.closed_at).toLocaleDateString()} — {task.closed_reason}</span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-[var(--anchor-text-muted)]">Source</span>
              <span>{task.source_channel || "web"}</span>
            </div>
          </div>
        </div>

        {/* Action Bar */}
        {isActive && (
          <div className="glass-card p-4 animate-slide-up" style={{ animationDelay: "300ms" }}>
            <div className="flex gap-2 flex-wrap">
              {task.status === "todo" && (
                <button onClick={() => updateStatus("doing")} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
                  <Play className="w-4 h-4" /> Start Working
                </button>
              )}
              {task.status === "doing" && (
                <>
                  <button onClick={() => { setCloseReason("done"); setShowClose(true); }} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[#00b894] text-white text-sm font-medium hover:bg-[#00a381] transition-colors">
                    <CheckCircle className="w-4 h-4" /> Mark Done
                  </button>
                  <button onClick={() => updateStatus("blocked")} className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-[#e17055] bg-[rgba(225,112,85,0.1)] hover:bg-[rgba(225,112,85,0.2)] transition-colors">
                    <AlertTriangle className="w-4 h-4" /> Blocked
                  </button>
                </>
              )}
              {task.status === "blocked" && (
                <button onClick={() => updateStatus("doing")} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
                  <Play className="w-4 h-4" /> Unblock
                </button>
              )}
              <button onClick={() => { setCloseReason("parked"); setShowClose(true); }} className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)] transition-colors">
                <Pause className="w-4 h-4" /> Park
              </button>
              <button onClick={() => { setCloseReason("killed"); setShowClose(true); }} className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)] transition-colors">
                <X className="w-4 h-4" /> Kill
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Close-the-Loop Modal */}
      {showClose && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setShowClose(false)} />
          <div className="relative w-full max-w-md glass-card p-6 animate-slide-up border-[var(--anchor-accent)] border">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-[var(--anchor-accent)]">🔄 Close-the-Loop</h3>
              <button onClick={() => setShowClose(false)} className="p-1 hover:bg-[var(--anchor-bg-elevated)] rounded"><X className="w-4 h-4" /></button>
            </div>
            <p className="text-sm mb-1 font-medium">{task.title}</p>
            <p className="text-xs text-[var(--anchor-text-muted)] mb-4">Closing as: <span className="capitalize text-[var(--anchor-text-secondary)]">{closeReason}</span></p>

            <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">What did you learn?</label>
            <textarea value={lessonText} onChange={(e) => setLessonText(e.target.value)}
              placeholder="e.g., 'Broadcast joins outperform salted joins for skewed data below 2GB...'"
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)] resize-none h-24 mb-4" autoFocus />

            <div className="flex gap-2">
              <button onClick={handleClose} className="flex-1 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
                Close &amp; Record Lesson
              </button>
              <button onClick={() => { setLessonText(""); handleClose(); }} className="px-3 py-2 rounded-lg text-xs text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)]">
                Skip
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


function formatTimeAgo(dateStr: string): string {
  const now = Date.now();
  const then = new Date(dateStr).getTime();
  const diff = now - then;
  const mins = Math.floor(diff / 60000);
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return `${Math.floor(days / 7)}w ago`;
}
