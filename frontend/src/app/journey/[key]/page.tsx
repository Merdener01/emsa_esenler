"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { getTree, NodeSummary, NodeType } from "@/lib/api";
import { useUserStore } from "@/lib/store";
import { JourneyZigzag } from "@/components/journey/JourneyZigzag";

const JOURNEY_META: Record<string, { title: string; icon: string }> = {
  python:         { title: "Python Programlama", icon: "🐍" },
  graphic_design: { title: "Grafik Tasarım",     icon: "🎨" },
  accounting:     { title: "Muhasebe & Finans",  icon: "📊" },
};

const TYPE_ICONS: Record<NodeType, string> = {
  diagnostic:   "🔍",
  video:        "🎥",
  stage:        "🏁",
  sales_module: "💼",
};

function motivationMsg(pct: number): string {
  if (pct === 0)   return "Hazır mısın? Hadi başlayalım! 🚀";
  if (pct < 50)    return "Harika gidiyorsun, devam et! 💪";
  if (pct < 100)   return "Neredeyse bitti, son düzlük! 🔥";
  return "Tamamladın! Muhteşem bir başarı 🎉";
}

function getDailyGoalDone(): boolean {
  try {
    const today = new Date().toDateString();
    return (
      localStorage.getItem("daily_goal_date") === today &&
      localStorage.getItem("daily_goal_done") === "1"
    );
  } catch {
    return false;
  }
}

export default function JourneyPage() {
  const params = useParams<{ key: string }>();
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);
  const [nodes, setNodes] = useState<NodeSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [dailyDone, setDailyDone] = useState(false);

  useEffect(() => {
    if (!pseudonym) { router.replace("/"); return; }
    setDailyDone(getDailyGoalDone());
    loadJourney();
  }, [pseudonym, params.key]);

  async function loadJourney() {
    if (!pseudonym) return;
    setLoading(true);
    try {
      const tree = await getTree(params.key, pseudonym);
      const hasProgress = tree.some((n) => n.state !== "locked");
      if (!hasProgress) {
        router.replace(`/diagnostic?journey=${params.key}`);
        return;
      }
      setNodes(tree);
    } catch {
      router.replace(`/diagnostic?journey=${params.key}`);
    } finally {
      setLoading(false);
    }
  }

  function handleNodeClick(node: NodeSummary) {
    if (node.state === "locked") return;
    router.push(`/node/${node.node_id}`);
  }

  if (loading) return <Spinner />;

  const meta = JOURNEY_META[params.key] ?? { title: params.key, icon: "🗺️" };
  const passed  = nodes.filter((n) => n.state === "passed").length;
  const skipped = nodes.filter((n) => n.state === "skipped").length;
  const total   = nodes.length;
  const done    = passed + skipped;
  const pct     = total === 0 ? 0 : Math.round((done / total) * 100);

  const nextNode = nodes.find((n) => n.state === "available" || n.state === "in_progress");
  const allDone  = done === total && total > 0;

  return (
    <div className="flex flex-col gap-6 animate-fade-up">
      {/* Back */}
      <button
        onClick={() => router.push("/careers")}
        className="self-start flex items-center gap-2 text-sm text-gray-400 hover:text-gray-700 transition-colors"
      >
        ← Kariyer listesi
      </button>

      {/* Journey header */}
      <div className="card overflow-hidden">
        <div className="bg-gradient-to-br from-brand-primary to-brand-purple px-6 pt-6 pb-8 text-white">
          <p className="text-white/70 text-xs font-semibold uppercase tracking-widest mb-1">Yol Haritası</p>
          <div className="flex items-center gap-3">
            <span className="text-3xl">{meta.icon}</span>
            <h1 className="text-2xl font-extrabold">{meta.title}</h1>
          </div>
        </div>
        <div className="px-6 -mt-4 pb-6">
          <div className="bg-white rounded-2xl shadow-card px-5 py-4 flex items-center gap-4">
            <ProgressRing pct={pct} />
            <div>
              <p className="text-xs text-gray-400 mb-0.5">{done} / {total} adım tamamlandı</p>
              <p className="text-sm font-semibold text-gray-800">{motivationMsg(pct)}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Daily goal + Next step */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Daily goal */}
        <div className={`card p-5 flex items-center gap-4 border-2 ${dailyDone ? "border-brand-green/30 bg-brand-green2" : "border-brand-amber/30 bg-brand-amber2"}`}>
          <span className="text-3xl flex-shrink-0">{dailyDone ? "✅" : "🎯"}</span>
          <div className="flex-1">
            <p className={`text-xs font-semibold uppercase tracking-wide mb-0.5 ${dailyDone ? "text-brand-green" : "text-brand-amber"}`}>
              Günlük Hedef
            </p>
            {dailyDone ? (
              <p className="text-sm font-bold text-gray-800">Bugünkü hedefe ulaştın!</p>
            ) : (
              <>
                <p className="text-sm font-bold text-gray-800">Bugün 1 adım tamamla</p>
                <div className="mt-1.5 h-1.5 bg-white/60 rounded-full overflow-hidden">
                  <div className="h-full w-0 bg-brand-amber rounded-full" />
                </div>
              </>
            )}
          </div>
        </div>

        {/* Next step */}
        {allDone ? (
          <div className="card p-5 flex items-center gap-4 border-2 border-brand-green/30 bg-brand-green2">
            <span className="text-3xl">🎉</span>
            <div>
              <p className="text-xs font-semibold text-brand-green uppercase tracking-wide mb-0.5">Tamamlandı</p>
              <p className="text-sm font-bold text-gray-800">Tüm adımları bitirdin!</p>
            </div>
          </div>
        ) : nextNode ? (
          <div className="card p-5 flex items-center gap-4 border-2 border-brand-primary/20 bg-brand-light">
            <span className="text-2xl flex-shrink-0">{TYPE_ICONS[nextNode.type]}</span>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-brand-primary uppercase tracking-wide mb-0.5">Sıradaki Adım</p>
              <p className="text-sm font-bold text-gray-900 truncate">{nextNode.title}</p>
            </div>
            <button
              onClick={() => router.push(`/node/${nextNode.node_id}`)}
              className="btn-primary whitespace-nowrap text-sm flex-shrink-0"
            >
              Devam Et →
            </button>
          </div>
        ) : null}
      </div>

      {/* Zigzag map */}
      <div className="card p-4 sm:p-6">
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-6">Kariyer Yol Haritası</p>
        <JourneyZigzag nodes={nodes} onNodeClick={handleNodeClick} />
      </div>
    </div>
  );
}

function ProgressRing({ pct }: { pct: number }) {
  const r = 28;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;

  return (
    <div className="relative w-16 h-16 flex-shrink-0 flex items-center justify-center">
      <svg className="w-16 h-16 -rotate-90" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r={r} fill="none" stroke="#EEF2FF" strokeWidth="6" />
        <circle
          cx="32" cy="32" r={r}
          fill="none"
          stroke="#4F46E5"
          strokeWidth="6"
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-700"
        />
      </svg>
      <span className="absolute text-sm font-bold text-brand-primary">{pct}%</span>
    </div>
  );
}

function Spinner() {
  return (
    <div className="flex justify-center items-center h-64">
      <div className="w-10 h-10 border-4 border-brand-light border-t-brand-primary rounded-full animate-spin" />
    </div>
  );
}
