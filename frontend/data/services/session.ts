"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import { apiRequest } from "@data/api/client";
import { ApiError } from "@data/api/errors";

export const userSchema = z.object({
  id: z.string(), email: z.string(), full_name: z.string(), phone: z.string(),
  role: z.string(), capabilities: z.array(z.string()), mfa: z.boolean(),
  recovery_codes: z.array(z.string()).nullish(),
});
export type User = z.infer<typeof userSchema>;

export function useUser() {
  return useQuery({
    queryKey: ["me"],
    retry: false,
    queryFn: async () => {
      try {
        return await apiRequest("/auth/me", { schema: userSchema });
      } catch (e) {
        if (e instanceof ApiError && (e.status === 401 || e.status === 403)) return null;
        throw e;
      }
    },
  });
}

export function useSignOut(to: string) {
  const client = useQueryClient();
  return async (everywhere = false) => {
    await apiRequest(everywhere ? "/auth/logout-all" : "/auth/logout", { method: "POST", schema: z.undefined() });
    client.clear();
    window.location.assign(to);
  };
}

/** Typed by the caller; the server is the source of truth for validation. */
export const send = <T = { message?: string }>(path: string, body?: unknown, method: "POST" | "PATCH" | "PUT" | "DELETE" = "POST") =>
  apiRequest<T>(path, { method, body, schema: z.custom<T>() });
export const get = <T>(path: string) => apiRequest<T>(path, { schema: z.custom<T>() });
