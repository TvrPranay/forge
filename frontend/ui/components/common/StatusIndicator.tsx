import { cn } from "./cn";

const tones = { success: "bg-success", warning: "bg-warning", error: "bg-error", neutral: "bg-grey" } as const;

export function StatusIndicator({ tone, label }: { tone: keyof typeof tones; label: string }) {
  return (
    <span className="inline-flex items-center gap-2 font-mono text-meta uppercase">
      <span aria-hidden className={cn("size-2", tones[tone])} />
      {label}
    </span>
  );
}
