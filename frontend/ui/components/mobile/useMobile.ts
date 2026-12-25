import { useSyncExternalStore } from "react";

/** True below the desktop breakpoint. The server and first paint assume desktop. */
export const PHONE = "(max-width: 899px)";
const subscribe = (notify: () => void) => {
  const query = window.matchMedia(PHONE);
  query.addEventListener("change", notify);
  return () => query.removeEventListener("change", notify);
};
export const useMobile = () => useSyncExternalStore(subscribe, () => window.matchMedia(PHONE).matches, () => false);
