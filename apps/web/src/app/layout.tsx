import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AppStoreProvider } from "@/components/AppStoreProvider";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "B2B Sales Customer Knowledge Graph",
  description:
    "Evidence-backed, bi-temporal customer knowledge graph and revenue intelligence hub.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="font-sans antialiased">
        <AppStoreProvider>
          <AppShell>{children}</AppShell>
        </AppStoreProvider>
      </body>
    </html>
  );
}
