import type { z } from "zod";
import { API_BASE_URL, API_TIMEOUT_MS } from "@data/constants/env";
import { ApiError } from "./errors";

type Options<T> = {
  schema: z.ZodType<T>;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
  idempotencyKey?: string;
};

/** Supplied by the authentication phase; returns headers such as Authorization or CSRF. */
let authHeaders: () => Record<string, string> = () => ({});
export const setAuthHeaderProvider = (provider: typeof authHeaders) => {
  authHeaders = provider;
};

/** Read just before each write, because signing in rotates it. */
async function csrfToken(signal: AbortSignal): Promise<string | undefined> {
  const response = await fetch(`${API_BASE_URL}/auth/csrf`, { credentials: "include", signal });
  return ((await response.json()) as { data?: { csrf_token?: string } }).data?.csrf_token;
}

export async function apiRequest<T>(path: string, options: Options<T>): Promise<T> {
  const { schema, method = "GET", body, signal, timeoutMs = API_TIMEOUT_MS, idempotencyKey } = options;
  const timeout = AbortSignal.timeout(timeoutMs);
  let response: Response;
  try {
    const csrf = method === "GET" ? undefined : await csrfToken(timeout);
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      credentials: "include",
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
      headers: {
        Accept: "application/json",
        ...(body !== undefined && { "Content-Type": "application/json" }),
        ...(idempotencyKey && { "Idempotency-Key": idempotencyKey }),
        ...(csrf && { "X-CSRFToken": csrf }),
        ...authHeaders(),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (cause) {
    if (signal?.aborted) throw cause;
    throw timeout.aborted
      ? new ApiError("The request timed out.", "timeout", 0)
      : new ApiError("Could not reach the server.", "network_error", 0);
  }

  if (response.status === 204) return schema.parse(undefined);
  const json: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const e = (json as { error?: { code?: string; message?: string; details?: unknown; request_id?: string } } | null)?.error;
    throw new ApiError(e?.message ?? "Request failed.", e?.code ?? "http_error", response.status, e?.details, e?.request_id);
  }
  const parsed = schema.safeParse((json as { data?: unknown } | null)?.data);
  if (!parsed.success) throw new ApiError("Unexpected response from the server.", "invalid_response", response.status, parsed.error.issues);
  return parsed.data;
}
