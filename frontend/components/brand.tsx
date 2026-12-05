export function Brand({ context }: { context?: string }) {
  return <span className="inline-flex min-w-0 items-center gap-2.5">
    <img src="/classsync.svg" alt="" width={36} height={36} className="size-9 shrink-0" />
    <span className="min-w-0">
      <span className="block whitespace-nowrap text-[15px] font-bold leading-tight tracking-tight">ClassSync <span className="text-primary">AI</span></span>
      {context && <span className="block text-xs leading-tight text-muted-foreground">{context}</span>}
    </span>
  </span>;
}
