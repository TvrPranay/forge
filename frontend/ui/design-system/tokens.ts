/** Values needed in TypeScript. CSS tokens live in tokens.css; keep the two in step (tested). */
export const colors = {
  white: "#ffffff", black: "#111113", orange: "#f46a1b", grey: "#6b6d73",
  surface: "#f7f7f8", border: "#d9dadd",
  success: "#1f7a4d", warning: "#9a6400", error: "#b3261e",
} as const;

export const breakpoints = { sm: 640, md: 900, lg: 1280 } as const;
export const durations = { fast: 0.25, base: 0.55, slow: 1.1 } as const;
export const easings = { mask: [0.77, 0, 0.18, 1], settle: [0.16, 1, 0.3, 1] } as const;
export const zIndex = { nav: 50, progress: 60, dialog: 200, intro: 300 } as const;
