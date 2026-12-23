"use client";
import * as Radix from "@radix-ui/react-dialog";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { cn } from "@ui/components/common/cn";

export type NavItem = { href: string; label: string };

/** Inline links on wide screens, a drawer on phones. */
export function AppNav({ label, items }: { label: string; items: NavItem[] }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const links = items.map((i) => (
    <Link key={i.href} href={i.href} onClick={() => setOpen(false)} aria-current={path === i.href ? "page" : undefined}
      className={cn("touch inline-flex items-center px-2 text-sm font-semibold uppercase hover:text-orange", path === i.href && "text-orange")}>
      {i.label}
    </Link>
  ));
  return (
    <>
      <nav aria-label={label} className="hidden gap-4 md:flex">{links}</nav>
      <Radix.Root open={open} onOpenChange={setOpen}>
        <Radix.Trigger className="touch md:hidden" aria-label="Open menu">☰</Radix.Trigger>
        <Radix.Portal>
          <Radix.Overlay className="fixed inset-0 z-[var(--z-dialog)] bg-black/40" />
          <Radix.Content aria-describedby={undefined} className="safe-bottom fixed inset-y-0 right-0 z-[var(--z-dialog)] w-72 bg-white p-6">
            <Radix.Title className="font-mono text-meta uppercase text-grey">{label}</Radix.Title>
            <nav aria-label={label} className="mt-4 flex flex-col">{links}</nav>
            <Radix.Close className="touch absolute right-2 top-2" aria-label="Close menu">✕</Radix.Close>
          </Radix.Content>
        </Radix.Portal>
      </Radix.Root>
    </>
  );
}
