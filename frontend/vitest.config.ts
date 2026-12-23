import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const dir = (p: string) => fileURLToPath(new URL(p, import.meta.url));

export default defineConfig({
  resolve: { alias: { "@ui": dir("./ui"), "@data": dir("./data") } },
  test: { include: ["ui/tests/**/*.test.ts"], environment: "node" },
});
