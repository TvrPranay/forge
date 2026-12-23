# Design system
Tokens: `frontend/ui/design-system/tokens.css` (CSS) and `tokens.ts` (TypeScript), kept in step by a test.
White background, black `#111113`, orange `#f46a1b`. Big Shoulders Display, Inter, IBM Plex Mono
(matched by eye to the mockups; confirm with the designer).
Motion uses transform, opacity and clip-path only and respects reduced motion.
Phones may use different layouts: bottom-sheet dialogs, drawer navigation, 44px touch targets, safe areas.
Orange on white is about 3:1: use it for large text and accents, not small body copy.
