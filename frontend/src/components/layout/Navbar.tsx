"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ChevronDown, Menu, Search, User2, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { catalogApi, meApi } from "@/lib/api";
import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/Button";
import { Category } from "@/types/api";

export default function Navbar() {
  const router = useRouter();
  const { isAuthenticated, logout } = useAuth();
  const [mounted, setMounted] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [categories, setCategories] = useState<Category[]>([]);
  const [alertsCount, setAlertsCount] = useState(0);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    catalogApi.listCategories().then(setCategories).catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      setAlertsCount(0);
      return;
    }
    meApi.listAlerts()
      .then((res) => {
        const list = Array.isArray(res) ? res : (res as any).results || [];
        setAlertsCount(list.filter((a: any) => a.is_active).length);
      })
      .catch(() => setAlertsCount(0));
  }, [isAuthenticated]);

  const featuredCategories = categories.slice(0, 6);

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nextQuery = query.trim();
    if (!nextQuery) {
      return;
    }
    router.push(`/search?q=${encodeURIComponent(nextQuery)}`);
    setMenuOpen(false);
  };

  return (
    <header className="shell sticky top-0 z-40 pt-4">
      <div className="panel border-white/70 bg-white/85 px-4 py-3 md:px-6">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex flex-1 items-center justify-between gap-3 md:flex-none">
            <Link href="/" className="focus-ring flex items-center gap-3 rounded-button px-1 py-2">
              <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-hero text-lg font-black text-white shadow-soft">
                د
              </span>
              <div>
                <div className="text-lg font-black text-ink">دليل</div>
                <div className="text-xs text-slate-500">عروض يومية بلمسة عربية</div>
              </div>
            </Link>
            <button
              type="button"
              className="focus-ring inline-flex h-11 w-11 items-center justify-center rounded-button border border-line bg-white md:hidden"
              onClick={() => setMenuOpen((value) => !value)}
              aria-label="فتح القائمة"
            >
              {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>

          <form onSubmit={handleSubmit} className="order-3 w-full md:order-2 md:flex-1">
            <div className="flex items-center gap-2 rounded-[18px] border border-line bg-slate-50 px-3 py-2">
              <Search className="h-4 w-4 text-slate-400" />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="ابحث عن منتج أو فئة أو علامة تجارية"
                className="focus-ring h-10 flex-1 bg-transparent text-sm text-ink placeholder:text-slate-400"
                aria-label="البحث عن المنتجات"
              />
              <Button type="submit" size="sm" className="hidden md:inline-flex">
                ابحث
              </Button>
            </div>
          </form>

          <div className="order-2 hidden items-center gap-2 md:flex">
            <div className="relative">
              <button
                type="button"
                onClick={() => setDropdownOpen((v) => !v)}
                className="focus-ring flex cursor-pointer items-center gap-2 rounded-button border border-line px-4 py-2 text-sm font-semibold text-slate-700 bg-white"
                aria-expanded={dropdownOpen}
                aria-haspopup="listbox"
              >
                الأقسام <ChevronDown className={`h-4 w-4 transition-transform ${dropdownOpen ? "rotate-180" : ""}`} />
              </button>
              {dropdownOpen && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setDropdownOpen(false)} aria-hidden="true" />
                  <div className="absolute left-0 top-full z-20 mt-3 w-72 rounded-card border border-line bg-white p-3 shadow-soft">
                    <div className="grid gap-2">
                      {categories.map((category) => (
                        <Link key={category.id} href={`/category/${category.slug}`} onClick={() => setDropdownOpen(false)} className="rounded-button px-3 py-2 text-sm text-slate-700 transition hover:bg-slate-50 hover:text-primary">
                          {category.name_ar}
                        </Link>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
            {mounted && isAuthenticated ? (
              <>
                <Button asChild href="/dashboard" variant="secondary" size="sm">
                  <span className="relative inline-flex items-center gap-2">
                    <User2 className="h-4 w-4" /> لوحة التحكم
                    {alertsCount > 0 && (
                      <span className="absolute -top-1.5 -left-1.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
                        {alertsCount}
                      </span>
                    )}
                  </span>
                </Button>
                <Button variant="ghost" size="sm" onClick={logout}>
                  تسجيل الخروج
                </Button>
              </>
            ) : (
              <>
                <Button asChild href="/login" variant="ghost" size="sm">
                  تسجيل الدخول
                </Button>
                <Button asChild href="/register" size="sm">
                  إنشاء حساب
                </Button>
              </>
            )}
          </div>

          {mounted && menuOpen && featuredCategories.length ? (
            <div className="order-4 flex w-full flex-wrap gap-2 md:hidden">
              {featuredCategories.map((category) => (
                <Link key={category.id} href={`/category/${category.slug}`} className="rounded-full border border-line bg-slate-50 px-3 py-2 text-xs font-bold text-slate-700">
                  {category.name_ar}
                </Link>
              ))}
              {isAuthenticated ? (
                <Button asChild href="/dashboard" variant="secondary" size="sm" className="w-full justify-center">
                  لوحة التحكم
                </Button>
              ) : (
                <div className="flex w-full gap-2">
                  <Button asChild href="/login" variant="secondary" size="sm" className="flex-1 justify-center">
                    تسجيل الدخول
                  </Button>
                  <Button asChild href="/register" size="sm" className="flex-1 justify-center">
                    إنشاء حساب
                  </Button>
                </div>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
}
