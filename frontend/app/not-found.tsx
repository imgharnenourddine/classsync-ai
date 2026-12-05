import Link from "next/link";
import { Brand } from "@/components/brand";
import { buttonVariants } from "@/components/ui/button";

export default function NotFound() {
  return <main className="grid min-h-dvh place-items-center p-5">
    <section className="w-full max-w-md space-y-4 rounded-2xl border bg-card p-6 sm:p-8">
      <Brand />
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <p className="text-sm text-muted-foreground">Check the link or return to your workspace.</p>
      <Link href="/" className={buttonVariants()}>Open ClassSync AI</Link>
    </section>
  </main>;
}
