"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  getNode,
  startNode,
  submitNode,
  completeNode,
  retryNode,
  NodeDetail,
  Question,
  SubmitResult,
} from "@/lib/api";
import { useUserStore } from "@/lib/store";

type PageState = "loading" | "overview" | "watching" | "quiz" | "result" | "passed" | "error";

export default function NodePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);
  const [node, setNode] = useState<NodeDetail | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [pageState, setPageState] = useState<PageState>("loading");
  const [error, setError] = useState("");
  const playerRef = useRef<HTMLIFrameElement>(null);

  useEffect(() => {
    if (!pseudonym) { router.replace("/"); return; }
    loadNode();
  }, [id, pseudonym]);

  async function loadNode() {
    if (!pseudonym) return;
    setPageState("loading");
    try {
      const data = await getNode(id, pseudonym);
      setNode(data);
      setQuestions(data.questions);
      if (data.state === "passed" || data.state === "skipped") setPageState("passed");
      else if (data.state === "locked") { setError("Bu adım henüz kilitli."); setPageState("error"); }
      else setPageState("overview");
    } catch (e: any) {
      setError(e.message);
      setPageState("error");
    }
  }

  async function handleStart() {
    if (!pseudonym || !node) return;
    if (node.type === "stage" || node.type === "sales_module") {
      const r = await completeNode(id, pseudonym);
      markDailyGoalDone();
      setResult(r);
      setPageState("result");
      return;
    }
    try {
      const started = await startNode(id, pseudonym);
      setNode((prev) => prev ? { ...prev, state: started.state } : prev);
      if (started.questions.length > 0) setQuestions(started.questions);
      setPageState("watching");
    } catch (e: any) {
      setError(e.message);
      setPageState("error");
    }
  }

  async function handleSubmitQuiz() {
    if (!pseudonym) return;
    const answerList = Object.entries(answers).map(([question_id, chosen_key]) => ({ question_id, chosen_key }));
    try {
      const r = await submitNode(id, pseudonym, answerList);
      if (r.passed) markDailyGoalDone();
      setResult(r);
      setPageState("result");
    } catch (e: any) {
      setError(e.message);
    }
  }

  function markDailyGoalDone() {
    try {
      localStorage.setItem("daily_goal_date", new Date().toDateString());
      localStorage.setItem("daily_goal_done", "1");
    } catch {}
  }

  async function handleRetry() {
    if (!pseudonym) return;
    try {
      const { questions: newQs } = await retryNode(id, pseudonym);
      setQuestions(newQs);
      setAnswers({});
      setResult(null);
      setPageState("quiz");
    } catch (e: any) {
      setError(e.message);
    }
  }

  function jumpToVideoTime(sec: number) {
    playerRef.current?.contentWindow?.postMessage(
      JSON.stringify({ event: "command", func: "seekTo", args: [sec, true] }),
      "*"
    );
  }

  if (pageState === "loading") return <Spinner />;
  if (pageState === "error") return (
    <div className="max-w-lg mx-auto mt-8 bg-brand-rose2 border border-brand-rose/20 rounded-2xl p-6 text-brand-rose font-medium">
      {error}
    </div>
  );
  if (!node) return null;

  return (
    <div className="max-w-2xl mx-auto flex flex-col gap-5 animate-fade-up">
      {/* Top bar */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => router.back()}
          className="w-9 h-9 rounded-xl bg-white border border-gray-100 shadow-card flex items-center justify-center text-gray-400 hover:text-gray-700 transition-colors"
        >
          ←
        </button>
        <div className="flex-1 min-w-0">
          <h1 className="font-bold text-gray-900 truncate">{node.title}</h1>
        </div>
        <StateBadge state={node.state} />
      </div>

      {/* ── Overview ── */}
      {pageState === "overview" && (
        <div className="card p-8 flex flex-col gap-5 text-center animate-fade-up">
          <div className="text-6xl">{node.type === "video" ? "🎥" : "🏁"}</div>
          <div>
            <h2 className="font-extrabold text-xl text-gray-900">{node.title}</h2>
            <p className="text-gray-500 mt-2 leading-relaxed">
              {node.type === "video"
                ? "Kısa bir video izleyecek, ardından 3 soruluk bir test yapacaksın. Hazır olduğunda başla."
                : "Bu kilometre taşını tamamlamak için butona bas."}
            </p>
          </div>

          {node.attempt_count > 0 && (
            <div className="pill bg-brand-amber2 text-brand-amber self-center">
              Önceki deneme: {node.attempt_count}x
            </div>
          )}

          <button onClick={handleStart} className="btn-primary text-base shadow-lift">
            {node.type === "video" ? "▶  Videoyu Başlat" : "✓  Tamamla"}
          </button>
        </div>
      )}

      {/* ── Video ── */}
      {pageState === "watching" && node.content && (
        <div className="flex flex-col gap-4 animate-fade-up">
          <div className="relative aspect-video bg-gray-900 rounded-3xl overflow-hidden shadow-lift">
            <iframe
              ref={playerRef}
              src={`https://www.youtube-nocookie.com/embed/${node.content.youtube_id}?enablejsapi=1&rel=0&modestbranding=1`}
              className="w-full h-full"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>

          <div className="card p-4 flex items-center gap-3">
            <span className="text-2xl">💡</span>
            <p className="text-sm text-gray-600 flex-1">
              Videoyu izledikten sonra 3 soruluk teste geçebilirsin.
            </p>
            <button onClick={() => setPageState("quiz")} className="btn-primary whitespace-nowrap">
              Teste Geç →
            </button>
          </div>
        </div>
      )}

      {/* ── Quiz ── */}
      {pageState === "quiz" && (
        <div className="flex flex-col gap-5 animate-fade-up">
          {questions.map((q, i) => (
            <QuestionCard
              key={q.id}
              q={q}
              index={i}
              selected={answers[q.id]}
              onSelect={(key) => setAnswers((a) => ({ ...a, [q.id]: key }))}
            />
          ))}

          <button
            onClick={handleSubmitQuiz}
            disabled={Object.keys(answers).length < questions.length}
            className="btn-primary text-base shadow-lift"
          >
            Cevapları Gönder ✓
          </button>
        </div>
      )}

      {/* ── Result ── */}
      {pageState === "result" && result && (
        <ResultPanel
          result={result}
          onContinue={() => router.back()}
          onRetry={handleRetry}
          onJumpToVideo={jumpToVideoTime}
          onRewatch={() => setPageState("watching")}
        />
      )}

      {/* ── Already passed ── */}
      {pageState === "passed" && (
        <div className="card p-10 text-center flex flex-col items-center gap-4 animate-bounce-in">
          <div className="w-16 h-16 bg-brand-green rounded-full flex items-center justify-center text-3xl text-white">
            ✓
          </div>
          <h2 className="text-lg font-extrabold text-gray-900">Bu adımı zaten tamamladın!</h2>
          <button onClick={() => router.back()} className="btn-primary">
            Yol Haritasına Dön
          </button>
        </div>
      )}
    </div>
  );
}

function QuestionCard({
  q, index, selected, onSelect,
}: {
  q: Question; index: number; selected: string | undefined; onSelect: (key: string) => void;
}) {
  return (
    <div className="card p-5 flex flex-col gap-4">
      <div className="flex gap-3">
        <span className="w-7 h-7 rounded-full bg-brand-light text-brand-primary font-bold text-sm flex items-center justify-center flex-shrink-0">
          {index + 1}
        </span>
        <p className="font-semibold text-gray-800 leading-relaxed">{q.prompt}</p>
      </div>

      <div className="flex flex-col gap-2">
        {q.options.map((opt) => {
          const isSelected = selected === opt.key;
          return (
            <button
              key={opt.key}
              onClick={() => onSelect(opt.key)}
              className={`text-left px-4 py-3 rounded-2xl border-2 text-sm font-medium transition-all duration-150 ${
                isSelected
                  ? "border-brand-primary bg-brand-light text-brand-primary shadow-lift"
                  : "border-gray-100 hover:border-brand-primary/40 hover:bg-brand-light/40 text-gray-700"
              }`}
            >
              <span className={`font-bold mr-2 ${isSelected ? "text-brand-primary" : "text-gray-300"}`}>
                {opt.key.toUpperCase()}.
              </span>
              {opt.text}
            </button>
          );
        })}
      </div>
    </div>
  );
}

function ResultPanel({
  result, onContinue, onRetry, onJumpToVideo, onRewatch,
}: {
  result: SubmitResult; onContinue: () => void; onRetry: () => void; onJumpToVideo: (sec: number) => void; onRewatch: () => void;
}) {
  const passed = result.passed;

  return (
    <div className={`card p-8 flex flex-col gap-5 text-center animate-bounce-in ${passed ? "ring-2 ring-brand-green/20" : "ring-2 ring-brand-rose/20"}`}>
      <div className={`text-6xl`}>{passed ? "🎉" : "💪"}</div>

      <div>
        <h2 className="text-2xl font-extrabold text-gray-900">
          {passed ? "Geçtin! Tebrikler." : "Neredeyse oldu!"}
        </h2>
        <p className="text-gray-500 mt-1">
          {result.score}/{result.total} doğru
        </p>
      </div>

      {result.badge && (
        <div className="bg-brand-amber2 rounded-2xl px-6 py-4 flex items-center gap-3 animate-badge-pop">
          <span className="text-3xl">🏅</span>
          <div className="text-left">
            <div className="text-xs font-semibold text-brand-amber uppercase tracking-wide">Yeni Rozet!</div>
            <div className="font-bold text-gray-800">{result.badge}</div>
          </div>
        </div>
      )}

      {!passed && result.feedback.length > 0 && (
        <div className="flex flex-col gap-2 text-left">
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Geri Bildirim</p>
          {result.feedback.filter((fb) => !fb.correct).map((fb) => (
            <div key={fb.question_id} className="bg-warm-100 rounded-2xl p-4 text-sm text-gray-700">
              <p>{fb.message}</p>
              {fb.video_jump_to_sec !== null && (
                <button
                  onClick={() => onJumpToVideo(fb.video_jump_to_sec!)}
                  className="mt-2 text-brand-primary font-semibold text-xs hover:underline"
                >
                  ▶ Videodan {Math.floor(fb.video_jump_to_sec! / 60)}:{String(fb.video_jump_to_sec! % 60).padStart(2,"0")} konusuna git
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {passed ? (
        <button onClick={onContinue} className="btn-primary text-base bg-brand-green hover:bg-green-700 shadow-green">
          Sonraki Adıma Geç →
        </button>
      ) : (
        <div className="flex flex-col gap-2">
          <button onClick={onRetry} className="btn-primary text-base shadow-lift">
            Tekrar Dene
          </button>
          <button onClick={onRewatch} className="btn-ghost">
            Videoyu tekrar izle
          </button>
        </div>
      )}
    </div>
  );
}

function StateBadge({ state }: { state: string }) {
  const map: Record<string, { cls: string; label: string }> = {
    passed:      { cls: "bg-brand-green2 text-brand-green",     label: "Tamamlandı"    },
    available:   { cls: "bg-brand-light text-brand-primary",    label: "Mevcut"        },
    in_progress: { cls: "bg-brand-amber2 text-brand-amber",     label: "Devam ediyor"  },
    locked:      { cls: "bg-gray-100 text-gray-400",            label: "Kilitli"       },
    skipped:     { cls: "bg-brand-green2 text-brand-green/70",  label: "Atlandı"       },
  };
  const { cls, label } = map[state] ?? { cls: "bg-gray-100 text-gray-500", label: state };
  return <span className={`pill ${cls} text-xs`}>{label}</span>;
}

function Spinner() {
  return (
    <div className="flex justify-center items-center h-64">
      <div className="w-10 h-10 border-4 border-brand-light border-t-brand-primary rounded-full animate-spin" />
    </div>
  );
}
