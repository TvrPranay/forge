import { useId, type InputHTMLAttributes, type LabelHTMLAttributes } from "react";
import { cn } from "@ui/components/common/cn";

export function Label({ className, ...props }: LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn("font-mono text-meta uppercase", className)} {...props} />;
}

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn("touch w-full border border-border bg-white px-3 aria-invalid:border-error", className)} {...props} />;
}

/** Label, input, hint and error wired together for screen readers. */
export function FormField({ label, hint, error, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string; error?: string }) {
  const id = useId();
  const note = error ?? hint;
  return (
    <div className="grid gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Input id={id} aria-invalid={error ? true : undefined} aria-describedby={note ? `${id}-note` : undefined} {...props} />
      {note && <p id={`${id}-note`} className={cn("text-sm", error ? "text-error" : "text-grey")}>{note}</p>}
    </div>
  );
}
