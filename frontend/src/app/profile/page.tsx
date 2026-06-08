"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { myBadges, getTree, NodeSummary } from "@/lib/api";
import { useUserStore } from "@/lib/store";

const ACTIVE_JOURNEYS = [
  { key: "python",         title: "Python Programlama", icon: "🐍" },
  { key: "graphic_design", title: "Grafik Tasarım",     icon: "🎨" },
];

interface Badge {
  badge: string;
  awarded_at: string;
}

interface JourneyStat {
  key: string;
  title: string;
  icon: string;
  done: number;
  total: number;
}

export default function ProfilePage() {
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);
  const [badges, setBadges] = useState<Badge[]>([]);
  const [journeys, setJourneys] = useState<JourneyStat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!pseudonym) { router.replace("/"); return; }
    loadAll();
  }, [pseudonym]);

  async function loadAll() {
    if (!pseudonym) return;
    setLoading(true);
    try {
      const [badgeData, ...treeDatas] = await Promise.all([
        myBadges(pseudonym),
        ...ACTIVE_JOURNEYS.map((j) =>
          getTree(j.key, pseudonym).catch(() => [] as NodeSummary[])
        ),
      ]);
      setBadges(badgeData);
      setJourneys(
        ACTIVE_JOURNEYS.map((j, i) => {
          const nodes = treeDatas[i] as NodeSummary[];
          const done = nodes.filter((n) => n.state === "passed" || n.state === "skipped").length;
          return { ...j, done, total: nodes.length };
        })
      );
    } catch {
      // silently fail — show empty state
    } finally {
      setLoading(false);
    }
  }

  if (!pseudonym) return null;

  const totalDone = journeys.reduce((s, j) => s + j.done, 0);
  const totalSteps = journeys.reduce((s, j) => s + j.total, 0);

  return (
    <div className="max-w-2xl mx-auto flex flex-col gap-6 animate-fade-up">
      {/* Back */}
      <button
        onClick={() => router.push("/careers")}
        className="self-start flex items-center gap-2 text-sm text-gray-400 hover:text-gray-700 transition-colors"
      >
        ← Kariyer listesi
      </button>

      {/* User header */}
      <div className="card p-6 flex items-center gap-4">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-primary to-brand-purple flex items-center justify-center text-2xl text-white font-bold shadow-lift flex-shrink-0">
          {pseudonym.charAt(0).toUpperCase()}
        </div>
        <div>
          <h1 className="text-xl font-extrabold text-gray-900">{pseudonym}</h1>
          <span className="pill bg-brand-light text-brand-primary text-xs mt-1">Kariyer Yolcusu</span>
        </div>
      </div>

      {/* Stats */}
      {loading ? (
        <Spinner />
      ) : (
        <>
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: "Tamamlanan Adım",  value: totalDone,          icon: "✅" },
              { label: "Kazanılan Rozet",  value: badges.length,      icon: "🏅" },
              { label: "Toplam Adım",      value: totalSteps,         icon: "🗺️" },
            ].map((s) => (
              <div key={s.label} className="card p-4 flex flex-col items-center gap-1 text-center">
                <span className="text-2xl">{s.icon}</span>
                <span className="text-2xl font-extrabold text-gray-900">{s.value}</span>
                <span className="text-[10px] text-gray-400 font-medium leading-tight">{s.label}</span>
              </div>
            ))}
          </div>

          {/* Journey progress */}
          <div className="card p-6 flex flex-col gap-4">
            <h2 className="font-bold text-gray-800 text-sm uppercase tracking-wide">Kariyer İlerlemesi</h2>
            {journeys.length === 0 ? (
              <p className="text-sm text-gray-400">Henüz bir yolculuk başlatılmadı.</p>
            ) : (
              journeys.map((j) => {
                const pct = j.total === 0 ? 0 : Math.round((j.done / j.total) * 100);
                return (
                  <button
                    key={j.key}
                    onClick={() => router.push(`/journey/${j.key}`)}
                    className="flex items-center gap-3 hover:opacity-80 transition-opacity text-left"
                  >
                    <span className="text-xl flex-shrink-0">{j.icon}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-center mb-1">
                        <span className="text-sm font-semibold text-gray-800">{j.title}</span>
                        <span className="text-xs text-gray-400">{j.done}/{j.total}</span>
                      </div>
                      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-brand-primary to-brand-purple rounded-full transition-all duration-700"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                    <span className="text-xs font-bold text-brand-primary flex-shrink-0">{pct}%</span>
                  </button>
                );
              })
            )}
          </div>

          {/* Badges */}
          <div className="card p-6 flex flex-col gap-4">
            <h2 className="font-bold text-gray-800 text-sm uppercase tracking-wide">Rozetler</h2>
            {badges.length === 0 ? (
              <div className="text-center py-6 flex flex-col items-center gap-2">
                <span className="text-4xl">🏅</span>
                <p className="text-sm text-gray-400">Henüz rozet kazanmadın — ilk adımı tamamla!</p>
                <button
                  onClick={() => router.push("/careers")}
                  className="btn-primary mt-2 text-sm"
                >
                  Yolculuğa Başla
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {badges.map((b) => (
                  <div
                    key={b.badge}
                    className="bg-brand-amber2 rounded-2xl p-4 flex flex-col items-center gap-2 text-center animate-badge-pop"
                  >
                    <span className="text-3xl">🏅</span>
                    <span className="text-xs font-bold text-gray-800 leading-tight">{b.badge}</span>
                    <span className="text-[10px] text-gray-400">
                      {new Date(b.awarded_at).toLocaleDateString("tr-TR")}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function Spinner() {
  return (
    <div className="flex justify-center items-center h-40">
      <div className="w-8 h-8 border-4 border-brand-light border-t-brand-primary rounded-full animate-spin" />
    </div>
  );
}
