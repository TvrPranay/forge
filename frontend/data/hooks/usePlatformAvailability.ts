"use client";
import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@data/query-keys";
import { isPlatformAvailable } from "@data/services/healthService";

export const usePlatformAvailability = () =>
  useQuery({ queryKey: queryKeys.health, queryFn: ({ signal }) => isPlatformAvailable(signal) });
