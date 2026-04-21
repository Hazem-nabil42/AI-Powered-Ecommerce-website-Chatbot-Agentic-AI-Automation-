"use client";

import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Category } from "@/types/api";
import { cn } from "@/lib/utils";
import Link from "next/link";

interface SidebarProps {
  categories: Category[];
  basePath: string;
}

function FilterGroup({ title, children, defaultOpen = true }: { title: string; children: React.ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border-t pt-4 first:border-0 first:pt-0">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between text-sm font-semibold text-slate-700"
      >
        {title}
        <ChevronDown className={cn("h-4 w-4 transition-transform", open && "rotate-180")} />
      </button>
      {open && <div className="mt-3">{children}</div>}
    </div>
  );
}

const DISCOUNT_OPTIONS = [
  { value: "10", label: "١٠٪ وأكثر" },
  { value: "20", label: "٢٠٪ وأكثر" },
  { value: "30", label: "٣٠٪ وأكثر" },
  { value: "50", label: "٥٠٪ وأكثر" },
];

export default function Sidebar({ categories, basePath }: SidebarProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const pathname = usePathname();

  const [minPrice, setMinPrice] = useState(searchParams.get("min_price") || "");
  const [maxPrice, setMaxPrice] = useState(searchParams.get("max_price") || "");
  const [dealStatus, setDealStatus] = useState(searchParams.get("deal_status") || "");
  const [discount, setDiscount] = useState(searchParams.get("discount_percentage__gte") || "");

  useEffect(() => {
    setMinPrice(searchParams.get("min_price") || "");
    setMaxPrice(searchParams.get("max_price") || "");
    setDealStatus(searchParams.get("deal_status") || "");
    setDiscount(searchParams.get("discount_percentage__gte") || "");
  }, [searchParams]);

  const updateFilters = useCallback(
    (updates: Record<string, string | null>) => {
      const params = new URLSearchParams(searchParams.toString());
      Object.entries(updates).forEach(([key, value]) => {
        if (value === null || value === "") {
          params.delete(key);
        } else {
          params.set(key, value);
        }
      });
      params.delete("page");
      router.push(`${basePath}?${params.toString()}`);
    },
    [router, searchParams, basePath]
  );

  const applyPriceFilter = () => {
    updateFilters({ min_price: minPrice, max_price: maxPrice });
  };

  const clearFilters = () => {
    router.push(basePath);
  };

  const currentSlug = pathname.split("/category/")[1] || "";

  return (
    <aside className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-slate-800">التصفيات</h3>
          <button onClick={clearFilters} className="text-xs text-rose-500 hover:underline">
            مسح الكل
          </button>
        </div>

        <div className="space-y-4">
          <FilterGroup title="الأقسام">
            <div className="space-y-1 max-h-48 overflow-y-auto text-sm">
              <Link
                href="/category/all"
                className={cn(
                  "block rounded-md px-3 py-1.5 transition hover:bg-slate-50",
                  currentSlug === "all" ? "bg-primary/10 font-bold text-primary" : "text-slate-600"
                )}
              >
                جميع الأقسام
              </Link>
              {categories.map((cat) => (
                <Link
                  key={cat.id}
                  href={`/category/${cat.slug}`}
                  className={cn(
                    "flex items-center justify-between rounded-md px-3 py-1.5 transition hover:bg-slate-50",
                    currentSlug === cat.slug ? "bg-primary/10 font-bold text-primary" : "text-slate-600"
                  )}
                >
                  <span>{cat.name_ar}</span>
                  {cat.product_count != null && (
                    <span className="text-xs text-slate-400">{cat.product_count}</span>
                  )}
                </Link>
              ))}
            </div>
          </FilterGroup>

          <FilterGroup title="السعر (ر.س)">
            <div className="flex gap-2">
              <input
                type="number"
                placeholder="من"
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
                className="w-full rounded-md border p-2 text-sm"
              />
              <input
                type="number"
                placeholder="إلى"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                className="w-full rounded-md border p-2 text-sm"
              />
            </div>
            <Button onClick={applyPriceFilter} variant="secondary" className="w-full mt-2 text-xs py-1.5 h-auto">
              تطبيق
            </Button>
          </FilterGroup>

          <FilterGroup title="حالة العرض">
            <div className="space-y-2 text-sm text-slate-600">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="dealStatus"
                  checked={dealStatus === ""}
                  onChange={() => updateFilters({ deal_status: null })}
                />
                الكل
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="dealStatus"
                  checked={dealStatus === "active_deal"}
                  onChange={() => updateFilters({ deal_status: "active_deal" })}
                />
                عروض نشطة فقط
              </label>
            </div>
          </FilterGroup>

          <FilterGroup title="نسبة الخصم">
            <div className="space-y-2 text-sm text-slate-600">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="discount"
                  checked={discount === ""}
                  onChange={() => updateFilters({ discount_percentage__gte: null })}
                />
                الكل
              </label>
              {DISCOUNT_OPTIONS.map((opt) => (
                <label key={opt.value} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    name="discount"
                    checked={discount === opt.value}
                    onChange={() => updateFilters({ discount_percentage__gte: opt.value })}
                  />
                  {opt.label}
                </label>
              ))}
            </div>
          </FilterGroup>
        </div>
      </div>
    </aside>
  );
}
