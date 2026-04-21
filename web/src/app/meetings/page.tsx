"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Calendar, Bot, Bug, RefreshCcw, FileText, CheckSquare, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";

interface Meeting {
  id: string;
  title: string;
  source: string;
  starts_at?: string;
  ends_at?: string;
  attendees?: string[];
  summary_md?: string;
}

export default function MeetingsPage() {
  const { token } = useAuthStore();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"meetings" | "tools">("meetings");
  const [selectedMeeting, setSelectedMeeting] = useState<Meeting | null>(null);
  const [transcript, setTranscript] = useState("");
  const [errorTrace, setErrorTrace] = useState("");

  // --- Queries ---
  const { data: meetings = [], isLoading: loadingMeetings } = useQuery<Meeting[]>({
    queryKey: ["meetings"],
    queryFn: () => api.get("/meetings", { token: token! }),
    enabled: !!token && activeTab === "meetings",
  });

  // --- Mutations ---
  const syncCalendarMutation = useMutation({
    mutationFn: () => api.post("/integrations/google/sync", {}, { token: token! }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["meetings"] }),
  });

  const extractMutation = useMutation({
    mutationFn: ({ id, text }: { id: string; text: string }) =>
      api.post(`/meetings/${id}/extract`, { transcript: text }, { token: token! }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["meetings"] });
      setTranscript("");
    },
  });

  const statusReportMutation = useMutation<{ report: string }, Error, void>({
    mutationFn: () => api.post("/meetings/tools/status-report", {}, { token: token! }),
  });

  const analyzeErrorMutation = useMutation<{ analysis: string }, Error, string>({
    mutationFn: (text: string) =>
      api.post("/meetings/tools/analyze-error", { error_text: text }, { token: token! }),
  });

  return (
    <div className="min-h-screen flex flex-col p-6 lg:p-8">
      {/* Header & Tabs */}
      <div className="flex items-center justify-between mb-8 animate-fade-in">
        <div className="flex items-center gap-3">
          <Calendar className="w-6 h-6 text-[var(--anchor-accent)]" />
          <h1 className="text-2xl font-bold">Meetings & Tools</h1>
        </div>
        <div className="flex bg-black/20 p-1 rounded-lg border border-[var(--anchor-border)]">
          <button
            onClick={() => setActiveTab("meetings")}
            className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
              activeTab === "meetings" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
            }`}
          >
            Meetings
          </button>
          <button
            onClick={() => setActiveTab("tools")}
            className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
              activeTab === "tools" ? "bg-white/10 text-white" : "text-[var(--anchor-text-secondary)] hover:text-white"
            }`}
          >
            AI Tools
          </button>
        </div>
      </div>

      {/* MEETINGS TAB */}
      {activeTab === "meetings" && (
        <div className="flex gap-6 flex-1">
          <div className="flex-1 max-w-md flex flex-col gap-4">
            <button
              onClick={() => syncCalendarMutation.mutate()}
              disabled={syncCalendarMutation.isPending}
              className="flex items-center justify-center gap-2 w-full py-3 bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] rounded-xl hover:bg-white/5 transition-colors"
            >
              <RefreshCcw className={`w-4 h-4 ${syncCalendarMutation.isPending ? "animate-spin" : ""}`} />
              {syncCalendarMutation.isPending ? "Syncing Calendar..." : "Sync Google Calendar"}
            </button>

            <div className="space-y-3 flex-1 overflow-y-auto pr-2">
              {loadingMeetings ? (
                <div className="text-center p-8 text-[var(--anchor-text-secondary)]">Loading...</div>
              ) : meetings.length === 0 ? (
                <div className="text-center p-8 glass-card">No meetings found. Sync calendar.</div>
              ) : (
                meetings.map((m) => (
                  <div
                    key={m.id}
                    onClick={() => setSelectedMeeting(m)}
                    className={`glass-card p-4 cursor-pointer transition-colors ${
                      selectedMeeting?.id === m.id ? "ring-2 ring-[var(--anchor-accent)]" : "hover:bg-white/5"
                    }`}
                  >
                    <h3 className="font-medium text-white mb-1">{m.title}</h3>
                    <div className="flex justify-between text-xs text-[var(--anchor-text-secondary)]">
                      <span>{m.source}</span>
                      {m.starts_at && <span>{new Date(m.starts_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="flex-[2] glass-card p-6 rounded-xl flex flex-col relative overflow-hidden">
            {selectedMeeting ? (
              <div className="flex flex-col h-full animate-fade-in">
                <h2 className="text-xl font-bold mb-2">{selectedMeeting.title}</h2>
                <div className="flex gap-2 mb-6">
                  {selectedMeeting.attendees?.slice(0, 3).map((a, i) => (
                    <span key={i} className="px-2 py-1 bg-white/5 rounded-md text-xs">{a}</span>
                  ))}
                </div>

                {selectedMeeting.summary_md ? (
                  <div className="flex-1 overflow-y-auto">
                    <h3 className="font-semibold text-[var(--anchor-accent)] mb-2 flex items-center gap-2">
                      <CheckSquare className="w-4 h-4" /> Action Items Extracted
                    </h3>
                    <div className="prose prose-invert max-w-none text-sm p-4 bg-black/20 rounded-lg whitespace-pre-wrap border border-[var(--anchor-border)]">
                      {selectedMeeting.summary_md}
                    </div>
                  </div>
                ) : (
                  <div className="flex-1 flex flex-col">
                    <h3 className="font-medium mb-2 flex items-center gap-2">
                      <Bot className="w-4 h-4 text-[var(--anchor-accent)]" />
                      Extract Action Items
                    </h3>
                    <textarea
                      className="flex-1 w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg p-4 focus:outline-none focus:border-[var(--anchor-accent)] resize-none text-sm mb-4"
                      placeholder="Paste meeting transcript or notes here to extract tasks, owners, and deadlines..."
                      value={transcript}
                      onChange={(e) => setTranscript(e.target.value)}
                    />
                    <button
                      onClick={() => extractMutation.mutate({ id: selectedMeeting.id, text: transcript })}
                      disabled={!transcript || extractMutation.isPending}
                      className="w-full py-3 bg-[var(--anchor-accent)] text-black font-medium rounded-lg disabled:opacity-50 hover:opacity-90 transition-opacity"
                    >
                      {extractMutation.isPending ? "Extracting..." : "Extract Action Items"}
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="m-auto text-[var(--anchor-text-secondary)] text-center">
                <Wrench className="w-8 h-8 mx-auto mb-3 opacity-50" />
                Select a meeting to extract action items
              </div>
            )}
          </div>
        </div>
      )}

      {/* AI TOOLS TAB */}
      {activeTab === "tools" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 flex-1">
          {/* Status Report Generator */}
          <div className="glass-card p-6 flex flex-col">
            <div className="flex items-center gap-2 mb-4">
              <FileText className="w-5 h-5 text-[var(--anchor-accent)]" />
              <h2 className="text-lg font-semibold">Weekly Status Report</h2>
            </div>
            <p className="text-sm text-[var(--anchor-text-secondary)] mb-6">
              Generate a Friday status report draft based on your completed and blocked tasks from this week.
            </p>
            <button
              onClick={() => statusReportMutation.mutate()}
              disabled={statusReportMutation.isPending}
              className="py-2.5 px-4 bg-white/10 hover:bg-white/20 rounded-lg text-sm font-medium transition-colors mb-6"
            >
              {statusReportMutation.isPending ? "Generating Draft..." : "Generate Draft"}
            </button>
            {statusReportMutation.data?.report && (
              <div className="flex-1 bg-black/20 rounded-lg p-4 border border-[var(--anchor-border)] overflow-y-auto prose prose-invert text-sm whitespace-pre-wrap">
                {statusReportMutation.data.report}
              </div>
            )}
          </div>

          {/* Error Log Analyzer */}
          <div className="glass-card p-6 flex flex-col">
            <div className="flex items-center gap-2 mb-4">
              <Bug className="w-5 h-5 text-red-400" />
              <h2 className="text-lg font-semibold">Error Log Analyzer</h2>
            </div>
            <p className="text-sm text-[var(--anchor-text-secondary)] mb-4">
              Paste a traceback. AI will diagnose the issue and check your past lessons for similar bugs.
            </p>
            <textarea
              className="h-40 w-full bg-black/20 border border-[var(--anchor-border)] rounded-lg p-3 text-sm focus:outline-none focus:border-red-400/50 resize-none font-mono mb-4"
              placeholder="Paste traceback here..."
              value={errorTrace}
              onChange={(e) => setErrorTrace(e.target.value)}
            />
            <button
              onClick={() => analyzeErrorMutation.mutate(errorTrace)}
              disabled={!errorTrace || analyzeErrorMutation.isPending}
              className="py-2.5 px-4 bg-red-500/20 hover:bg-red-500/30 text-red-400 border border-red-500/20 rounded-lg text-sm font-medium transition-colors mb-6"
            >
              {analyzeErrorMutation.isPending ? "Analyzing..." : "Diagnose Error"}
            </button>
            {analyzeErrorMutation.data?.analysis && (
              <div className="flex-1 bg-black/20 rounded-lg p-4 border border-[var(--anchor-border)] overflow-y-auto prose prose-invert text-sm whitespace-pre-wrap">
                {analyzeErrorMutation.data.analysis}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
