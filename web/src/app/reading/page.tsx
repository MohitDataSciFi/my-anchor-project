"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Library, Plus, ExternalLink, Play, CheckCircle2, Trash2, BrainCircuit } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface ReadingItem {
  id: string;
  title: string;
  url?: string;
  source_type?: string;
  status: string;
  estimated_minutes?: number;
  actual_minutes?: number;
  notes_md?: string;
  summary_md?: string;
  added_at: string;
}

export default function ReadingPage() {
  const { token } = useAuthStore();
  const queryClient = useQueryClient();
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [selectedItem, setSelectedItem] = useState<ReadingItem | null>(null);

  const { data: items = [], isLoading } = useQuery<ReadingItem[]>({
    queryKey: ["reading"],
    queryFn: () => api.get("/reading", { token: token! }),
    enabled: !!token,
  });

  const addMutation = useMutation({
    mutationFn: (data: { title: string; url?: string; source_type?: string }) =>
      api.post("/reading", data, { token: token! }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reading"] });
      setIsAddModalOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/reading/${id}`, { token: token! }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["reading"] }),
  });

  const startMutation = useMutation({
    mutationFn: (id: string) => api.post<ReadingItem>(`/reading/${id}/start`, {}, { token: token! }),
    onSuccess: (data: ReadingItem) => {
      queryClient.invalidateQueries({ queryKey: ["reading"] });
      setSelectedItem(data);
    },
  });

  const finishMutation = useMutation({
    mutationFn: ({ id, notes_md }: { id: string; notes_md: string }) =>
      api.post(`/reading/${id}/finish`, { notes_md }, { token: token! }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reading"] });
      setSelectedItem(null);
    },
  });

  const walkthroughMutation = useMutation({
    mutationFn: ({ id, paste_content }: { id: string; paste_content?: string }) =>
      api.post<{ walkthrough: string }>(`/reading/${id}/walkthrough`, { paste_content }, { token: token! }),
    onSuccess: (data: { walkthrough: string }) => {
      queryClient.invalidateQueries({ queryKey: ["reading"] });
      if (selectedItem) {
        setSelectedItem({ ...selectedItem, summary_md: data.walkthrough });
      }
    },
  });

  const handleAddSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    addMutation.mutate({
      title: formData.get("title") as string,
      url: formData.get("url") as string,
      source_type: formData.get("source_type") as string,
    });
  };

  const queued = items.filter((i) => i.status === "queued" || i.status === "reading");
  const done = items.filter((i) => i.status === "done");

  return (
    <div className="min-h-screen p-6 lg:p-8 flex gap-6">
      {/* List Column */}
      <div className="flex-1 max-w-2xl">
        <div className="flex items-center justify-between mb-6 animate-fade-in">
          <div className="flex items-center gap-3">
            <Library className="w-6 h-6 text-[var(--anchor-accent)]" />
            <h1 className="text-2xl font-bold">Reading Queue</h1>
          </div>
          <button
            onClick={() => setIsAddModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2 bg-[var(--anchor-accent)] text-black font-medium rounded-lg hover:opacity-90 transition-opacity"
          >
            <Plus className="w-4 h-4" />
            Add Item
          </button>
        </div>

        {isLoading ? (
          <div className="glass-card p-8 text-center animate-pulse">Loading queue...</div>
        ) : (
          <div className="space-y-8 animate-slide-up">
            <div>
              <h2 className="text-sm font-medium text-[var(--anchor-text-secondary)] uppercase tracking-wider mb-4">
                Up Next ({queued.length})
              </h2>
              <div className="space-y-3">
                {queued.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => setSelectedItem(item)}
                    className={`glass-card p-4 flex flex-col gap-2 cursor-pointer transition-colors ${
                      selectedItem?.id === item.id ? "ring-2 ring-[var(--anchor-accent)]" : "hover:bg-white/5"
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <h3 className="font-medium text-lg leading-tight">{item.title}</h3>
                      <div className="flex items-center gap-2">
                        {item.status === "reading" && (
                          <span className="px-2 py-1 text-xs font-medium bg-blue-500/20 text-blue-400 rounded-full">
                            Reading
                          </span>
                        )}
                        {item.source_type && (
                          <span className="px-2 py-1 text-xs font-medium bg-white/10 rounded-full">
                            {item.source_type}
                          </span>
                        )}
                      </div>
                    </div>
                    {item.url && (
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="text-sm text-[var(--anchor-accent)] hover:underline flex items-center gap-1 w-fit"
                      >
                        <ExternalLink className="w-3 h-3" />
                        {new URL(item.url).hostname}
                      </a>
                    )}
                  </div>
                ))}
                {queued.length === 0 && (
                  <p className="text-sm text-[var(--anchor-text-secondary)] italic">Queue is empty.</p>
                )}
              </div>
            </div>

            <div>
              <h2 className="text-sm font-medium text-[var(--anchor-text-secondary)] uppercase tracking-wider mb-4">
                Completed
              </h2>
              <div className="space-y-3">
                {done.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => setSelectedItem(item)}
                    className="glass-card p-4 flex flex-col gap-2 cursor-pointer hover:bg-white/5 opacity-70 transition-opacity"
                  >
                    <div className="flex justify-between items-start">
                      <h3 className="font-medium line-through">{item.title}</h3>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          if (confirm("Delete this item?")) deleteMutation.mutate(item.id);
                        }}
                        className="text-[var(--anchor-text-secondary)] hover:text-red-400 p-1"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Detail Column */}
      {selectedItem && (
        <div className="flex-1 glass-card p-6 flex flex-col h-[calc(100vh-4rem)] sticky top-8 animate-fade-in overflow-hidden">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h2 className="text-xl font-bold">{selectedItem.title}</h2>
              {selectedItem.url && (
                <a
                  href={selectedItem.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sm text-[var(--anchor-accent)] hover:underline mt-1 block"
                >
                  Open Original
                </a>
              )}
            </div>
            <button
              onClick={() => setSelectedItem(null)}
              className="text-[var(--anchor-text-secondary)] hover:text-white"
            >
              ✕
            </button>
          </div>

          <div className="flex-1 overflow-y-auto pr-2 space-y-6">
            {selectedItem.status === "queued" && (
              <div className="flex flex-col items-center justify-center py-12 text-center gap-4">
                <p className="text-[var(--anchor-text-secondary)]">Ready to dive in?</p>
                <button
                  onClick={() => startMutation.mutate(selectedItem.id)}
                  disabled={startMutation.isPending}
                  className="flex items-center gap-2 px-6 py-3 bg-[var(--anchor-accent)] text-black font-medium rounded-lg hover:opacity-90"
                >
                  <Play className="w-5 h-5" />
                  Start Reading
                </button>
              </div>
            )}

            {(selectedItem.status === "reading" || selectedItem.status === "done") && (
              <>
                <div className="bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-xl p-5">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold flex items-center gap-2">
                      <BrainCircuit className="w-5 h-5 text-[var(--anchor-accent)]" />
                      Walk me through it
                    </h3>
                    {!selectedItem.summary_md && selectedItem.status === "reading" && (
                      <button
                        onClick={() => walkthroughMutation.mutate({ id: selectedItem.id })}
                        disabled={walkthroughMutation.isPending}
                        className="text-sm px-3 py-1 bg-white/10 hover:bg-white/20 rounded-md"
                      >
                        {walkthroughMutation.isPending ? "Generating..." : "Generate Guide"}
                      </button>
                    )}
                  </div>
                  
                  {selectedItem.summary_md ? (
                    <div className="prose prose-invert max-w-none text-sm">
                      {selectedItem.summary_md.split("\n").map((line, i) => (
                        <span key={i}>
                          {line}
                          <br />
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-[var(--anchor-text-secondary)]">
                      Need a breakdown? AI can generate a TL;DR, key ideas, and application points.
                    </p>
                  )}
                </div>

                {selectedItem.status === "reading" && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const formData = new FormData(e.currentTarget);
                      finishMutation.mutate({
                        id: selectedItem.id,
                        notes_md: formData.get("notes_md") as string,
                      });
                    }}
                    className="space-y-4"
                  >
                    <div>
                      <label className="block text-sm font-medium mb-2">My Notes & Takeaways</label>
                      <textarea
                        name="notes_md"
                        rows={6}
                        placeholder="What did you learn? How will you apply this?"
                        className="w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[var(--anchor-accent)] resize-none"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={finishMutation.isPending}
                      className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-green-500/20 text-green-400 font-medium rounded-lg hover:bg-green-500/30 transition-colors border border-green-500/30"
                    >
                      <CheckCircle2 className="w-5 h-5" />
                      Mark Completed
                    </button>
                  </form>
                )}

                {selectedItem.status === "done" && selectedItem.notes_md && (
                  <div className="space-y-2">
                    <h3 className="font-semibold text-sm text-[var(--anchor-text-secondary)]">My Notes</h3>
                    <div className="p-4 bg-black/20 rounded-lg text-sm border border-[var(--anchor-border)] whitespace-pre-wrap">
                      {selectedItem.notes_md}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* Add Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in p-4">
          <div className="bg-[var(--anchor-bg)] border border-[var(--anchor-border)] rounded-xl w-full max-w-md shadow-2xl animate-slide-up">
            <div className="flex justify-between items-center p-6 border-b border-[var(--anchor-border)]">
              <h2 className="text-xl font-semibold text-white">Add to Queue</h2>
              <button
                onClick={() => setIsAddModalOpen(false)}
                className="text-[var(--anchor-text-secondary)] hover:text-white transition-colors"
              >
                ✕
              </button>
            </div>
            <form onSubmit={handleAddSubmit} className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-[var(--anchor-text-secondary)] mb-1">
                  Title / Topic
                </label>
                <input
                  type="text"
                  name="title"
                  required
                  autoFocus
                  placeholder="e.g. Attention Is All You Need"
                  className="w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-[var(--anchor-accent)]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[var(--anchor-text-secondary)] mb-1">
                  URL (optional)
                </label>
                <input
                  type="url"
                  name="url"
                  placeholder="https://..."
                  className="w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-[var(--anchor-accent)]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[var(--anchor-text-secondary)] mb-1">
                  Source Type
                </label>
                <select
                  name="source_type"
                  className="w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg px-4 py-2 text-white focus:outline-none focus:border-[var(--anchor-accent)]"
                >
                  <option value="article">Article / Blog</option>
                  <option value="paper">Research Paper</option>
                  <option value="book">Book Chapter</option>
                  <option value="video">Video / Talk</option>
                  <option value="doc">Documentation</option>
                </select>
              </div>
              <div className="pt-4 flex gap-3">
                <button
                  type="button"
                  onClick={() => setIsAddModalOpen(false)}
                  className="flex-1 px-4 py-2 bg-white/5 hover:bg-white/10 text-white rounded-lg transition-colors font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={addMutation.isPending}
                  className="flex-1 px-4 py-2 bg-[var(--anchor-accent)] hover:opacity-90 text-black rounded-lg transition-opacity font-medium disabled:opacity-50"
                >
                  {addMutation.isPending ? "Adding..." : "Add Item"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
