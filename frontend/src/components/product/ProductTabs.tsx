"use client";

import { ProductDetail } from "@/types/api";

interface ProductTabsProps {
  product: ProductDetail;
}

export default function ProductTabs({ product }: ProductTabsProps) {
  return (
    <div className="mt-12 bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm p-6 md:p-8">
      {/* All sections displayed side-by-side in a horizontal grid — NO dropdowns / accordions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 divide-y md:divide-y-0 md:divide-x divide-slate-100">

        {/* ── 1. Description ── */}
        <div className="space-y-4 pt-6 md:pt-0 md:pe-8 first:pt-0">
          <h3 className="font-bold text-lg text-slate-800 border-b border-slate-100 pb-2">
            الوصف وتفاصيل المنتج
          </h3>

          {/* Arabic description */}
          {product.description_ar ? (
            <p className="text-sm text-slate-600 leading-8">{product.description_ar}</p>
          ) : (
            <p className="text-sm text-slate-400 italic">لا يوجد وصف متاح لهذا المنتج حالياً.</p>
          )}

          {/* English title — shown inline as a labelled field, NOT a dropdown */}
          {product.title_en && (
            <div className="mt-3 rounded-lg bg-slate-50 border border-slate-100 px-4 py-3">
              <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">
                English Title
              </p>
              <p className="text-sm font-medium text-slate-700 font-sans" dir="ltr">
                {product.title_en}
              </p>
            </div>
          )}
        </div>

        {/* ── 2. Specs ── */}
        <div className="space-y-4 pt-6 md:pt-0 md:px-8">
          <h3 className="font-bold text-lg text-slate-800 border-b border-slate-100 pb-2">
            المواصفات التقنية
          </h3>
          <dl className="space-y-3 text-sm">
            <div className="grid grid-cols-2 gap-2 border-b border-slate-50 pb-3">
              <dt className="text-slate-500 font-medium">العلامة التجارية</dt>
              <dd className="font-bold text-slate-800">{product.brand || "غير محدد"}</dd>
            </div>
            <div className="grid grid-cols-2 gap-2 border-b border-slate-50 pb-3">
              <dt className="text-slate-500 font-medium">القسم</dt>
              <dd className="font-bold text-slate-800">{product.category?.name_ar || "-"}</dd>
            </div>
            <div className="grid grid-cols-2 gap-2 border-b border-slate-50 pb-3">
              <dt className="text-slate-500 font-medium">المنصة</dt>
              <dd className="font-bold text-slate-800 capitalize">{product.platform}</dd>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <dt className="text-slate-500 font-medium">حالة العرض</dt>
              <dd className="font-bold text-slate-800">
                {product.deal_status === "active_deal" ? "نشط" : "عادي"}
              </dd>
            </div>
          </dl>
        </div>

        {/* ── 3. Reviews ── */}
        <div className="space-y-4 pt-6 md:pt-0 md:ps-8">
          <h3 className="font-bold text-lg text-slate-800 border-b border-slate-100 pb-2">
            التقييمات
          </h3>
          <div className="flex flex-col items-center sm:flex-row sm:items-start gap-4">
            <div className="flex flex-col items-center justify-center bg-slate-50 rounded-2xl p-5 border border-slate-100 w-28 h-28 shrink-0">
              <span className="text-4xl font-black text-slate-800">
                {product.rating_value ? product.rating_value.toFixed(1) : "-"}
              </span>
              <span className="text-xs font-semibold text-slate-500 mt-1">من 5</span>
            </div>
            <div className="flex-1 text-center sm:text-right space-y-2">
              <p className="text-sm font-medium text-slate-700">
                استناداً إلى {product.rating_count?.toLocaleString("ar-SA") || 0} تقييماً على{" "}
                <span className="capitalize">{product.platform || "Amazon"}</span>
              </p>
              <p className="text-xs text-slate-500">
                يتم جلب بيانات التقييم بشكل دوري من صفحة المنتج الأصلية.
              </p>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
