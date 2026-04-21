"use client";

import { useState } from "react";
import { ShieldCheck, Search, Sparkles, Tags } from "lucide-react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";

const trustBadges = [
  { icon: Tags, label: "أفضل الأسعار" },
  { icon: ShieldCheck, label: "منتجات موثوقة" },
  { icon: Sparkles, label: "مقارنة أسهل" },
];

export default function HeroSection() {
  const router = useRouter();
  const [query, setQuery] = useState("");

  const onSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      return;
    }

    router.push(`/search?q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <section className="shell">
      <div className="relative overflow-hidden rounded-[32px] bg-gradient-hero px-6 py-8 text-white shadow-lift md:px-10 md:py-12">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(255,255,255,0.26),transparent_30%),radial-gradient(circle_at_bottom_right,rgba(15,23,42,0.18),transparent_38%)]" />
        <div className="relative grid gap-8 md:grid-cols-[1.1fr_0.9fr] md:items-center">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold">
              <Sparkles className="h-4 w-4" /> عروض منتقاة من متاجر موثوقة
            </div>
            <div className="space-y-4">
              <h1 className="text-balance text-4xl font-black leading-tight md:text-6xl">اكتشف أفضل العروض والخصومات دون أن تضيع وقتك في التنقل بين المتاجر.</h1>
              <p className="max-w-2xl text-sm leading-8 text-blue-50 md:text-lg">
                دليل يجمع لك أهم التخفيضات، يقارن السعر الحالي بالسابق، ويضع أمامك أقوى العروض اليومية في واجهة عربية سريعة وواضحة.
              </p>
            </div>
            <form onSubmit={onSubmit} className="flex flex-col gap-3 rounded-[24px] bg-white/12 p-3 backdrop-blur md:flex-row">
              <div className="flex h-14 flex-1 items-center gap-3 rounded-[18px] bg-white px-4 text-ink">
                <Search className="h-5 w-5 text-slate-400" />
                <input
                  className="focus-ring h-full flex-1 bg-transparent text-sm placeholder:text-slate-400"
                  placeholder="ابحث عن هاتف أو لابتوب أو سماعة"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  aria-label="البحث في العروض"
                />
              </div>
              <Button type="submit" variant="cta" size="lg" className="justify-center md:min-w-[180px]">
                ابدأ البحث الآن
              </Button>
            </form>
          </div>

          <div className="grid gap-4 sm:grid-cols-3 md:grid-cols-1">
            {trustBadges.map((badge) => {
              const Icon = badge.icon;
              return (
                <div key={badge.label} className="rounded-[24px] border border-white/18 bg-white/10 p-5 backdrop-blur">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/15">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="mt-4 text-lg font-bold">{badge.label}</h2>
                  <p className="mt-2 text-sm leading-7 text-blue-50">واجهة عربية سريعة تعرض لك العروض وتربطك مباشرة بصفحة الشراء المناسبة.</p>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
