import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AppStoreProvider } from "@/components/AppStoreProvider";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "Customer Hub for B2B Sales",
  description:
    "See clear, backed-up facts about your B2B customers in one place.",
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
    <html lang="en" className="light">
      <body className="font-sans antialiased">
        <AppStoreProvider>
          <AppShell>{children}</AppShell>
        </AppStoreProvider>
      </body>
    </html>
  );
}
