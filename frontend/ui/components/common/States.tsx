import type { ReactNode } from "react";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-3 p-6 font-mono text-meta uppercase text-grey">
      <span aria-hidden className="size-3 animate-spin border-2 border-orange border-t-transparent" />
      {label}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="border border-dashed border-border p-8">
      <h2 className="text-title">{title}</h2>
      {children && <div className="mt-2 text-grey">{children}</div>}
    </div>
  );
}

export function ErrorState({ title, message, action }: { title: string; message: string; action?: ReactNode }) {
  return (
    <div role="alert" className="border-l-4 border-error bg-surface p-6">
      <h2 className="text-title">{title}</h2>
      <p className="mt-2">{message}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
