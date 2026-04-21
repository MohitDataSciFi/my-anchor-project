"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useUIStore } from "@/lib/store";
import {
  Home, Inbox, MessageSquare, CheckSquare, FileText,
  BookOpen, BarChart3, Settings, ChevronLeft, ChevronRight,
  Zap, Calendar, Briefcase, Shield, Library, Clock,
} from "lucide-react";

const NAV_ITEMS = [
  { label: "Today", href: "/", icon: Home },
  { label: "Inbox", href: "/inbox", icon: Inbox },
  { label: "Tasks", href: "/tasks", icon: CheckSquare },
  { label: "Notes", href: "/notes", icon: FileText },
  { label: "Study", href: "/study", icon: BookOpen },
  { label: "Reading", href: "/reading", icon: Library },
  { label: "Standup", href: "/standup", icon: MessageSquare },
  { label: "Meetings", href: "/meetings", icon: Calendar },
  { label: "Career", href: "/career", icon: Briefcase },
  { label: "Focus", href: "/focus", icon: Shield },
  { label: "Flashcards", href: "/flashcards", icon: Zap },
  { label: "Analytics", href: "/analytics", icon: BarChart3 },
  { label: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const { sidebarOpen, toggleSidebar } = useUIStore();

  return (
    <aside
      className={cn(
        "relative flex flex-col border-r border-[var(--anchor-border)] bg-[var(--anchor-bg-secondary)]",
        "transition-all duration-300 ease-in-out",
        sidebarOpen ? "w-56" : "w-16"
      )}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-[var(--anchor-border-subtle)]">
        <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-gradient-to-br from-[#6c5ce7] to-[#a29bfe]">
          <span className="text-white font-bold text-sm">⚓</span>
        </div>
        {sidebarOpen && (
          <span className="text-lg font-semibold gradient-text animate-fade-in">
            Anchor
          </span>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 py-3 space-y-0.5 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium",
                "transition-all duration-200",
                isActive
                  ? "bg-[var(--anchor-accent-glow)] text-[#a29bfe] border border-[var(--anchor-accent)]/20"
                  : "text-[var(--anchor-text-secondary)] hover:text-[var(--anchor-text)] hover:bg-[var(--anchor-bg-elevated)]"
              )}
              title={item.label}
            >
              <Icon className="w-4.5 h-4.5 flex-shrink-0" />
              {sidebarOpen && (
                <span className="animate-fade-in truncate">{item.label}</span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Keyboard shortcut hint */}
      {sidebarOpen && (
        <div className="px-4 py-3 border-t border-[var(--anchor-border-subtle)]">
          <p className="text-xs text-[var(--anchor-text-muted)]">
            Press <kbd className="px-1.5 py-0.5 rounded bg-[var(--anchor-bg-elevated)] text-[var(--anchor-text-secondary)] font-mono text-[10px]">⌘K</kbd> for commands
          </p>
        </div>
      )}

      {/* Toggle button */}
      <button
        onClick={toggleSidebar}
        className="absolute -right-3 top-7 w-6 h-6 rounded-full bg-[var(--anchor-bg-elevated)] border border-[var(--anchor-border)] flex items-center justify-center hover:bg-[var(--anchor-accent)] hover:border-[var(--anchor-accent)] transition-colors"
      >
        {sidebarOpen ? (
          <ChevronLeft className="w-3 h-3" />
        ) : (
          <ChevronRight className="w-3 h-3" />
        )}
      </button>
    </aside>
  );
}
