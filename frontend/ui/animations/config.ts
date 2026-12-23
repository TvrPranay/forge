import { durations, easings } from "@ui/design-system/tokens";

/** Only transform, opacity and clip-path are animated, to stay smooth on phones. */
export const maskReveal = {
  hidden: { clipPath: "inset(0 0 100% 0)" },
  visible: { clipPath: "inset(0 0 0% 0)", transition: { duration: durations.slow, ease: easings.mask } },
};
