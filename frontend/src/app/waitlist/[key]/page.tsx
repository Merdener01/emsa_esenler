"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useUserStore } from "@/lib/store";

const CAREER_TITLES: Record<string, string> = {
  accounting: "Muhasebe & Finans",
  culinary: "Aşçılık & Pastacılık",
  tailoring: "Terzilik & Moda",
  beauty: "Kuaförlük & Güzellik",
  photography: "Fotoğrafçılık & Video",
};

export default function WaitlistPage() {
  const { key } = useParams<{ key: string }>();
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  if (!pseudonym) {
    router.replace("/");
    return null;
  }

  const title = CAREER_TITLES[key] ?? key;

  async function handleSubmit() {
    if (!email.trim() || !email.includes("@")) {
      setError("Geçerli bir e-posta adresi girin.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), career_key: key }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        if (res.status === 409) {
          setDone(true);
          return;
        }
        throw new Error(data.detail ?? "Bir hata oluştu.");
      }
      setDone(true);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (done) {
    return (
      <div className="max-w-sm mx-auto flex flex-col gap-6 animate-bounce-in text-center">
        <div className="card p-10 flex flex-col items-center gap-5">
          <div className="w-20 h-20 bg-brand-green rounded-full flex items-center justify-center text-4xl shadow-lift">
            ✓
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-gray-900">Kaydedildi! 🎉</h1>
            <p className="text-gray-500 mt-2 text-sm leading-relaxed">
              <strong>{title}</strong> yolculuğu açıldığında seni e-posta ile haberdar edeceğiz.
            </p>
          </div>
          <button
            onClick={() => router.push("/careers")}
            className="btn-primary w-full"
          >
            Kariyer Listesine Dön
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-sm mx-auto flex flex-col gap-6 animate-fade-up">
      {/* Back */}
      <button
        onClick={() => router.push(`/career/${key}`)}
        className="self-start flex items-center gap-2 text-sm text-gray-400 hover:text-gray-700 transition-colors"
      >
        ← Geri
      </button>

      <div className="card p-8 flex flex-col gap-6">
        <div className="text-center flex flex-col gap-3">
          <div className="text-5xl">🔔</div>
          <h1 className="text-xl font-extrabold text-gray-900">
            {title} açılıyor!
          </h1>
          <p className="text-gray-500 text-sm leading-relaxed">
            Bu kariyer yolculuğu hazırlanıyor. Açıldığında ilk öğrenenlerden biri olmak için e-postanı bırak.
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <label className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
            E-posta Adresi
          </label>
          <input
            type="email"
            className="input-field"
            placeholder="ornek@email.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
            autoFocus
          />
          {error && (
            <p className="text-brand-rose text-xs font-medium">{error}</p>
          )}
        </div>

        <button
          onClick={handleSubmit}
          disabled={loading || !email.trim()}
          className="btn-primary w-full"
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
              Kaydediliyor...
            </span>
          ) : (
            "Beni Haberdar Et ✓"
          )}
        </button>

        <p className="text-xs text-gray-400 text-center">
          🔒 E-postanı yalnızca bu bildirim için kullanırız.
        </p>
      </div>
    </div>
  );
}
