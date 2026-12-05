import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { Workspace } from "@/features/classrooms/workspace";

export default async function Layout({ children, params }: { children: ReactNode; params: Promise<{ role: string }> }) {
  const { role } = await params;
  if (role !== "student" && role !== "teacher") notFound();
  return <Workspace role={role}>{children}</Workspace>;
}
