"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { submitDiagnostic, startJourney } from "@/lib/api";
import { useUserStore } from "@/lib/store";

interface DiagQuestion {
  id: string;
  subtopic: string;
  difficulty: number;
  prompt: string;
  options: { key: string; text: string; correct: boolean }[];
}

type Phase = "loading" | "intro" | "quiz" | "done" | "error";

function DiagnosticContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const journeyKey = searchParams.get("journey") ?? "python";
  const pseudonym = useUserStore((s) => s.pseudonym);

  const [questions, setQuestions] = useState<DiagQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [current, setCurrent] = useState(0);
  const [phase, setPhase] = useState<Phase>("loading");
  const [result, setResult] = useState<{
    skipped: string[];
    available: string[];
    recommended: string | null;
  } | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!pseudonym) { router.replace("/"); return; }
    fetchQuestions();
  }, [pseudonym, journeyKey]);

  async function fetchQuestions() {
    try {
      const res = await fetch(`/api/journeys/${journeyKey}/diagnostic/questions`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setQuestions(data.questions ?? []);
      setPhase("intro");
    } catch (e: any) {
      setError(e.message);
      setPhase("error");
    }
  }

  function handleAnswer(key: string) {
    const q = questions[current];
    setAnswers((prev) => ({ ...prev, [q.id]: key }));
  }

  function handleNext() {
    if (current < questions.length - 1) {
      setCurrent((c) => c + 1);
    } else {
      handleSubmit();
    }
  }

  async function handleSubmit() {
    if (!pseudonym) return;
    setPhase("loading");
    try {
      const responses = Object.entries(answers).map(([question_id, chosen_key]) => ({
        question_id,
        chosen_key,
      }));
      const r = await submitDiagnostic(journeyKey, pseudonym, responses);
      setResult({
        skipped: r.skipped_nodes,
        available: r.available_nodes,
        recommended: r.recommended_start,
      });
      setPhase("done");
    } catch (e: any) {
      setError(e.message);
      setPhase("error");
    }
  }

  async function skip() {
    if (pseudonym) {
      try { await startJourney(journeyKey, pseudonym); } catch {}
    }
    router.push(`/journey/${journeyKey}`);
  }

  if (phase === "loading") return <Spinner />;
  if (phase === "error") return <ErrorBanner message={error} />;

  /* ── Intro ── */
  if (phase === "intro") {
    return (
      <div className="max-w-lg mx-auto flex flex-col gap-6 animate-fade-up">
        <div className="card p-8 flex flex-col gap-6 text-center">
          <div className="text-6xl">🔍</div>
          <div>
            <h1 className="text-2xl font-extrabold text-gray-900">Seviyeni Öğrenelim</h1>
            <p className="text-gray-500 mt-2 leading-relaxed">
              {questions.length} kısa soru ile neyi bildiğini ölçüyoruz.
              Bildiğin konular otomatik atlanacak — zaman kaybetmeyeceksin.
            </p>
          </div>

          <div className="flex flex-col gap-3 text-sm text-left">
            {[
              { icon: "⏱️", text: `Sadece ${questions.length * 30} saniye sürer` },
              { icon: "🎯", text: "Yanlış cevap vermek sorun değil — dürüst ol" },
              { icon: "🔒", text: "Sonuçlar yalnızca sana görünür" },
            ].map((item) => (
              <div key={item.text} className="flex items-center gap-3 bg-brand-light rounded-2xl px-4 py-3">
                <span className="text-xl">{item.icon}</span>
                <span className="text-gray-700 font-medium">{item.text}</span>
              </div>
            ))}
          </div>

          <button onClick={() => setPhase("quiz")} className="btn-primary w-full text-base shadow-lift">
            Testi Başlat
          </button>
          <button onClick={skip} className="btn-ghost">
            Atla, baştan başla
          </button>
        </div>
      </div>
    );
  }

  /* ── Quiz ── */
  if (phase === "quiz" && questions.length > 0) {
    const q = questions[current];
    const selected = answers[q.id];
    const pct = Math.round(((current + 1) / questions.length) * 100);
    const isLast = current === questions.length - 1;

    return (
      <div className="max-w-lg mx-auto flex flex-col gap-5 animate-fade-up">
        {/* Progress */}
        <div className="flex items-center gap-3">
          <div className="flex-1 h-2.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-brand-primary to-brand-purple rounded-full animate-fill-bar transition-all duration-500"
              style={{ width: `${pct}%` }}
            />
          </div>
          <span className="text-xs font-semibold text-gray-400 whitespace-nowrap">
            {current + 1} / {questions.length}
          </span>
        </div>

        {/* Question card */}
        <div className="card p-6 flex flex-col gap-5">
          <p className="text-gray-800 font-semibold text-base leading-relaxed whitespace-pre-line">
            {q.prompt}
          </p>

          <div className="flex flex-col gap-2.5">
            {q.options.map((opt) => {
              const isSelected = selected === opt.key;
              return (
                <button
                  key={opt.key}
                  onClick={() => handleAnswer(opt.key)}
                  className={`text-left px-5 py-3.5 rounded-2xl border-2 text-sm font-medium transition-all duration-150 ${
                    isSelected
                      ? "border-brand-primary bg-brand-light text-brand-primary shadow-lift"
                      : "border-gray-100 bg-white hover:border-brand-primary/30 hover:bg-brand-light/50 text-gray-700"
                  }`}
                >
                  <span className="font-bold text-brand-primary/60 mr-2">{opt.key.toUpperCase()}.</span>
                  {opt.text}
                </button>
              );
            })}
          </div>
        </div>

        <button
          onClick={handleNext}
          disabled={!selected}
          className="btn-primary w-full shadow-lift"
        >
          {isLast ? "Testi Bitir ✓" : "Sonraki →"}
        </button>
      </div>
    );
  }

  /* ── Done ── */
  if (phase === "done" && result) {
    const masteredCount = result.skipped.length;
    const masteredTopics = questions
      .filter((q) => {
        const chosen = answers[q.id];
        const correct = q.options.find((o) => o.correct)?.key;
        return chosen === correct;
      })
      .map((q) => q.subtopic)
      .filter(Boolean) as string[];

    return (
      <div className="max-w-lg mx-auto flex flex-col gap-5 animate-fade-up">
        <div className="card p-8 flex flex-col items-center gap-5 text-center">
          <div className="text-7xl animate-badge-pop">🎯</div>
          <div>
            <h1 className="text-2xl font-extrabold text-gray-900">Seni tanıdık!</h1>
            <p className="text-gray-500 mt-1 text-sm">Seviyene göre yol haritanı hazırladık.</p>
          </div>

          {masteredCount > 0 ? (
            <div className="w-full bg-brand-green2 rounded-2xl p-5 text-left">
              <p className="text-xs font-semibold text-brand-green uppercase tracking-wide mb-3">
                Zaten bildiğin konular — atlandı ✓
              </p>
              <div className="flex flex-wrap gap-2">
                {masteredTopics.map((t) => (
                  <span key={t} className="pill bg-brand-green text-white text-xs">
                    ✓ {t}
                  </span>
                ))}
              </div>
            </div>
          ) : (
            <div className="w-full bg-brand-light rounded-2xl px-5 py-4 text-brand-primary font-semibold text-sm">
              Başlangıçtan başlıyorsun. Her adım seni ileriye taşıyacak! 🚀
            </div>
          )}
        </div>

        <button
          onClick={() => router.push(`/journey/${journeyKey}`)}
          className="btn-primary w-full text-base shadow-lift"
        >
          Yol Haritama Git →
        </button>
      </div>
    );
  }

  return null;
}

export default function DiagnosticPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <DiagnosticContent />
    </Suspense>
  );
}

function Spinner() {
  return (
    <div className="flex justify-center items-center h-64">
      <div className="w-10 h-10 border-4 border-brand-light border-t-brand-primary rounded-full animate-spin" />
    </div>
  );
}

function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="max-w-lg mx-auto mt-8 bg-brand-rose2 border border-brand-rose/20 rounded-2xl p-6 text-brand-rose font-medium">
      Bir sorun oluştu: {message}
    </div>
  );
}
