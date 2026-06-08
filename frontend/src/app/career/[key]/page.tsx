"use client";

import { useParams, useRouter } from "next/navigation";
import { useUserStore } from "@/lib/store";

interface CareerMeta {
  title: string;
  icon: string;
  desc: string;
  skills: string[];
  steps: number;
  hours: number;
  live: boolean;
}

const CAREER_META: Record<string, CareerMeta> = {
  python: {
    title: "Python Programlama",
    icon: "🐍",
    desc: "Yazılım dünyasına adımını at. Kod yazarak otomasyondan veri analizine kadar pek çok alanda kendin için fırsatlar yarat.",
    skills: ["Değişkenler & veri tipleri", "Döngüler & fonksiyonlar", "Dosya okuma/yazma", "Temel veri analizi", "Web scraping temelleri"],
    steps: 12,
    hours: 2,
    live: true,
  },
  graphic_design: {
    title: "Grafik Tasarım",
    icon: "🎨",
    desc: "Görseller aracılığıyla hikaye anlat. Dijital tasarım araçlarıyla kendine özgü bir stil geliştir ve freelance iş al.",
    skills: ["Renk teorisi & tipografi", "Figma/Canva kullanımı", "Logo & afiş tasarımı", "Sosyal medya görselleri", "Marka kimliği"],
    steps: 10,
    hours: 1.5,
    live: true,
  },
  accounting: {
    title: "Muhasebe & Finans",
    icon: "📊",
    desc: "Paranı ve işini yönet. Temel muhasebe bilgisiyle hem kendi işletmeni hem başkalarının hesaplarını yönetebilirsin.",
    skills: ["Gelir-gider takibi", "Fatura & muhasebe temelleri", "Vergi okuryazarlığı", "Excel finansal tablolar"],
    steps: 8,
    hours: 1,
    live: false,
  },
  culinary: {
    title: "Aşçılık & Pastacılık",
    icon: "👨‍🍳",
    desc: "Mutfak sanatını mesleğe dönüştür. Profesyonel tekniklerle hem restoranlarda çalışabilir hem de kendi işini kurabilirsin.",
    skills: ["Mutfak güvenliği & hijyen", "Temel pişirme teknikleri", "Pasta & hamur işleri", "Menü planlama & maliyet"],
    steps: 10,
    hours: 1.5,
    live: false,
  },
  tailoring: {
    title: "Terzilik & Moda",
    icon: "🧵",
    desc: "Kumaştan hayaller yarat. Dikiş becerisiyle kıyafet onar, sipariş al ve kendi moda koleksiyonunu tasarla.",
    skills: ["El dikişi & makine kullanımı", "Ölçü alma & kalıp hazırlama", "Kıyafet onarımı", "Model tasarımı temelleri"],
    steps: 9,
    hours: 1.5,
    live: false,
  },
  beauty: {
    title: "Kuaförlük & Güzellik",
    icon: "💇",
    desc: "İnsanları güzel hissettir. Saç ve cilt bakımı uzmanlığıyla salon aç, evde hizmet ver ya da gelir güvencesi sağla.",
    skills: ["Saç kesim & şekillendirme", "Cilt bakımı temelleri", "Profesyonel makyaj", "Müşteri ilişkileri & hijyen"],
    steps: 8,
    hours: 1,
    live: false,
  },
  photography: {
    title: "Fotoğrafçılık & Video",
    icon: "📷",
    desc: "Anları ölümsüzleştir. Kompozisyon ve ışık bilgisiyle düğün, ürün veya sosyal medya içerikleri çek.",
    skills: ["Kompozisyon kuralları", "Doğal ışık kullanımı", "Fotoğraf düzenleme (Lightroom)", "Video çekim & kurgu temelleri"],
    steps: 10,
    hours: 1.5,
    live: false,
  },
};

export default function CareerPage() {
  const { key } = useParams<{ key: string }>();
  const router = useRouter();
  const pseudonym = useUserStore((s) => s.pseudonym);

  if (!pseudonym) {
    router.replace("/");
    return null;
  }

  const meta = CAREER_META[key];
  if (!meta) {
    router.replace("/careers");
    return null;
  }

  return (
    <div className="max-w-lg mx-auto flex flex-col gap-6 animate-fade-up">
      {/* Back */}
      <button
        onClick={() => router.push("/careers")}
        className="self-start flex items-center gap-2 text-sm text-gray-400 hover:text-gray-700 transition-colors"
      >
        ← Kariyer listesi
      </button>

      {/* Hero card */}
      <div className="card p-8 flex flex-col items-center gap-4 text-center">
        <div className="text-7xl animate-bounce-in">{meta.icon}</div>
        <div>
          <h1 className="text-2xl font-extrabold text-gray-900">{meta.title}</h1>
          <p className="text-gray-500 mt-2 leading-relaxed text-sm">{meta.desc}</p>
        </div>

        {/* Stats */}
        <div className="flex gap-3 flex-wrap justify-center">
          <span className="pill bg-brand-light text-brand-primary">
            📚 {meta.steps} adım
          </span>
          <span className="pill bg-brand-amber2 text-brand-amber">
            ⏱️ ~{meta.hours} saat
          </span>
          {meta.live ? (
            <span className="pill bg-brand-green2 text-brand-green">✓ Aktif</span>
          ) : (
            <span className="pill bg-gray-100 text-gray-400">Çok Yakında</span>
          )}
        </div>
      </div>

      {/* Skills */}
      <div className="card p-6 flex flex-col gap-4">
        <h2 className="font-bold text-gray-800 text-sm uppercase tracking-wide">
          Bu yolculukta kazanacakların
        </h2>
        <div className="flex flex-col gap-2">
          {meta.skills.map((skill) => (
            <div key={skill} className="flex items-center gap-3">
              <div className="w-5 h-5 rounded-full bg-brand-green flex items-center justify-center flex-shrink-0">
                <span className="text-white text-[10px] font-bold">✓</span>
              </div>
              <span className="text-sm text-gray-700 font-medium">{skill}</span>
            </div>
          ))}
        </div>
      </div>

      {/* CTA */}
      {meta.live ? (
        <button
          onClick={() => router.push(`/journey/${key}`)}
          className="btn-primary w-full text-base shadow-lift"
        >
          Yolculuğa Başla →
        </button>
      ) : (
        <div className="flex flex-col gap-3">
          <button
            onClick={() => router.push(`/waitlist/${key}`)}
            className="btn-primary w-full text-base shadow-lift"
          >
            🔔 Açılınca Haber Al
          </button>
          <p className="text-xs text-gray-400 text-center">
            Bu kariyer yolculuğu hazırlanıyor. E-postan ile bildir, açılınca sana ulaşalım.
          </p>
        </div>
      )}
    </div>
  );
}
