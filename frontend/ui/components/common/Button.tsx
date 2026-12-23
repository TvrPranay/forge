import type { ButtonHTMLAttributes } from "react";
import { cn } from "./cn";

const variants = {
  solid: "border-orange bg-orange text-white hover:border-black hover:bg-black",
  outline: "border-black bg-white text-black hover:bg-black hover:text-white",
  quiet: "border-border bg-white text-black hover:border-black",
} as const;

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof variants };

export function Button({ variant = "solid", className, type = "button", ...props }: ButtonProps) {
  return (
    <button
      type={type}
      className={cn("touch inline-flex items-center justify-center gap-2 border px-6 text-sm font-semibold uppercase transition-colors disabled:cursor-not-allowed disabled:opacity-50", variants[variant], className)}
      {...props}
    />
  );
}
