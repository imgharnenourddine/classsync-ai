"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Popup({ title, description, trigger, children, drawer = false }: {
  title: string;
  description: string;
  trigger: ReactNode;
  children: ReactNode | ((close: () => void) => ReactNode);
  drawer?: boolean;
}) {
  const [open, setOpen] = useState(false);
  return <Dialog.Root open={open} onOpenChange={setOpen}>
    <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="dialog-scrim fixed inset-0 z-40 bg-foreground/35 backdrop-blur-[2px]" />
      <Dialog.Content className={cn(
        "fixed z-50 overflow-y-auto border bg-card shadow-xl shadow-primary/10 outline-none",
        drawer
          ? "inset-y-0 left-0 w-[min(20rem,90vw)] p-5"
          : "dialog-panel left-1/2 top-1/2 max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl p-5 sm:p-6",
      )}>
        <div className="mb-5 pr-8">
          <Dialog.Title className="text-xl font-semibold tracking-tight">{title}</Dialog.Title>
          <Dialog.Description className="mt-1 text-sm leading-relaxed text-muted-foreground">{description}</Dialog.Description>
        </div>
        <Dialog.Close aria-label="Close dialog" className="absolute right-4 top-4 grid size-9 place-items-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring">
          <X size={17} />
        </Dialog.Close>
        {typeof children === "function" ? children(() => setOpen(false)) : children}
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
