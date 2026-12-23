"use client";
import * as Radix from "@radix-ui/react-dialog";
import type { ReactNode } from "react";

/** Accessible dialog: focus trap, Escape to close, labelled title. */
export function Dialog({ trigger, title, description, children }: { trigger: ReactNode; title: string; description: string; children: ReactNode }) {
  return (
    <Radix.Root>
      <Radix.Trigger asChild>{trigger}</Radix.Trigger>
      <Radix.Portal>
        <Radix.Overlay className="fixed inset-0 z-[var(--z-dialog)] bg-black/50" />
        <Radix.Content className="safe-bottom fixed inset-x-0 bottom-0 z-[var(--z-dialog)] max-h-[90dvh] overflow-auto border-t-4 border-orange bg-white p-6 sm:inset-auto sm:left-1/2 sm:top-1/2 sm:w-[32rem] sm:-translate-x-1/2 sm:-translate-y-1/2">
          <Radix.Title className="font-display text-title font-display uppercase">{title}</Radix.Title>
          <Radix.Description className="mt-1 text-grey">{description}</Radix.Description>
          <div className="mt-4">{children}</div>
          <Radix.Close className="touch absolute right-2 top-2" aria-label="Close">✕</Radix.Close>
        </Radix.Content>
      </Radix.Portal>
    </Radix.Root>
  );
}
