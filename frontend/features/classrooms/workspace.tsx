"use client";

import { BookOpen, Brain, ChevronRight, LogOut, PanelLeft, Settings2 } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { Brand } from "@/components/brand";
import { Button } from "@/components/ui/button";
import { Popup } from "@/components/ui/dialog";
import { useSession } from "@/features/auth/session";
import { cn } from "@/lib/utils";
import type { Role } from "@/types/api";

export function Workspace({ children, role }: { children: ReactNode; role: Role }) {
  const { user, loading, signOut, workspace } = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const base = `/${role}`;
  const context = role === "teacher" ? "Teaching workspace" : "Student workspace";
  const page = pathname.includes("/sessions/") ? "Lecture room"
    : pathname.includes("/classes/") ? "Class details"
    : pathname.endsWith("/memory") ? "Learning memory"
    : pathname.includes("/pdr/") ? "Discovery practice" : "Classes";

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    else if (user.role !== role) router.replace(`/${user.role}`);
  }, [user, loading, role, router]);

  if (!user || user.role !== role) return <main className="grid min-h-dvh place-items-center p-6" role="status">
    <div className="space-y-3"><Brand /><p className="text-sm text-muted-foreground">Opening your workspace…</p></div>
  </main>;

  const links = [
    { href: base, label: "Classes", Icon: BookOpen, active: !pathname.endsWith("/memory") },
    ...(role === "student" ? [{ href: "/student/memory", label: "Learning memory", Icon: Brain, active: pathname.endsWith("/memory") }] : []),
  ];
  const initials = user.display_name.trim().split(/\s+/).slice(0, 2).map((name) => name[0]).join("").toUpperCase();
  function navigation(close?: () => void) {
    return <nav aria-label="Workspace navigation" className="space-y-1">
      {links.map(({ href, label, Icon, active }) => <Link key={href} href={href} onClick={close} aria-current={active ? "page" : undefined}
        className={cn("flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium text-muted-foreground hover:bg-card hover:text-foreground",
          active && "bg-accent font-semibold text-primary hover:bg-accent hover:text-primary")}>
        <Icon size={17} aria-hidden="true" />{label}
      </Link>)}
    </nav>;
  }

  return <div className={cn("min-h-dvh gap-1 bg-background lg:grid", !collapsed && "lg:grid-cols-[15rem_minmax(0,1fr)]")}>
    <a href="#workspace-content" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-card focus:p-3">Skip to content</a>
    {!collapsed && <aside className="sticky top-0 hidden h-dvh flex-col p-4 lg:flex">
      <p className="px-3 pt-3 text-sm font-semibold">{context}</p>
      <div className="mt-7 space-y-2">
        <p className="px-3 text-xs font-semibold text-muted-foreground">Workspace</p>
        {navigation()}
      </div>
      <div className="mt-auto border-t pt-4">
        <div className="flex items-center gap-2.5 px-2">
          <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-accent text-xs font-bold text-primary">{initials}</span>
          <span className="min-w-0"><span className="block truncate text-sm font-semibold">{user.display_name}</span><span className="block text-xs capitalize text-muted-foreground">{role}</span></span>
        </div>
      </div>
    </aside>}
    <div className="min-w-0 bg-card lg:my-2 lg:mr-2 lg:rounded-xl lg:border">
      <header className="sticky top-0 z-20 flex min-h-14 items-center justify-between gap-2 rounded-t-[inherit] border-b bg-card/95 px-4 backdrop-blur sm:px-6">
        <div className="flex min-w-0 items-center gap-2 text-sm">
          <div className="lg:hidden">
            <Popup title="Workspace" description={context} drawer trigger={<Button variant="ghost" size="icon" aria-label="Open navigation"><PanelLeft size={17} /></Button>}>
              {(close) => navigation(close)}
            </Popup>
          </div>
          <Button variant="ghost" size="icon" className="hidden lg:inline-flex" aria-label={collapsed ? "Show sidebar" : "Hide sidebar"} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}><PanelLeft size={17} /></Button>
          <Link href={base} className="flex shrink-0 items-center rounded-md" aria-label="ClassSync AI home"><Brand /></Link>
          <span className="hidden h-4 border-l sm:block" aria-hidden="true" />
          <nav aria-label="Breadcrumb" className="hidden min-w-0 items-center gap-2 sm:flex">
            {page !== "Classes" && <><Link className="text-muted-foreground hover:text-primary" href={base}>Classes</Link><ChevronRight size={13} className="shrink-0 text-muted-foreground" /></>}
            <span className="truncate font-semibold" aria-current="page">{page}</span>
          </nav>
        </div>
        <div className="flex shrink-0 items-center gap-1 sm:gap-2">
        <span role="status" className="inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs text-muted-foreground">
          <span className={cn("size-1.5 rounded-full", workspace.status === "Live" ? "bg-primary" : "bg-muted-foreground")} />
          {workspace.status}
        </span>
        <Popup title="Your account" description={user.email} trigger={<Button variant="ghost" size="icon" aria-label="Account options"><Settings2 size={17} /></Button>}>
          {(close) => <Button variant="outline" onClick={() => { close(); signOut(); }}><LogOut size={16} />Sign out</Button>}
        </Popup>
        </div>
      </header>
      <main id="workspace-content" className="mx-auto min-w-0 max-w-[88rem] space-y-7 px-4 py-6 sm:px-7 sm:py-8 xl:px-10">{children}</main>
    </div>
  </div>;
}
