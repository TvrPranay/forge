import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "@data/api/errors";

export const createQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: (count, error) => count < 2 && error instanceof ApiError && error.retryable,
      },
      // Writes are never retried automatically.
      mutations: { retry: false },
    },
  });
