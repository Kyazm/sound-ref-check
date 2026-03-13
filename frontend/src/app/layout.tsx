import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "MixTeach - ミックス分析ツール",
  description: "リファレンスとインプットの音源を比較分析するAIツール",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ja">
      <body
        className={`${geistSans.variable} ${geistMono.variable} min-h-screen bg-gray-900 text-gray-100 antialiased`}
      >
        <header className="border-b border-gray-800 bg-gray-950">
          <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="text-xl font-bold text-blue-400">
              MixTeach
            </Link>
            <div className="flex gap-6 text-sm">
              <Link
                href="/"
                className="text-gray-300 transition-colors hover:text-white"
              >
                音源分析
              </Link>
              <Link
                href="/record"
                className="text-gray-300 transition-colors hover:text-white"
              >
                録音分析
              </Link>
              <Link
                href="/history"
                className="text-gray-300 transition-colors hover:text-white"
              >
                履歴
              </Link>
              <Link
                href="/settings"
                className="text-gray-300 transition-colors hover:text-white"
              >
                設定
              </Link>
            </div>
          </nav>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
