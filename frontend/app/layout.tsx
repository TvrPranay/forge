import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "@ui/styles/globals.css";
import { Providers } from "@ui/layouts/Providers";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "http://localhost:3000"),
  openGraph: { siteName: "FORGE 2027", type: "website" },
  title: { default: "FORGE 2027 / Edition 01", template: "%s · FORGE 2027" },
  description: "National technology hackathon. Powered by Teklozy.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#ffffff" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
