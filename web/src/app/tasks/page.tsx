"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckSquare, Plus, X, AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface TaskItem {
  id: string;
  title: string;
  outcome: string;
  status: string;
  priority: number;
  energy_required: string | null;
  tags: string[] | null;
  deadline: string | null;
  created_at: string;
}

const STATUS_COLORS: Record<string, string> = {
  doing: "badge-doing",
  blocked: "badge-blocked",
  todo: "badge-todo",
  done: "badge-done",
  parked: "badge-parked",
  killed: "badge-killed",
};

const STATUS_TABS = ["all", "todo", "doing", "blocked", "done", "parked", "killed"];

export default function TasksPage() {
  const router = useRouter();
  const { token } = useAuthStore();
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [total, setTotal] = useState(0);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(false);
  const [showCreate, setShowCreate] = useState(false);

  // Close-the-loop state
  const [closingTask, setClosingTask] = useState<TaskItem | null>(null);
  const [lessonText, setLessonText] = useState("");
  const [closeReason, setCloseReason] = useState<"done" | "killed" | "parked">("done");

  // Create task state
  const [newTitle, setNewTitle] = useState("");
  const [newOutcome, setNewOutcome] = useState("");
  const [newEnergy, setNewEnergy] = useState("medium");

  const fetchTasks = async () => {
    if (!token) return;
    setLoading(true);
    const params = filter === "all" ? "" : `?status=${filter}`;
    try {
      const res = await api.get<{ items: TaskItem[]; total: number }>(`/tasks${params}`, { token });
      setTasks(res.items);
      setTotal(res.total);
    } catch {}
    setLoading(false);
  };

  useEffect(() => { fetchTasks(); }, [token, filter]);

  const updateStatus = async (taskId: string, newStatus: string) => {
    if (!token) return;
    try {
      await api.put(`/tasks/${taskId}`, { status: newStatus }, { token });
      fetchTasks();
    } catch (err: unknown) {
      const e = err as { status?: number };
      if (e.status === 409) {
        alert("⚠️ WIP limit reached! Finish or park a task before starting another.");
      }
    }
  };

  const handleClose = async () => {
    if (!closingTask || !token) return;
    try {
      await api.post(`/tasks/${closingTask.id}/close?reason=${closeReason}`, {
        lesson: lessonText,
        skip_reason: lessonText ? null : "quick close",
      }, { token });
      setClosingTask(null);
      setLessonText("");
      fetchTasks();
    } catch {}
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !newTitle || !newOutcome) return;
    try {
      await api.post("/tasks", {
        title: newTitle,
        outcome: newOutcome,
        energy_required: newEnergy,
        source_channel: "web",
      }, { token });
      setShowCreate(false);
      setNewTitle("");
      setNewOutcome("");
      fetchTasks();
    } catch {}
  };

  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center justify-between mb-6 animate-fade-in">
        <div className="flex items-center gap-3">
          <CheckSquare className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Tasks</h1>
          <span className="text-sm text-[var(--anchor-text-muted)]">({total})</span>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Task
        </button>
      </div>

      {/* Status Filter Tabs */}
      <div className="flex gap-1 mb-6 flex-wrap">
        {STATUS_TABS.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1.5 text-xs rounded-lg capitalize transition-colors ${
              filter === s
                ? "bg-[var(--anchor-accent-glow)] text-[var(--anchor-accent)] border border-[var(--anchor-accent)]/20"
                : "bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-secondary)] hover:text-[var(--anchor-text)]"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {/* Task List */}
      {loading ? (
        <p className="text-[var(--anchor-text-muted)] animate-pulse">Loading...</p>
      ) : tasks.length === 0 ? (
        <div className="glass-card p-8 text-center animate-slide-up">
          <p className="text-sm text-[var(--anchor-text-secondary)]">
            {token ? "No tasks found. Create one or capture something!" : "Sign in to view tasks."}
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {tasks.map((task, i) => (
            <div key={task.id} className="glass-card p-4 animate-slide-up" style={{ animationDelay: `${i * 30}ms` }}>
              <div className="flex items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_COLORS[task.status] || ""}`}>
                      {task.status}
                    </span>
                    <span className="text-xs text-[var(--anchor-text-muted)]">P{task.priority}</span>
                    {task.energy_required && (
                      <span className="text-xs text-[var(--anchor-text-muted)] capitalize">{task.energy_required}</span>
                    )}
                  </div>
                  <p className="font-medium text-sm cursor-pointer hover:text-[var(--anchor-accent)] transition-colors" onClick={() => router.push(`/tasks/${task.id}`)}>{task.title}</p>
                  <p className="text-xs text-[var(--anchor-text-muted)] mt-1">DoD: {task.outcome}</p>
                  {task.tags && task.tags.length > 0 && (
                    <div className="flex gap-1 mt-2 flex-wrap">
                      {task.tags.map((tag) => (
                        <span key={tag} className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-muted)]">
                          #{tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex flex-col gap-1">
                  {task.status === "todo" && (
                    <button onClick={() => updateStatus(task.id, "doing")}
                      className="px-2 py-1 text-xs rounded bg-[var(--anchor-accent-glow)] text-[var(--anchor-accent)] hover:bg-[var(--anchor-accent)] hover:text-white transition-colors">
                      Start
                    </button>
                  )}
                  {task.status === "doing" && (
                    <button onClick={() => { setClosingTask(task); setCloseReason("done"); }}
                      className="px-2 py-1 text-xs rounded bg-[rgba(0,184,148,0.15)] text-[#00b894] hover:bg-[#00b894] hover:text-white transition-colors">
                      Done
                    </button>
                  )}
                  {["todo", "doing", "blocked"].includes(task.status) && (
                    <button onClick={() => { setClosingTask(task); setCloseReason("parked"); }}
                      className="px-2 py-1 text-xs rounded text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)] transition-colors">
                      Park
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Close-the-Loop Modal */}
      {closingTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setClosingTask(null)} />
          <div className="relative w-full max-w-md glass-card p-6 animate-slide-up border-[var(--anchor-accent)] border">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-[var(--anchor-accent)]">🔄 Close-the-Loop</h3>
              <button onClick={() => setClosingTask(null)} className="p-1 hover:bg-[var(--anchor-bg-elevated)] rounded">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-sm mb-1 font-medium">{closingTask.title}</p>
            <p className="text-xs text-[var(--anchor-text-muted)] mb-4">Closing as: <span className="capitalize text-[var(--anchor-text-secondary)]">{closeReason}</span></p>

            <label className="block text-sm text-[var(--anchor-text-secondary)] mb-1">
              What did you learn? What would you do differently?
            </label>
            <textarea
              value={lessonText}
              onChange={(e) => setLessonText(e.target.value)}
              placeholder="e.g., 'Broadcast joins are faster than salted joins for this data size...'"
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none focus:border-[var(--anchor-accent)] transition-colors resize-none h-24 mb-4"
              autoFocus
            />

            <div className="flex gap-2">
              <button onClick={handleClose}
                className="flex-1 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
                Close &amp; Record Lesson
              </button>
              <button onClick={() => { setLessonText(""); handleClose(); }}
                className="px-3 py-2 rounded-lg text-xs text-[var(--anchor-text-muted)] hover:bg-[var(--anchor-bg-elevated)] transition-colors">
                Skip
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Task Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setShowCreate(false)} />
          <form onSubmit={handleCreate} className="relative w-full max-w-md glass-card p-6 animate-slide-up">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold">New Task</h3>
              <button type="button" onClick={() => setShowCreate(false)} className="p-1 hover:bg-[var(--anchor-bg-elevated)] rounded">
                <X className="w-4 h-4" />
              </button>
            </div>
            <input value={newTitle} onChange={(e) => setNewTitle(e.target.value)} placeholder="Task title" required
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm mb-3 outline-none focus:border-[var(--anchor-accent)]" />
            <textarea value={newOutcome} onChange={(e) => setNewOutcome(e.target.value)} placeholder="Definition of Done — what does 'done' look like?" required
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm mb-3 h-20 resize-none outline-none focus:border-[var(--anchor-accent)]" />
            <select value={newEnergy} onChange={(e) => setNewEnergy(e.target.value)}
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm mb-4 outline-none">
              <option value="deep">🧠 Deep focus</option>
              <option value="medium">⚡ Medium</option>
              <option value="light">☕ Light</option>
            </select>
            <button type="submit"
              className="w-full py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
              Create Task
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
