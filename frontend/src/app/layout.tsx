import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/SiteHeader";

export const metadata: Metadata = {
  title: "Kariyer Pusulası — Esenler",
  description: "Becerini öğren, belgelendir, kazan. Esenler Belediyesi'nin ücretsiz kariyer platformu.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr">
      <body className="min-h-screen bg-warm-50">
        <SiteHeader />

        {/* Page */}
        <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
          {children}
        </main>

        {/* Footer strip */}
        <footer className="mt-16 py-6 text-center text-xs text-gray-400 border-t border-gray-100">
          Esenler Belediyesi · Kariyer Pusulası · Kişisel veri saklanmaz
        </footer>
      </body>
    </html>
  );
}
