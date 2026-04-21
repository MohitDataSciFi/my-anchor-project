import { Settings as SettingsIcon } from "lucide-react";
import Link from "next/link";

export default function SettingsPage() {
  return (
    <div className="min-h-screen p-6 lg:p-8">
      <div className="flex items-center gap-3 mb-6 animate-fade-in">
        <SettingsIcon className="w-6 h-6 text-[var(--anchor-accent)]" />
        <h1 className="text-2xl font-bold">Settings</h1>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[
          { title: "LLM Keys", desc: "View key health, traffic lights, and usage stats", href: "/settings/llm" },
          { title: "Integrations", desc: "Connect GitHub, Google, Slack, Notion, Jira", href: "/settings" },
          { title: "Notifications", desc: "Channel preferences and schedules", href: "/settings" },
          { title: "Profile", desc: "Timezone, WIP limit, study defaults", href: "/settings" },
        ].map((item, i) => (
          <Link key={item.title} href={item.href}>
            <div className="glass-card p-5 animate-slide-up cursor-pointer" style={{ animationDelay: `${i * 100}ms` }}>
              <h3 className="font-semibold mb-1">{item.title}</h3>
              <p className="text-sm text-[var(--anchor-text-secondary)]">{item.desc}</p>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
