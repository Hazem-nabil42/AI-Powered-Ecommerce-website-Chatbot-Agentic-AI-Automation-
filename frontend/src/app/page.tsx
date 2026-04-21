import Link from "next/link";
import type { Metadata } from "next";
import CategoryBar from "@/components/layout/CategoryBar";
import HeroSection from "@/components/layout/HeroSection";
import NewsletterSection from "@/components/layout/NewsletterSection";
import ProductCarousel from "@/components/product/ProductCarousel";
import { EmptyState } from "@/components/ui/EmptyState";
import { Button } from "@/components/ui/Button";
import { catalogApi } from "@/lib/api";

export const metadata: Metadata = {
  title: "دليل | أقوى عروض اليوم",
  description: "اكتشف أفضل العروض والخصومات اليومية على المنتجات الأكثر طلباً في السعودية.",
  openGraph: {
    title: "دليل | أقوى عروض اليوم",
    description: "واجهة عربية لاكتشاف أقوى العروض والخصومات اليومية بسرعة.",
    images: ["/images/placeholder.svg"],
  },
};

export default async function Home() {
  try {
    const deals = await catalogApi.listProducts({
      deal_status: "active_deal",
      ordering: "-discount_percentage",
      page_size: 12,
    });

    return (
      <div className="space-y-10 md:space-y-14">
        <HeroSection />
        <CategoryBar />

        <section className="shell">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.3em] text-primary/70">اليوم</p>
              <h2 className="section-title mt-2">أقوى عروض اليوم</h2>
              <p className="section-copy mt-2">منتجات مختارة بناءً على أعلى نسبة خصم وتحديث حديث من النظام.</p>
            </div>
            <Button asChild href="/category/all?deal_status=active_deal" variant="secondary">
              عرض الكل
            </Button>
          </div>
          {deals.results.length ? (
            <ProductCarousel products={deals.results} />
          ) : (
            <EmptyState title="لا توجد عروض نشطة الآن" description="سنضيف أقوى التخفيضات هنا بمجرد وصول دفعة جديدة من المنتجات." />
          )}
        </section>

        <section className="shell">
          <div className="panel surface-glow grid gap-6 p-6 md:grid-cols-[0.8fr_1.2fr] md:items-center md:p-8">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.3em] text-primary/70">تنقّل أسرع</p>
              <h2 className="section-title mt-2">استكشف الفئات الأكثر حركة وابدأ رحلة الشراء من القسم المناسب.</h2>
            </div>
            <div className="grid gap-3 text-sm leading-7 text-slate-600 md:grid-cols-2">
              <p>استخدم شريط الفئات للانتقال مباشرة إلى الجوالات، الأجهزة المنزلية، الملحقات، أو أي قسم تحتاجه.</p>
              <p>كل بطاقة منتج تعرض السعر الحالي، الخصم، ورابط الشراء المباشر عبر نظام التحويل التابع في المنصة.</p>
            </div>
          </div>
        </section>

        <NewsletterSection />

        <section className="shell text-center text-sm text-slate-500">
          <Link href="/search" className="font-semibold text-primary transition hover:text-[#005fbb]">
            أو ابدأ بالبحث المباشر عن منتجك المفضل
          </Link>
        </section>
      </div>
    );
  } catch {
    return (
      <div className="shell">
        <EmptyState
          title="عذراً، حدث خطأ في تحميل البيانات"
          description="تعذر الوصول إلى واجهة المنتجات حالياً. يمكنك المحاولة مرة أخرى بعد لحظات أو الانتقال إلى صفحة البحث."
          actionLabel="الذهاب إلى البحث"
          actionHref="/search"
        />
      </div>
    );
  }
}
