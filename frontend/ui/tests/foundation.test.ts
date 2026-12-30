import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { z } from "zod";
import { apiRequest } from "@data/api/client";
import { isDemoMode } from "@data/constants/demo";
import { teamFeeInr } from "@data/validators/team";
import { colors } from "@ui/design-system/tokens";

afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs(); });
const reply = (status: number, body: unknown) => vi.stubGlobal("fetch", async () => new Response(JSON.stringify(body), { status }));

describe("design tokens", () => {
  it("match between TypeScript and CSS", () => {
    const css = readFileSync(new URL("../design-system/tokens.css", import.meta.url), "utf8");
    for (const [name, value] of Object.entries(colors)) expect(css).toContain(`--color-${name}: ${value};`);
  });
});

describe("demo mode", () => {
  it("needs an explicit switch and never replaces a real backend", () => {
    vi.stubEnv("BACKEND_URL", ""); vi.stubEnv("FORGE_DEMO_MODE", "");
    expect(isDemoMode()).toBe(false);
    vi.stubEnv("FORGE_DEMO_MODE", "true");
    expect(isDemoMode()).toBe(true);
    vi.stubEnv("BACKEND_URL", "http://backend:8000");
    expect(isDemoMode()).toBe(false);
  });
});

describe("team fee", () => {
  it("matches the blueprint table", () => expect([2, 3, 4, 5].map(teamFeeInr)).toEqual([800, 1200, 1600, 2000]));
  it("rejects invalid sizes", () => expect(() => teamFeeInr(6)).toThrow(RangeError));
});

describe("api client", () => {
  const schema = z.object({ n: z.number() });
  it("unwraps data", async () => {
    reply(200, { data: { n: 1 }, meta: { request_id: "x" } });
    await expect(apiRequest("/t", { schema })).resolves.toEqual({ n: 1 });
  });
  it("maps the error envelope", async () => {
    reply(403, { error: { code: "permission_denied", message: "No", request_id: "r1" } });
    await expect(apiRequest("/t", { schema })).rejects.toMatchObject({ code: "permission_denied", status: 403, requestId: "r1" });
  });
  it("rejects an unexpected shape", async () => {
    reply(200, { data: { n: "1" } });
    await expect(apiRequest("/t", { schema })).rejects.toMatchObject({ code: "invalid_response" });
  });
});
