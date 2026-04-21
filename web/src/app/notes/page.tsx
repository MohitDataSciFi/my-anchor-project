"use client";

import { useEffect, useState } from "react";
import { FileText, Plus, X, Search, Tag, Save, Trash2, ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface NoteItem {
  id: string;
  title: string;
  content_md: string | null;
  tags: string[] | null;
  project_id: string | null;
  source_task_id: string | null;
  created_at: string;
  updated_at: string;
}

interface SearchResult {
  id: string;
  score: number;
  text: string;
  metadata: Record<string, unknown>;
}

export default function NotesPage() {
  const { token } = useAuthStore();
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  // Create / Edit
  const [showEditor, setShowEditor] = useState(false);
  const [editingNote, setEditingNote] = useState<NoteItem | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editContent, setEditContent] = useState("");
  const [editTags, setEditTags] = useState("");
  const [saving, setSaving] = useState(false);

  // Search
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SearchResult[] | null>(null);
  const [searching, setSearching] = useState(false);

  // Detail view
  const [viewingNote, setViewingNote] = useState<NoteItem | null>(null);

  const fetchNotes = async () => {
    if (!token) return;
    setLoading(true);
    try {
      const res = await api.get<{ items: NoteItem[]; total: number }>("/notes", { token });
      setNotes(res.items);
      setTotal(res.total);
    } catch {}
    setLoading(false);
  };

  useEffect(() => { fetchNotes(); }, [token]);

  const openCreate = () => {
    setEditingNote(null);
    setEditTitle("");
    setEditContent("");
    setEditTags("");
    setShowEditor(true);
  };

  const openEdit = (note: NoteItem) => {
    setEditingNote(note);
    setEditTitle(note.title);
    setEditContent(note.content_md || "");
    setEditTags((note.tags || []).join(", "));
    setShowEditor(true);
    setViewingNote(null);
  };

  const handleSave = async () => {
    if (!token || !editTitle) return;
    setSaving(true);
    const tags = editTags.split(",").map(t => t.trim()).filter(Boolean);
    try {
      if (editingNote) {
        await api.put(`/notes/${editingNote.id}`, {
          title: editTitle,
          content_md: editContent,
          tags,
        }, { token });
      } else {
        await api.post("/notes", {
          title: editTitle,
          content_md: editContent,
          tags,
        }, { token });
      }
      setShowEditor(false);
      fetchNotes();
    } catch {}
    setSaving(false);
  };

  const handleDelete = async (noteId: string) => {
    if (!token || !confirm("Delete this note?")) return;
    try {
      await api.delete(`/notes/${noteId}`, { token });
      setViewingNote(null);
      fetchNotes();
    } catch {}
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim() || !token) return;
    setSearching(true);
    try {
      const results = await api.post<SearchResult[]>("/notes/search", {
        query: searchQuery, top_k: 5,
      }, { token });
      setSearchResults(results);
    } catch {
      setSearchResults([]);
    }
    setSearching(false);
  };

  // Note Detail View
  if (viewingNote) {
    return (
      <div className="min-h-screen p-6 lg:p-8">
        <button onClick={() => setViewingNote(null)} className="flex items-center gap-2 text-sm text-[var(--anchor-text-secondary)] hover:text-[var(--anchor-text)] mb-6 transition-colors animate-fade-in">
          <ArrowLeft className="w-4 h-4" /> Back to Notes
        </button>
        <div className="max-w-3xl mx-auto">
          <div className="glass-card p-6 animate-slide-up">
            <div className="flex items-start justify-between mb-4">
              <h1 className="text-xl font-bold">{viewingNote.title}</h1>
              <div className="flex gap-2">
                <button onClick={() => openEdit(viewingNote)} className="p-2 rounded-lg hover:bg-[var(--anchor-bg-elevated)] transition-colors">
                  <Save className="w-4 h-4 text-[var(--anchor-text-muted)]" />
                </button>
                <button onClick={() => handleDelete(viewingNote.id)} className="p-2 rounded-lg hover:bg-[rgba(214,48,49,0.15)] transition-colors">
                  <Trash2 className="w-4 h-4 text-[#d63031]" />
                </button>
              </div>
            </div>
            {viewingNote.tags && viewingNote.tags.length > 0 && (
              <div className="flex gap-1.5 flex-wrap mb-4">
                {viewingNote.tags.map((tag) => (
                  <span key={tag} className="px-2 py-0.5 rounded-full text-xs bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-secondary)]">#{tag}</span>
                ))}
              </div>
            )}
            <div className="prose prose-invert prose-sm max-w-none text-[var(--anchor-text-secondary)] whitespace-pre-wrap">
              {viewingNote.content_md || "No content."}
            </div>
            <div className="mt-6 pt-4 border-t border-[var(--anchor-border)] text-xs text-[var(--anchor-text-muted)]">
              Created {new Date(viewingNote.created_at).toLocaleString()} · Updated {new Date(viewingNote.updated_at).toLocaleString()}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Notes List View
  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center justify-between mb-6 animate-fade-in">
        <div className="flex items-center gap-3">
          <FileText className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Notes</h1>
          <span className="text-sm text-[var(--anchor-text-muted)]">({total})</span>
        </div>
        <button onClick={openCreate} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] transition-colors">
          <Plus className="w-4 h-4" /> New Note
        </button>
      </div>

      {/* Semantic Search */}
      <form onSubmit={handleSearch} className="glass-card flex items-center gap-3 px-4 py-3 mb-6 animate-slide-up">
        <Search className="w-4 h-4 text-[var(--anchor-text-muted)]" />
        <input type="text" value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search notes semantically (AI-powered)..."
          className="flex-1 bg-transparent text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none" />
        <button type="submit" disabled={searching} className="px-3 py-1 rounded-lg bg-[var(--anchor-accent-glow)] text-[var(--anchor-accent)] text-xs font-medium hover:bg-[var(--anchor-accent)] hover:text-white transition-colors disabled:opacity-50">
          {searching ? "..." : "Search"}
        </button>
        {searchResults !== null && (
          <button type="button" onClick={() => setSearchResults(null)} className="text-xs text-[var(--anchor-text-muted)] hover:text-[var(--anchor-text)]">Clear</button>
        )}
      </form>

      {/* Search Results */}
      {searchResults !== null && (
        <div className="mb-6 space-y-2 animate-slide-up">
          <h3 className="text-sm font-semibold text-[var(--anchor-accent)] mb-2">🔍 Search Results ({searchResults.length})</h3>
          {searchResults.length === 0 ? (
            <p className="text-sm text-[var(--anchor-text-muted)]">No matching notes found.</p>
          ) : (
            searchResults.map((r, i) => (
              <div key={r.id} className="glass-card p-3 animate-slide-up" style={{ animationDelay: `${i * 50}ms` }}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-medium text-[var(--anchor-text-secondary)]">
                    {String(r.metadata?.title || r.id)}
                  </span>
                  <span className="text-[10px] text-[var(--anchor-text-muted)]">
                    Score: {(r.score * 100).toFixed(1)}%
                  </span>
                </div>
                <p className="text-xs text-[var(--anchor-text-muted)] line-clamp-2">{r.text}</p>
              </div>
            ))
          )}
        </div>
      )}

      {/* Notes List */}
      {loading ? (
        <p className="text-[var(--anchor-text-muted)] animate-pulse">Loading...</p>
      ) : notes.length === 0 ? (
        <div className="glass-card p-12 text-center animate-slide-up">
          <FileText className="w-12 h-12 text-[var(--anchor-text-muted)] mx-auto mb-4" />
          <h3 className="text-lg font-medium mb-2">No notes yet</h3>
          <p className="text-sm text-[var(--anchor-text-secondary)]">
            {token ? "Create your first note or close a task to auto-generate one." : "Sign in to view notes."}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {notes.map((note, i) => (
            <div key={note.id} onClick={() => setViewingNote(note)}
              className="glass-card p-4 cursor-pointer hover:border-[var(--anchor-accent)]/30 transition-colors animate-slide-up"
              style={{ animationDelay: `${i * 30}ms` }}>
              <h3 className="font-medium text-sm mb-1 truncate">{note.title}</h3>
              <p className="text-xs text-[var(--anchor-text-muted)] line-clamp-3 mb-3">
                {note.content_md ? note.content_md.slice(0, 150) : "No content"}
              </p>
              <div className="flex items-center justify-between">
                <div className="flex gap-1 flex-wrap">
                  {(note.tags || []).slice(0, 3).map((tag) => (
                    <span key={tag} className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-muted)]">#{tag}</span>
                  ))}
                </div>
                <span className="text-[10px] text-[var(--anchor-text-muted)]">
                  {new Date(note.updated_at).toLocaleDateString()}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Editor Modal */}
      {showEditor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setShowEditor(false)} />
          <div className="relative w-full max-w-2xl glass-card p-6 animate-slide-up max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold">{editingNote ? "Edit Note" : "New Note"}</h3>
              <button onClick={() => setShowEditor(false)} className="p-1 hover:bg-[var(--anchor-bg-elevated)] rounded">
                <X className="w-4 h-4" />
              </button>
            </div>
            <input value={editTitle} onChange={(e) => setEditTitle(e.target.value)} placeholder="Note title" required
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm mb-3 outline-none focus:border-[var(--anchor-accent)]" />
            <textarea value={editContent} onChange={(e) => setEditContent(e.target.value)} placeholder="Write your note (Markdown supported)..."
              className="w-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm mb-3 h-48 resize-none outline-none focus:border-[var(--anchor-accent)] font-mono" />
            <div className="flex items-center gap-2 mb-4">
              <Tag className="w-4 h-4 text-[var(--anchor-text-muted)]" />
              <input value={editTags} onChange={(e) => setEditTags(e.target.value)} placeholder="Tags (comma-separated): spark, optimization, lesson"
                className="flex-1 bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[var(--anchor-accent)]" />
            </div>
            <button onClick={handleSave} disabled={saving || !editTitle}
              className="w-full py-2 rounded-lg bg-[var(--anchor-accent)] text-white text-sm font-medium hover:bg-[var(--anchor-accent-hover)] disabled:opacity-50 transition-colors">
              {saving ? "Saving..." : editingNote ? "Save Changes" : "Create Note"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
