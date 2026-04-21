"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Zap, BrainCircuit, RefreshCcw, Check, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface Flashcard {
  id: string;
  front: string;
  back: string;
  note_id: string;
  topic_id?: string;
  next_review_at: string;
  interval_days: number;
}

export default function FlashcardsPage() {
  const { token } = useAuthStore();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"review" | "generate">("review");
  const [topicId, setTopicId] = useState<string | undefined>(undefined);
  const [showingBack, setShowingBack] = useState(false);
  const [generateText, setGenerateText] = useState("");

  const { data: dueCards = [], isLoading } = useQuery<Flashcard[]>({
    queryKey: ["flashcards", "due", topicId],
    queryFn: () => api.get(`/flashcards/due${topicId ? `?topic_id=${topicId}` : ""}`, { token: token! }),
    enabled: !!token && activeTab === "review",
  });

  const currentCard = dueCards.length > 0 ? dueCards[0] : null;

  const reviewMutation = useMutation({
    mutationFn: ({ id, quality }: { id: string; quality: number }) =>
      api.post(`/flashcards/${id}/review`, { quality }, { token: token! }),
    onSuccess: () => {
      setShowingBack(false);
      queryClient.invalidateQueries({ queryKey: ["flashcards", "due"] });
    },
  });

  const generateMutation = useMutation({
    mutationFn: (text: string) => api.post("/flashcards/generate", { source_text: text }, { token: token! }),
    onSuccess: () => {
      setGenerateText("");
      setActiveTab("review");
      queryClient.invalidateQueries({ queryKey: ["flashcards", "due"] });
    },
  });

  return (
    <div className="min-h-screen flex flex-col p-6 lg:p-8">
      {/* Header & Tabs */}
      <div className="flex items-center justify-between mb-8 animate-fade-in">
        <div className="flex items-center gap-3">
          <Zap className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Spaced Repetition</h1>
        </div>
        <div className="flex bg-black/20 p-1 rounded-lg border border-[var(--anchor-border)]">
          <button
            onClick={() => setActiveTab("review")}
            className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
              activeTab === "review" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
            }`}
          >
            Review Due
          </button>
          <button
            onClick={() => setActiveTab("generate")}
            className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
              activeTab === "generate" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
            }`}
          >
            Auto-Generate
          </button>
        </div>
      </div>

      {/* REVIEW TAB */}
      {activeTab === "review" && (
        <div className="flex flex-col items-center flex-1 max-w-3xl mx-auto w-full animate-slide-up">
          <div className="w-full flex justify-between items-end mb-6">
            <h2 className="text-[var(--anchor-text-secondary)] font-medium">
              {dueCards.length} {dueCards.length === 1 ? "card" : "cards"} due for review
            </h2>
          </div>

          {isLoading ? (
            <div className="glass-card w-full h-64 flex items-center justify-center text-[var(--anchor-text-secondary)] animate-pulse">
              Loading deck...
            </div>
          ) : currentCard ? (
            <div className="w-full flex flex-col gap-6">
              {/* Card Container */}
              <div 
                className="glass-card w-full min-h-[300px] flex flex-col cursor-pointer transition-all duration-300 transform hover:scale-[1.01]"
                onClick={() => !showingBack && setShowingBack(true)}
              >
                <div className="flex-1 p-8 md:p-12 flex items-center justify-center text-center">
                  <h3 className="text-2xl md:text-3xl font-medium leading-tight">
                    {currentCard.front}
                  </h3>
                </div>
                
                {showingBack ? (
                  <div className="border-t border-[var(--anchor-border)] bg-black/20 p-8 md:p-12 flex flex-col items-center text-center animate-fade-in">
                    <div className="text-lg md:text-xl text-[var(--anchor-text-secondary)] whitespace-pre-wrap mb-8">
                      {currentCard.back}
                    </div>
                    
                    {/* Quality Ratings (0-5) */}
                    <div className="w-full max-w-md">
                      <p className="text-xs text-[var(--anchor-text-muted)] uppercase tracking-wider mb-3">How well did you know this?</p>
                      <div className="flex justify-between gap-2">
                        {[
                          { q: 0, label: "Blank", color: "hover:bg-red-500/20 text-red-400" },
                          { q: 1, label: "Wrong", color: "hover:bg-orange-500/20 text-orange-400" },
                          { q: 2, label: "Hard", color: "hover:bg-yellow-500/20 text-yellow-400" },
                          { q: 3, label: "OK", color: "hover:bg-blue-500/20 text-blue-400" },
                          { q: 4, label: "Good", color: "hover:bg-green-500/20 text-green-400" },
                          { q: 5, label: "Easy", color: "hover:bg-emerald-500/20 text-emerald-400" },
                        ].map(({ q, label, color }) => (
                          <button
                            key={q}
                            onClick={(e) => {
                              e.stopPropagation();
                              reviewMutation.mutate({ id: currentCard.id, quality: q });
                            }}
                            className={`flex-1 py-3 px-1 flex flex-col items-center gap-1 rounded-lg border border-[var(--anchor-border)] bg-white/5 transition-colors ${color}`}
                          >
                            <span className="text-lg font-bold">{q}</span>
                            <span className="text-[10px] uppercase font-medium">{label}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="border-t border-[var(--anchor-border)] p-4 text-center text-sm text-[var(--anchor-text-muted)]">
                    Click to flip card
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="glass-card w-full h-64 flex flex-col items-center justify-center text-center gap-4 animate-fade-in">
              <Check className="w-12 h-12 text-green-400 opacity-50" />
              <div>
                <h3 className="text-xl font-bold text-white mb-1">You're all caught up!</h3>
                <p className="text-[var(--anchor-text-secondary)]">No more cards due for review right now.</p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* GENERATE TAB */}
      {activeTab === "generate" && (
        <div className="flex flex-col flex-1 max-w-3xl mx-auto w-full animate-slide-up">
          <div className="glass-card p-6 md:p-8 flex flex-col h-full">
            <h2 className="text-xl font-bold mb-2 flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-[var(--anchor-accent)]" />
              AI Flashcard Generator
            </h2>
            <p className="text-sm text-[var(--anchor-text-secondary)] mb-6">
              Paste your notes, an article snippet, or any text below. The AI will extract key concepts and automatically generate SM-2 compatible flashcards for your deck.
            </p>
            
            <textarea
              className="flex-1 w-full bg-black/20 border border-[var(--anchor-border)] rounded-xl p-5 focus:outline-none focus:border-[var(--anchor-accent)] resize-none text-sm mb-6 font-mono leading-relaxed"
              placeholder="Paste source text here..."
              value={generateText}
              onChange={(e) => setGenerateText(e.target.value)}
            />
            
            <button
              onClick={() => generateMutation.mutate(generateText)}
              disabled={!generateText.trim() || generateMutation.isPending}
              className="w-full py-4 bg-[var(--anchor-accent)] text-black font-semibold rounded-xl disabled:opacity-50 hover:opacity-90 transition-opacity flex items-center justify-center gap-2 text-lg"
            >
              {generateMutation.isPending ? (
                <><RefreshCcw className="w-5 h-5 animate-spin" /> Generating Cards...</>
              ) : (
                <><BrainCircuit className="w-5 h-5" /> Generate Flashcards</>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
