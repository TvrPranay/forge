import type { NextConfig } from "next";

const config: NextConfig = {
  poweredByHeader: false,
  // Large uploads pass through the same-origin proxy.
  experimental: { proxyTimeout: 300_000, proxyClientMaxBodySize: "210mb" },
  outputFileTracingIncludes: { "/": ["./ui/pages/home/template.html"] },
  // The browser talks to the API on the same origin, so session and CSRF cookies stay first-party.
  async rewrites() {
    const backend = process.env.BACKEND_URL ?? "http://localhost:8000";
    const hasBackend = Boolean(process.env.BACKEND_URL);
    return {
      // Service-to-service routes are never reachable through the public site.
      beforeFiles: [{ source: "/api/v1/internal/:path*", destination: "/_blocked" }],
      // Without a backend, app/api answers: sample data in demo mode, otherwise a clear error.
      afterFiles: hasBackend ? [{ source: "/api/:path*", destination: `${backend}/api/:path*` }] : [],
      fallback: [],
    };
  },
  async redirects() {
    return [{ source: "/auth", destination: "/login", permanent: false }];
  },
  async headers() {
    return [{ source: "/:path*", headers: [
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'" },
      { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
    ] }];
  },
};
export default config;
