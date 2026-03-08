import type { Metadata } from "next";
import { Sora } from "next/font/google";
import "./globals.css";
import { ToastProvider } from "@/components/ToastProvider";

const sora = Sora({ subsets: ["latin"], variable: "--font-sora" });

export const metadata: Metadata = {
  title: "DSPM Admin",
  description: "DSPM administration console",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={sora.variable}>
      <body className="min-h-screen font-[var(--font-sora)]">
        <ToastProvider>{children}</ToastProvider>
      </body>
    </html>
  );
}
