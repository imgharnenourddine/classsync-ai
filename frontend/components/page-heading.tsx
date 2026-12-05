import type { ReactNode } from "react";

export function PageHeading({ title, description, action, children }: {
  title: string;
  description?: string;
  action?: ReactNode;
  children?: ReactNode;
}) {
  return <header className="space-y-4">
    {children}
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="break-words text-3xl font-semibold tracking-tight sm:text-[2.4rem] sm:leading-tight">{title}</h1>
        {description && <p className="mt-2 max-w-2xl whitespace-pre-wrap break-words text-sm leading-relaxed text-muted-foreground">{description}</p>}
      </div>
      {action}
    </div>
  </header>;
}
