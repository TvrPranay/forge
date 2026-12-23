import { healthRepository } from "@data/repositories/healthRepository";

export async function isPlatformAvailable(signal?: AbortSignal): Promise<boolean> {
  return (await healthRepository.ready(signal)).status === "ok";
}
