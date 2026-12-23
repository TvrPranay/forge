"use client";
import { LazyMotion, domAnimation, m, useReducedMotion } from "framer-motion";
import type { ReactNode } from "react";
import { maskReveal } from "@ui/animations/config";

export function Reveal({ children, className }: { children: ReactNode; className?: string }) {
  const reduce = useReducedMotion();
  if (reduce) return <div className={className}>{children}</div>;
  // The observed wrapper is never clipped, so it can always intersect the viewport.
  return (
    <LazyMotion features={domAnimation} strict>
      <m.div className={className} initial="hidden" whileInView="visible" viewport={{ once: true }}>
        <m.div variants={maskReveal}>{children}</m.div>
      </m.div>
    </LazyMotion>
  );
}
