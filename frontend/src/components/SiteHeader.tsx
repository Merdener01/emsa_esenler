"use client";

import Link from "next/link";
import { useUserStore } from "@/lib/store";

export function SiteHeader() {
  const pseudonym = useUserStore((s) => s.pseudonym);

  return (
    <header className="sticky top-0 z-30 bg-white/80 backdrop-blur-md border-b border-gray-100">
      <div className="max-w-5xl mx-auto px-6 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href={pseudonym ? "/careers" : "/"} className="flex items-center gap-2.5">
          <div className="w-9 h-9 bg-brand-primary rounded-xl flex items-center justify-center shadow-lift">
            <span className="text-white text-lg">🧭</span>
          </div>
          <div>
            <div className="font-bold text-gray-900 text-sm leading-tight">Kariyer Pusulası</div>
            <div className="text-[10px] text-gray-400 leading-tight">Esenler Belediyesi</div>
          </div>
        </Link>

        {/* Right side */}
        <div className="flex items-center gap-2">
          {pseudonym ? (
            <Link
              href="/profile"
              className="flex items-center gap-2 pill bg-brand-light text-brand-primary hover:bg-brand-primary hover:text-white transition-colors"
            >
              <span className="w-5 h-5 rounded-full bg-brand-primary text-white text-[10px] flex items-center justify-center font-bold">
                {pseudonym.charAt(0).toUpperCase()}
              </span>
              <span className="text-xs font-semibold">{pseudonym}</span>
            </Link>
          ) : (
            <div className="pill bg-brand-light text-brand-primary">
              <span>✦</span>
              <span>Ücretsiz &amp; Gizli</span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
