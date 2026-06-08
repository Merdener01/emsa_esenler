"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useUserStore } from "@/lib/store";

type Category = "professional" | "craft" | null;

interface Career {
  key: string;
  title: string;
  icon: string;
  desc: string;
  duration: string;
  live: boolean;
}

const PROFESSIONAL_CAREERS: Career[] = [
  {
    key: "python",
    title: "Python Programlama",
    icon: "🐍",
    desc: "Yazılım geliştirme, otomasyon ve veri analizine giriş.",
    duration: "12 adım · ~2 saat",
    live: true,
  },
  {
    key: "graphic_design",
    title: "Grafik Tasarım",
    icon: "🎨",
    desc: "Dijital tasarım araçları ve görsel iletişim temelleri.",
    duration: "10 adım · ~1.5 saat",
    live: true,
  },
  {
    key: "accounting",
    title: "Muhasebe & Finans",
    icon: "📊",
    desc: "Temel muhasebe bilgisi ve finansal okuryazarlık.",
    duration: "8 adım · ~1 saat",
    live: false,
  },
];

const CRAFT_CAREERS: Career[] = [
  {
    key: "culinary",
    title: "Aşçılık & Pastacılık",
    icon: "👨‍🍳",
    desc: "Profesyonel mutfak teknikleri, pasta ve ekmek yapımı.",
    duration: "10 adım · ~1.5 saat",
    live: false,
  },
  {
    key: "tailoring",
    title: "Terzilik & Moda",
    icon: "🧵",
    desc: "Dikiş teknikleri, model ve kıyafet tasarımı.",
    duration: "9 adım · ~1.5 saat",
    live: false,
  },
  {
    key: "beauty",
    title: "Kuaförlük & Güzellik",
    icon: "💇",
    desc: "Saç, cilt bakımı ve makyaj uzmanlığı.",
    duration: "8 adım · ~1 saat",
    live: false,
  },
  {
    key: "photography",
    title: "Fotoğrafçılık & Video",
    icon: "📷",
    desc: "Kompozisyon, ışık ve dijital içerik üretimi.",
    duration: "10 adım · ~1.5 saat",
    live: false,
  },
];

const CATEGORIES = [
  {
    id: "professional" as const,
    icon: "💼",
    title: "Profesyonel Kariyer",
    desc: "Ofis ve dijital iş dünyasına hazırlan",
    gradient: "from-brand-primary to-brand-purple",
    border: "border-brand-primary/30",
    activeBorder: "border-brand-primary",
    activeBg: "bg-brand-light",
    dot: "bg-brand-primary",
  },
  {
    id: "craft" as const,
    icon: "🛠️",
    title: "Zanaat & Sanat",
    desc: "Elde ettiğin beceriyle kendi işini kur",
    gradient: "from-brand-amber to-orange-500",
    border: "border-brand-amber/30",
    activeBorder: "border-brand-amber",
    activeBg: "bg-brand-amber2",
    dot: "bg-brand-amber",
  },
];

export default function CareersPage() {
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);
  const [selectedCategory, setSelectedCategory] = useState<Category>(null);

  const careers =
    selectedCategory === "professional"
      ? PROFESSIONAL_CAREERS
      : selectedCategory === "craft"
      ? CRAFT_CAREERS
      : [];

  function handleSelectCareer(career: Career) {
    router.push(`/career/${career.key}`);
  }

  if (!pseudonym) {
    router.replace("/");
    return null;
  }

  return (
    <div className="flex flex-col gap-8 max-w-2xl mx-auto animate-fade-up">
      {/* Header */}
      <div className="text-center flex flex-col gap-2">
        <div className="text-5xl animate-bounce-in">🧭</div>
        <h1 className="text-3xl font-extrabold text-gray-900">
          Merhaba, <span className="text-brand-primary">{pseudonym}</span>!
        </h1>
        <p className="text-gray-500 text-base">
          Hangi alanda kariyer yolculuğuna çıkmak istiyorsun?
        </p>
      </div>

      {/* Category Selection */}
      <div>
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-3">
          Adım 1 — Kariyer Alanı Seç
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {CATEGORIES.map((cat) => {
            const isSelected = selectedCategory === cat.id;
            return (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={`relative rounded-3xl border-2 p-6 text-left transition-all duration-200 flex flex-col gap-3 select-none
                  ${isSelected
                    ? `${cat.activeBorder} ${cat.activeBg} shadow-lift -translate-y-0.5`
                    : `${cat.border} bg-white hover:shadow-card hover:-translate-y-0.5`
                  }`}
              >
                {isSelected && (
                  <div className={`absolute top-4 right-4 w-5 h-5 rounded-full ${cat.dot} flex items-center justify-center`}>
                    <span className="text-white text-xs font-bold">✓</span>
                  </div>
                )}
                <div className={`w-12 h-12 rounded-2xl bg-gradient-to-br ${cat.gradient} flex items-center justify-center text-2xl shadow-sm`}>
                  {cat.icon}
                </div>
                <div>
                  <div className="font-extrabold text-gray-900 text-base">{cat.title}</div>
                  <div className="text-sm text-gray-500 mt-0.5">{cat.desc}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Career List */}
      {selectedCategory && (
        <div className="animate-fade-up">
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-3">
            Adım 2 — Kariyer Seç
          </p>
          <div className="flex flex-col gap-3">
            {careers.map((career) => (
              <button
                key={career.key}
                onClick={() => handleSelectCareer(career)}
                className="w-full rounded-2xl border-2 border-gray-100 bg-white px-5 py-4 text-left flex items-center gap-4 transition-all duration-150 select-none hover:border-brand-primary/30 hover:shadow-lift hover:-translate-y-0.5 cursor-pointer"
              >
                <div className="w-12 h-12 rounded-2xl bg-brand-light flex items-center justify-center text-2xl flex-shrink-0">
                  {career.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-bold text-gray-900 text-sm">{career.title}</div>
                  <div className="text-xs text-gray-500 mt-0.5 truncate">{career.desc}</div>
                </div>
                <div className="flex flex-col items-end gap-1 flex-shrink-0">
                  {career.live ? (
                    <span className="pill bg-brand-green2 text-brand-green text-[10px]">Aktif</span>
                  ) : (
                    <span className="pill bg-brand-amber2 text-brand-amber text-[10px]">Çok Yakında</span>
                  )}
                  <span className="text-[10px] text-gray-400">{career.duration}</span>
                </div>
                <span className="text-gray-300 text-lg flex-shrink-0">→</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {!selectedCategory && (
        <div className="text-center py-8 text-gray-300 text-sm flex flex-col items-center gap-2">
          <span className="text-3xl">☝️</span>
          <span>Yukarıdan bir alan seç</span>
        </div>
      )}
    </div>
  );
}
