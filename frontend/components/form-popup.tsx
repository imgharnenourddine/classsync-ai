"use client";

import type { ReactNode } from "react";
import { ActionForm } from "@/components/action-form";
import { Popup } from "@/components/ui/dialog";

export function FormPopup({ title, description, action, trigger, children, run }: {
  title: string;
  description: string;
  action: string;
  trigger: ReactNode;
  children?: ReactNode;
  run: (fields: FormData) => Promise<unknown>;
}) {
  return <Popup title={title} description={description} trigger={trigger}>
    {(close) => <ActionForm action={action} run={async (fields) => { await run(fields); close(); }}>
      {children}
    </ActionForm>}
  </Popup>;
}
