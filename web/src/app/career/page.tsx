"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Briefcase, Award, MessageSquare, Timer, Download, Activity } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface BragDoc {
  period_days: number;
  tasks_completed: number;
  total_lessons: number;
  projects_impacted: string[];
  brag_doc_md: string;
}

interface InterviewPrep {
  period_days: number;
  star_stories_md: string;
}

interface FocusAnalytics {
  period_days: number;
  total_sessions: number;
  total_focus_minutes: number;
  total_interruptions: number;
  interruption_rate: number;
  top_interruptions: string[];
}

export default function CareerPage() {
  const { token } = useAuthStore();
  const [activeTab, setActiveTab] = useState<"brag" | "interview" | "focus">("brag");
  const [days, setDays] = useState(90);

  const { data: bragDoc, isLoading: loadingBrag } = useQuery<BragDoc>({
    queryKey: ["career", "brag-doc", days],
    queryFn: () => api.get(`/career/brag-doc?days=${days}`, { token: token! }),
    enabled: !!token && activeTab === "brag",
  });

  const { data: interviewPrep, isLoading: loadingInterview } = useQuery<InterviewPrep>({
    queryKey: ["career", "interview-prep", days],
    queryFn: () => api.get(`/career/interview-prep?days=${days}`, { token: token! }),
    enabled: !!token && activeTab === "interview",
  });

  const { data: focusStats, isLoading: loadingFocus } = useQuery<FocusAnalytics>({
    queryKey: ["career", "focus-analytics", days],
    queryFn: () => api.get(`/career/focus-analytics?days=${days}`, { token: token! }),
    enabled: !!token && activeTab === "focus",
  });

  const handleDownloadMarkdown = (content: string, filename: string) => {
    const blob = new Blob([content], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen flex flex-col p-6 lg:p-8">
      {/* Header & Controls */}
      <div className="flex items-center justify-between mb-8 animate-fade-in">
        <div className="flex items-center gap-3">
          <Briefcase className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Career & Focus</h1>
        </div>
        <div className="flex items-center gap-4">
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="bg-black/20 border border-[var(--anchor-border)] rounded-lg px-3 py-1.5 text-sm font-medium focus:outline-none focus:border-[var(--anchor-accent)]"
          >
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last Quarter</option>
            <option value={180}>Last 6 Months</option>
            <option value={365}>Last Year</option>
          </select>
          <div className="flex bg-black/20 p-1 rounded-lg border border-[var(--anchor-border)]">
            <button
              onClick={() => setActiveTab("brag")}
              className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                activeTab === "brag" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
              }`}
            >
              Brag Doc
            </button>
            <button
              onClick={() => setActiveTab("interview")}
              className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                activeTab === "interview" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
              }`}
            >
              Interview Prep
            </button>
            <button
              onClick={() => setActiveTab("focus")}
              className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                activeTab === "focus" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
              }`}
            >
              Focus Analytics
            </button>
          </div>
        </div>
      </div>

      <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full animate-slide-up">
        {/* BRAG DOC TAB */}
        {activeTab === "brag" && (
          <div className="flex flex-col flex-1 h-full">
            {loadingBrag ? (
              <div className="glass-card flex-1 flex items-center justify-center text-[var(--anchor-text-secondary)] animate-pulse">
                <Activity className="w-5 h-5 mr-2 animate-spin" /> Generating Brag Doc...
              </div>
            ) : bragDoc ? (
              <div className="glass-card flex-1 flex flex-col overflow-hidden">
                <div className="p-6 border-b border-[var(--anchor-border)] flex justify-between items-center bg-black/10">
                  <div>
                    <h2 className="text-xl font-bold flex items-center gap-2">
                      <Award className="w-5 h-5 text-yellow-400" />
                      Career Brag Document
                    </h2>
                    <p className="text-sm text-[var(--anchor-text-secondary)] mt-1">
                      {bragDoc.tasks_completed} tasks and {bragDoc.total_lessons} lessons synthesized over {days} days.
                    </p>
                  </div>
                  <button
                    onClick={() => handleDownloadMarkdown(bragDoc.brag_doc_md, `brag-doc-${days}d.md`)}
                    className="flex items-center gap-2 px-4 py-2 bg-white/5 hover:bg-white/10 border border-[var(--anchor-border)] rounded-lg text-sm font-medium transition-colors"
                  >
                    <Download className="w-4 h-4" /> Export Markdown
                  </button>
                </div>
                <div className="p-6 md:p-8 overflow-y-auto flex-1 prose prose-invert max-w-none text-sm">
                  {bragDoc.brag_doc_md.split("\n").map((line, i) => (
                    <span key={i}>
                      {line}
                      <br />
                    </span>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        )}

        {/* INTERVIEW PREP TAB */}
        {activeTab === "interview" && (
          <div className="flex flex-col flex-1 h-full">
            {loadingInterview ? (
              <div className="glass-card flex-1 flex items-center justify-center text-[var(--anchor-text-secondary)] animate-pulse">
                <Activity className="w-5 h-5 mr-2 animate-spin" /> Synthesizing STAR Stories...
              </div>
            ) : interviewPrep ? (
              <div className="glass-card flex-1 flex flex-col overflow-hidden">
                <div className="p-6 border-b border-[var(--anchor-border)] flex justify-between items-center bg-black/10">
                  <div>
                    <h2 className="text-xl font-bold flex items-center gap-2">
                      <MessageSquare className="w-5 h-5 text-purple-400" />
                      Interview Prep & STAR Stories
                    </h2>
                    <p className="text-sm text-[var(--anchor-text-secondary)] mt-1">
                      Talking points formatted as Situation, Task, Action, Result.
                    </p>
                  </div>
                  <button
                    onClick={() => handleDownloadMarkdown(interviewPrep.star_stories_md, `interview-prep-${days}d.md`)}
                    className="flex items-center gap-2 px-4 py-2 bg-white/5 hover:bg-white/10 border border-[var(--anchor-border)] rounded-lg text-sm font-medium transition-colors"
                  >
                    <Download className="w-4 h-4" /> Export
                  </button>
                </div>
                <div className="p-6 md:p-8 overflow-y-auto flex-1 prose prose-invert max-w-none text-sm">
                  {interviewPrep.star_stories_md.split("\n").map((line, i) => (
                    <span key={i}>
                      {line}
                      <br />
                    </span>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        )}

        {/* FOCUS ANALYTICS TAB */}
        {activeTab === "focus" && (
          <div className="flex flex-col gap-6">
            {loadingFocus ? (
              <div className="glass-card h-64 flex items-center justify-center text-[var(--anchor-text-secondary)] animate-pulse">
                <Activity className="w-5 h-5 mr-2 animate-spin" /> Loading focus data...
              </div>
            ) : focusStats ? (
              <>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="glass-card p-6 flex flex-col justify-center text-center gap-2">
                    <Timer className="w-6 h-6 mx-auto text-blue-400" />
                    <span className="text-3xl font-bold">{Math.round(focusStats.total_focus_minutes / 60)}<span className="text-sm font-normal">h</span></span>
                    <span className="text-xs text-[var(--anchor-text-secondary)] uppercase tracking-wider">Deep Work Logged</span>
                  </div>
                  <div className="glass-card p-6 flex flex-col justify-center text-center gap-2">
                    <Activity className="w-6 h-6 mx-auto text-orange-400" />
                    <span className="text-3xl font-bold">{focusStats.total_interruptions}</span>
                    <span className="text-xs text-[var(--anchor-text-secondary)] uppercase tracking-wider">Total Interruptions</span>
                  </div>
                  <div className="glass-card p-6 flex flex-col justify-center text-center gap-2">
                    <div className="text-xl mx-auto mb-1 font-mono">
                      {focusStats.interruption_rate > 1 ? "High" : focusStats.interruption_rate > 0.5 ? "Med" : "Low"}
                    </div>
                    <span className="text-3xl font-bold">{focusStats.interruption_rate}<span className="text-sm font-normal">/hr</span></span>
                    <span className="text-xs text-[var(--anchor-text-secondary)] uppercase tracking-wider">Interruption Rate</span>
                  </div>
                </div>

                <div className="glass-card p-6 flex-1">
                  <h3 className="text-lg font-semibold mb-6 flex items-center gap-2">
                    Top Interruption Sources
                  </h3>
                  {focusStats.top_interruptions.length > 0 ? (
                    <div className="flex flex-wrap gap-3">
                      {focusStats.top_interruptions.map((source, i) => (
                        <div key={i} className="px-4 py-2 bg-white/5 border border-[var(--anchor-border)] rounded-lg text-sm">
                          {source}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-[var(--anchor-text-secondary)] text-sm">
                      No significant interruption patterns recorded.
                    </div>
                  )}
                </div>
              </>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
