import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MY WEALTH AI | Personal Financial Intelligence System",
  description: "Private single-owner AI-powered wealth intelligence command center in Hindi, Marathi, and English.",
  manifest: "/manifest.json",
  icons: {
    icon: "/icon.svg",
    apple: "/icon.svg",
  },
};

export const viewport: Viewport = {
  themeColor: "#00ff9d",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="hi" className="dark">
      <body className="cyber-grid-bg antialiased selection:bg-[#00ff9d]/25 selection:text-[#00ff9d]">
        {children}
      </body>
    </html>
  );
}
