/** The only place the API address is read. NEXT_PUBLIC_ values are visible to browsers. */
export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1").replace(/\/$/, "");
export const API_TIMEOUT_MS = 10_000;
