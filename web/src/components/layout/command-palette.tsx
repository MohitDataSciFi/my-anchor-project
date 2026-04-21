"use client";

import { useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { Command } from "cmdk";
import { useUIStore } from "@/lib/store";
import {
  Home, Inbox, CheckSquare, FileText, BookOpen,
  BarChart3, Settings, Search, MessageSquare, Calendar,
  Briefcase, Shield, Library, Zap,
} from "lucide-react";

const COMMANDS = [
  { label: "Go to Today", icon: Home, href: "/", group: "Navigation" },
  { label: "Go to Inbox", icon: Inbox, href: "/inbox", group: "Navigation" },
  { label: "Go to Tasks", icon: CheckSquare, href: "/tasks", group: "Navigation" },
  { label: "Go to Notes", icon: FileText, href: "/notes", group: "Navigation" },
  { label: "Go to Study Library", icon: BookOpen, href: "/study", group: "Navigation" },
  { label: "Go to Reading Queue", icon: Library, href: "/reading", group: "Navigation" },
  { label: "Go to Standup", icon: MessageSquare, href: "/standup", group: "Navigation" },
  { label: "Go to Meetings", icon: Calendar, href: "/meetings", group: "Navigation" },
  { label: "Go to Career Log", icon: Briefcase, href: "/career", group: "Navigation" },
  { label: "Go to Focus", icon: Shield, href: "/focus", group: "Navigation" },
  { label: "Go to Flashcards", icon: Zap, href: "/flashcards", group: "Navigation" },
  { label: "Go to Analytics", icon: BarChart3, href: "/analytics", group: "Navigation" },
  { label: "Go to Settings", icon: Settings, href: "/settings", group: "Navigation" },
];

export function CommandPalette() {
  const router = useRouter();
  const { commandPaletteOpen, setCommandPaletteOpen } = useUIStore();

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      }
      if (e.key === "Escape") {
        setCommandPaletteOpen(false);
      }
    },
    [commandPaletteOpen, setCommandPaletteOpen]
  );

  useEffect(() => {
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  if (!commandPaletteOpen) return null;

  return (
    <div className="fixed inset-0 z-50">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={() => setCommandPaletteOpen(false)}
      />

      {/* Dialog */}
      <div className="absolute left-1/2 top-[20%] -translate-x-1/2 w-full max-w-lg animate-slide-up">
        <Command
          className="rounded-xl border border-[var(--anchor-border)] bg-[var(--anchor-bg-card)] shadow-2xl overflow-hidden"
          label="Command palette"
        >
          <div className="flex items-center gap-2 px-4 border-b border-[var(--anchor-border-subtle)]">
            <Search className="w-4 h-4 text-[var(--anchor-text-muted)]" />
            <Command.Input
              placeholder="Type a command or search..."
              className="flex-1 py-3 bg-transparent text-sm text-[var(--anchor-text)] placeholder:text-[var(--anchor-text-muted)] outline-none"
              autoFocus
            />
          </div>
          <Command.List className="max-h-72 overflow-y-auto p-2">
            <Command.Empty className="py-6 text-center text-sm text-[var(--anchor-text-muted)]">
              No results found.
            </Command.Empty>

            <Command.Group
              heading="Navigation"
              className="text-xs font-medium text-[var(--anchor-text-muted)] px-2 py-1.5"
            >
              {COMMANDS.map((cmd) => {
                const Icon = cmd.icon;
                return (
                  <Command.Item
                    key={cmd.href}
                    value={cmd.label}
                    onSelect={() => {
                      router.push(cmd.href);
                      setCommandPaletteOpen(false);
                    }}
                    className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm cursor-pointer text-[var(--anchor-text-secondary)] hover:bg-[var(--anchor-bg-elevated)] hover:text-[var(--anchor-text)] data-[selected=true]:bg-[var(--anchor-bg-elevated)] data-[selected=true]:text-[var(--anchor-text)] transition-colors"
                  >
                    <Icon className="w-4 h-4" />
                    <span>{cmd.label}</span>
                  </Command.Item>
                );
              })}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  );
}
