import { z } from "zod";

export const healthSchema = z.object({
  status: z.enum(["ok", "degraded"]),
  checks: z.record(z.string(), z.enum(["ok", "failed"])),
});
export type Health = z.infer<typeof healthSchema>;
