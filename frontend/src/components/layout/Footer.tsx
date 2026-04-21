"use client";

import Link from "next/link";

const quickLinks = [
  { href: "/", label: "الرئيسية" },
  { href: "/search", label: "البحث" },
  { href: "/dashboard", label: "لوحة التحكم" },
  { href: "/register", label: "إنشاء حساب" },
];

const aboutLinks = [
  { href: "/", label: "من نحن" },
  { href: "/", label: "سياسة الخصوصية" },
  { href: "/", label: "الشروط والأحكام" },
];

export default function Footer() {
  return (
    <footer className="shell mt-12 pb-8 md:mt-16">
      <div className="overflow-hidden rounded-[28px] bg-gradient-footer px-6 py-10 text-white shadow-soft md:px-10 md:py-12">
        <div className="grid gap-10 md:grid-cols-[1.4fr_0.7fr_0.7fr_1fr]">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-3 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-sm font-semibold">
              منصة عربية لمطاردة العروض الذكية
            </div>
            <h2 className="text-3xl font-black leading-tight md:text-4xl">تسوق بثقة، واكتشف كل يوم تخفيضات تستحق المتابعة.</h2>
            <p className="max-w-2xl text-sm leading-8 text-slate-200 md:text-base">
              دليل يجمع العروض النشطة، المنتجات الموثوقة، وروابط الشراء السريعة في واجهة عربية واضحة تساعدك على اتخاذ قرار أسرع.
            </p>
            {/* Social media icons */}
            <div className="flex gap-3 pt-2">
              <a href="#" aria-label="تويتر" className="flex h-9 w-9 items-center justify-center rounded-full border border-white/20 text-white/70 transition hover:bg-white/10 hover:text-white">
                <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
              </a>
              <a href="#" aria-label="انستغرام" className="flex h-9 w-9 items-center justify-center rounded-full border border-white/20 text-white/70 transition hover:bg-white/10 hover:text-white">
                <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.741 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/></svg>
              </a>
            </div>
          </div>

          <div>
            <h3 className="text-lg font-bold">روابط سريعة</h3>
            <div className="mt-4 grid gap-3 text-sm text-slate-200">
              {quickLinks.map((link) => (
                <Link key={link.href + link.label} href={link.href} className="transition hover:text-white">
                  {link.label}
                </Link>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-lg font-bold">عن دليل</h3>
            <div className="mt-4 grid gap-3 text-sm text-slate-200">
              {aboutLinks.map((link) => (
                <Link key={link.label} href={link.href} className="transition hover:text-white">
                  {link.label}
                </Link>
              ))}
              <p className="mt-2">support@dlild.com</p>
            </div>
          </div>

          <div>
            <h3 className="text-lg font-bold">النشرة البريدية</h3>
            <p className="mt-2 text-sm text-slate-200">اشترك ليصلك أقوى العروض اليومية</p>
            <form onSubmit={(e) => e.preventDefault()} className="mt-4 flex gap-2">
              <input
                type="email"
                placeholder="بريدك الإلكتروني"
                className="flex-1 rounded-button border border-white/20 bg-white/10 px-3 py-2 text-sm text-white placeholder:text-slate-400 focus:border-white/40 focus:outline-none"
                aria-label="البريد الإلكتروني للنشرة البريدية"
              />
              <button type="submit" className="rounded-button bg-gradient-cta px-4 py-2 text-sm font-bold text-white transition hover:opacity-90">
                اشترك
              </button>
            </form>
            {/* Payment method logos */}
            <div className="mt-6">
              <p className="text-xs text-slate-400">طرق الدفع المدعومة</p>
              <div className="mt-2 flex gap-3">
                <span className="rounded bg-white/10 px-2 py-1 text-xs font-bold text-white/70">VISA</span>
                <span className="rounded bg-white/10 px-2 py-1 text-xs font-bold text-white/70">MC</span>
                <span className="rounded bg-white/10 px-2 py-1 text-xs font-bold text-white/70">مدى</span>
                <span className="rounded bg-white/10 px-2 py-1 text-xs font-bold text-white/70">Apple Pay</span>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-3 border-t border-white/10 pt-5 text-xs text-slate-300 md:flex-row md:items-center md:justify-between">
          <p>© 2026 دليل. جميع الحقوق محفوظة.</p>
          <p>مبني ليعرض العروض اليومية والمنتجات المحدثة بلغة عربية واضحة.</p>
        </div>
      </div>
    </footer>
  );
}
