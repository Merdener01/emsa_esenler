"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";
import { useUserStore } from "@/lib/store";

export default function HomePage() {
  const [pseudonym, setPseudonym] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  const setPseudonymStore = useUserStore((s) => s.setPseudonym);

  async function handleLogin() {
    const name = pseudonym.trim();
    if (!name) return;
    setLoading(true);
    setError("");
    try {
      await login(name);
      setPseudonymStore(name);
      router.push("/careers");
    } catch (e: any) {
      setError("Bir sorun çıktı. Tekrar deneyin.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col items-center gap-12">
      {/* Hero */}
      <section className="w-full relative overflow-hidden rounded-4xl bg-gradient-to-br from-brand-primary via-brand-purple to-brand-dark text-white text-center py-16 px-6">
        <div className="bg-grid absolute inset-0 opacity-20" />
        <div className="relative z-10 flex flex-col items-center gap-4">
          <div className="text-6xl animate-bounce-in">🧭</div>
          <h1 className="text-4xl sm:text-5xl font-extrabold leading-tight tracking-tight">
            Kariyer yolculuğun<br />başlıyor
          </h1>
          <p className="text-white/80 text-lg max-w-md">
            Seviyeni ölçüyoruz, sana özel bir yol haritası çiziyoruz.<br />
            Bir video, bir test, bir adım.
          </p>
        </div>

        {/* Floating badges */}
        <div className="absolute top-6 left-8 bg-white/15 backdrop-blur-sm rounded-2xl px-3 py-2 text-sm font-semibold hidden sm:block">
          🏅 100+ öğrenci rozetledi
        </div>
        <div className="absolute bottom-6 right-8 bg-white/15 backdrop-blur-sm rounded-2xl px-3 py-2 text-sm font-semibold hidden sm:block">
          ⚡ Ortalama 8 dk/adım
        </div>
      </section>

      {/* Login card */}
      <div className="w-full max-w-sm flex flex-col gap-5 -mt-4">
        <div className="card p-8 flex flex-col gap-5 shadow-lift">
          <div className="text-center">
            <p className="font-bold text-gray-900 text-lg">Merhaba! 👋</p>
            <p className="text-gray-500 text-sm mt-1">
              Takma adınla giriş yap, hepsi bu kadar.
            </p>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
              Takma Ad
            </label>
            <input
              className="input-field"
              placeholder="Örn: ahmet42, defne_k ..."
              value={pseudonym}
              onChange={(e) => setPseudonym(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleLogin()}
              autoFocus
            />
          </div>

          {error && (
            <div className="bg-brand-rose2 text-brand-rose rounded-xl px-4 py-2.5 text-sm font-medium">
              {error}
            </div>
          )}

          <button
            onClick={handleLogin}
            disabled={loading || !pseudonym.trim()}
            className="btn-primary w-full text-base shadow-lift"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                Giriş yapılıyor...
              </span>
            ) : (
              "Başla →"
            )}
          </button>

          <p className="text-xs text-gray-400 text-center leading-relaxed">
            🔒 Ad, soyad veya TC numarası istemiyoruz.
            Takma adın sadece ilerlemenizi takip eder.
          </p>
        </div>
      </div>

      {/* Feature cards */}
      <div className="w-full grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          {
            icon: "🗺️",
            color: "bg-brand-light",
            iconBg: "bg-brand-primary",
            title: "Kişisel Yol Haritası",
            desc: "Seviyene göre otomatik tasarlanan bir öğrenme yolu.",
          },
          {
            icon: "🎥",
            color: "bg-brand-amber2",
            iconBg: "bg-brand-amber",
            title: "İzle & Test Et",
            desc: "Kısa videolar, akıllı sorular. Sıkılmadan öğren.",
          },
          {
            icon: "🏅",
            color: "bg-brand-green2",
            iconBg: "bg-brand-green",
            title: "Rozet Kazan",
            desc: "Her adımda ilerleme rozeti. Portfolyona ekle.",
          },
        ].map((f) => (
          <div key={f.title} className={`card p-5 flex flex-col gap-3 ${f.color} border-0`}>
            <div
              className={`w-10 h-10 ${f.iconBg} rounded-2xl flex items-center justify-center text-xl text-white shadow-sm`}
            >
              {f.icon}
            </div>
            <div>
              <div className="font-bold text-gray-900 text-sm">{f.title}</div>
              <div className="text-xs text-gray-500 mt-0.5 leading-relaxed">{f.desc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
