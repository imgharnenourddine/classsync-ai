"use client";

import ReactMarkdown from "react-markdown";

export function ChatMarkdown({
  text,
  tone = "assistant",
}: {
  text: string;
  tone?: "assistant" | "user";
}) {
  const isUser = tone === "user";

  return (
    <div
      className={
        isUser
          ? "space-y-2 text-sm leading-relaxed text-primary-foreground"
          : "space-y-2 text-sm leading-relaxed text-foreground"
      }
    >
      <ReactMarkdown
        components={{
          p: ({ children }) => <p className="m-0">{children}</p>,
          ul: ({ children }) => (
            <ul className="m-0 list-disc space-y-1 pl-5">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="m-0 list-decimal space-y-1 pl-5">{children}</ol>
          ),
          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
          strong: ({ children }) => (
            <strong className="font-semibold">{children}</strong>
          ),
          em: ({ children }) => <em className="italic">{children}</em>,
          h1: ({ children }) => (
            <h3 className="m-0 text-base font-semibold">{children}</h3>
          ),
          h2: ({ children }) => (
            <h3 className="m-0 text-base font-semibold">{children}</h3>
          ),
          h3: ({ children }) => (
            <h4 className="m-0 text-sm font-semibold">{children}</h4>
          ),
          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noreferrer"
              className="underline underline-offset-2"
            >
              {children}
            </a>
          ),
          code: ({ children }) => (
            <code
              className={
                isUser
                  ? "rounded bg-primary-foreground/15 px-1 py-0.5 font-mono text-[0.85em]"
                  : "rounded bg-muted px-1 py-0.5 font-mono text-[0.85em]"
              }
            >
              {children}
            </code>
          ),
          pre: ({ children }) => (
            <pre
              className={
                isUser
                  ? "overflow-x-auto rounded-md bg-primary-foreground/10 p-3 text-xs"
                  : "overflow-x-auto rounded-md bg-muted p-3 text-xs"
              }
            >
              {children}
            </pre>
          ),
          blockquote: ({ children }) => (
            <blockquote className="border-l-2 border-border pl-3 text-muted-foreground">
              {children}
            </blockquote>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
