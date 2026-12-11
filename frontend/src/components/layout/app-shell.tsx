"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  Compass,
  Bookmark,
  FolderKanban,
  CalendarDays,
  CheckSquare,
  Inbox,
  BookOpen,
  Users,
  Sparkles,
  UserCircle,
  Settings,
  Database,
  ShieldCheck,
  Bell,
  Menu,
  X,
  LogOut,
  Search,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/layout/auth-context";
import { apiFetch } from "@/lib/api";
import type { NotificationItem } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

const PRIMARY_NAV: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/saved", label: "Saved", icon: Bookmark },
  { href: "/applications", label: "Applications", icon: FolderKanban },
  { href: "/calendar", label: "Calendar", icon: CalendarDays },
  { href: "/tasks", label: "Tasks", icon: CheckSquare },
  { href: "/inbox", label: "Inbox", icon: Inbox },
  { href: "/learning", label: "Learning", icon: BookOpen },
  { href: "/teams", label: "Teams", icon: Users },
  { href: "/assistant", label: "AI Assistant", icon: Sparkles },
  { href: "/profile", label: "Profile", icon: UserCircle },
  { href: "/settings", label: "Settings", icon: Settings },
];

const ADMIN_NAV: NavItem[] = [
  { href: "/admin/sources", label: "Source Health", icon: Database },
  { href: "/admin/review", label: "Review Queue", icon: ShieldCheck },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [quickQuery, setQuickQuery] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    if (!user) return;
    apiFetch<NotificationItem[]>("/api/v1/notifications?unread_only=true")
      .then((items) => {
        if (active && Array.isArray(items)) {
          setUnreadCount(items.length);
        }
      })
      .catch(() => {
        // Ignore until notification endpoint is queried
      });
    return () => {
      active = false;
    };
  }, [user, pathname]);

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = quickQuery.trim();
    router.push(q ? `/discover?q=${encodeURIComponent(q)}` : "/discover");
    setMobileOpen(false);
  };

  const handleSignOut = async () => {
    await logout();
    router.push("/login");
  };

  const renderNavLinks = (items: NavItem[]) =>
    items.map((item) => {
      const Icon = item.icon;
      const isActive =
        pathname === item.href ||
        (item.href !== "/dashboard" && pathname?.startsWith(`${item.href}/`));
      return (
        <Link
          key={item.href}
          href={item.href}
          onClick={() => setMobileOpen(false)}
          className={cn(
            "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
            isActive
              ? "bg-[var(--brand-soft)] text-[var(--brand-primary)]"
              : "text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink-primary)]"
          )}
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span className="truncate">{item.label}</span>
        </Link>
      );
    });

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--ink-primary)]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-[var(--border-subtle)] bg-white">
        <div className="flex h-16 items-center gap-2.5 border-b border-[var(--border-subtle)] px-5">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--brand-primary)] text-white font-semibold text-sm">
              O
            </div>
            <div>
              <span className="block text-sm font-bold tracking-tight text-[var(--ink-primary)]">
                OpportunityOS
              </span>
              <span className="block text-[11px] text-[var(--ink-muted)]">
                Student OS
              </span>
            </div>
          </Link>
        </div>

        <nav
          aria-label="Primary navigation"
          className="flex-1 space-y-1 overflow-y-auto px-3 py-4"
        >
          {renderNavLinks(PRIMARY_NAV)}

          {user?.role === "admin" && (
            <div className="pt-4 mt-4 border-t border-[var(--border-subtle)]">
              <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-muted)]">
                Admin
              </p>
              <div className="space-y-1">{renderNavLinks(ADMIN_NAV)}</div>
            </div>
          )}
        </nav>

        <div className="border-t border-[var(--border-subtle)] p-3">
          {user ? (
            <div className="flex items-center justify-between gap-2 rounded-lg bg-[var(--bg-subtle)] px-3 py-2">
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-[var(--ink-primary)]">
                  {user.full_name}
                </p>
                <p className="truncate text-[11px] text-[var(--ink-muted)]">
                  {user.role === "admin" ? "Administrator" : "Engineering Student"}
                </p>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={handleSignOut}
                title="Sign out"
                aria-label="Sign out"
                className="h-8 w-8 shrink-0"
              >
                <LogOut className="h-4 w-4" />
              </Button>
            </div>
          ) : (
            <Button asChild className="w-full" size="sm">
              <Link href="/login">Sign in</Link>
            </Button>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/45"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="fixed inset-y-0 left-0 flex w-72 flex-col bg-white border-r border-[var(--border-subtle)] shadow-xl">
            <div className="flex h-16 items-center justify-between border-b border-[var(--border-subtle)] px-4">
              <span className="text-sm font-bold text-[var(--ink-primary)]">
                OpportunityOS
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
                aria-label="Close navigation menu"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav
              aria-label="Mobile navigation"
              className="flex-1 space-y-1 overflow-y-auto px-3 py-4"
            >
              {renderNavLinks(PRIMARY_NAV)}
              {user?.role === "admin" && (
                <div className="pt-4 mt-4 border-t border-[var(--border-subtle)]">
                  <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-muted)]">
                    Admin
                  </p>
                  <div className="space-y-1">{renderNavLinks(ADMIN_NAV)}</div>
                </div>
              )}
            </nav>
            <div className="border-t border-[var(--border-subtle)] p-3">
              {user && (
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full"
                  onClick={handleSignOut}
                >
                  <LogOut className="h-4 w-4" />
                  Sign out
                </Button>
              )}
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Column */}
      <div className="flex flex-1 flex-col lg:pl-64 min-w-0">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-white/95 backdrop-blur px-4 sm:px-6">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>

            <form
              onSubmit={handleQuickSearch}
              className="relative w-full max-w-md hidden sm:block"
            >
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
                placeholder="Search hackathons, internships, skills..."
                aria-label="Search opportunities"
                className="h-9 w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] pl-9 pr-3 text-sm text-[var(--ink-primary)] placeholder:text-slate-400 focus-visible:outline-2 focus-visible:outline-[var(--brand-primary)]"
              />
            </form>
          </div>

          <div className="flex items-center gap-2.5">
            {user && !user.onboarding_completed && pathname !== "/onboarding" && (
              <Link href="/onboarding">
                <Badge variant="warning" className="cursor-pointer">
                  Finish onboarding
                </Badge>
              </Link>
            )}
            <Link
              href="/dashboard#notifications"
              aria-label="Notifications"
              className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-[var(--brand-primary)] px-1 text-[10px] font-semibold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>
            <Link
              href="/profile"
              className="hidden sm:inline-flex items-center gap-2 rounded-lg border border-[var(--border-subtle)] px-2.5 py-1.5 text-xs font-medium text-[var(--ink-secondary)] hover:bg-slate-50"
            >
              <UserCircle className="h-4 w-4 text-[var(--brand-primary)]" />
              <span className="max-w-[140px] truncate">
                {user?.full_name || "Account"}
              </span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
