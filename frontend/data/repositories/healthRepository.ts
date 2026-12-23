import { apiRequest } from "@data/api/client";
import { healthSchema } from "@data/schemas/health";

export const healthRepository = {
  ready: (signal?: AbortSignal) => apiRequest("/health/ready", { schema: healthSchema, signal }),
};
