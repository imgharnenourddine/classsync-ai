import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SessionProvider } from "@/features/auth/session";
import "@fontsource-variable/geist";
import "./globals.css";

export const metadata: Metadata = { title: "ClassSync AI", icons: { icon: "/classsync.svg" }, description: "Your ClassSync classrooms and course materials." };

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body className="min-h-screen antialiased"><SessionProvider>{children}</SessionProvider></body></html>;
}
