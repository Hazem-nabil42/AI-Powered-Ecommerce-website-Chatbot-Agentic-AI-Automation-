import { catalogApi } from "@/lib/api";
import { Metadata } from "next";

export async function generateMetadata({ searchParams }: { searchParams: Promise<Record<string, string>> }): Promise<Metadata> {
  const resolvedSearchParams = await searchParams;
  const q = resolvedSearchParams.q || "";

  return {
    title: q ? `نتائج البحث عن "${q}" | دليل` : 'البحث | دليل',
    description: q ? `ابحث واكتشف أفضل الأسعار لـ ${q} والعديد من المنتجات الأخرى.` : 'ابحث عن أحدث المنتجات والعروض.',
  };
}
import ProductCard from "@/components/product/ProductCard";
import Sidebar from "@/components/category/Sidebar";
import SortSelect from "@/components/filters/SortSelect";
import { EmptyState } from "@/components/ui/EmptyState";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Suspense } from "react";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string>>;
}) {
  const resolvedSearchParams = await searchParams;
  const query = resolvedSearchParams.q || "";
  const page = Number(resolvedSearchParams.page) || 1;
  const sort = resolvedSearchParams.sort || "-discount_percentage";

  const productsData = await catalogApi.listProducts({
    search: query,
    page,
    ordering: sort,
    price_current__gte: resolvedSearchParams.price_current__gte ? Number(resolvedSearchParams.price_current__gte) : undefined,
    price_current__lte: resolvedSearchParams.price_current__lte ? Number(resolvedSearchParams.price_current__lte) : undefined,
    deal_status: resolvedSearchParams.deal_status,
  }).catch(() => null);

  const categories = await catalogApi.listCategories().catch(() => []);

  return (
    <div className="shell py-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-slate-800 tracking-tight">
          نتائج البحث عن: &quot;{query}&quot;
        </h1>
        <p className="text-sm text-slate-500 mt-2">{productsData?.count ?? 0} نتيجة</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-8">
        <div className="hidden lg:block">
          <Suspense fallback={null}>
            <Sidebar categories={categories} basePath={`/search`} />
          </Suspense>
        </div>

        <div className="flex flex-col gap-6">
          <div className="flex justify-end mb-2">
            <Suspense fallback={null}>
              <SortSelect current={sort} basePath="/search" />
            </Suspense>
          </div>

          {productsData?.results?.length ? (
            <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {productsData.results.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          ) : (
            <EmptyState 
              title="لم يتم العثور على أية نتائج" 
              description="لم نجد أي منتجات تطابق معايير البحث الحالية. يرجى تجربة كلمات مفتاحية أخرى أو تغيير التصفيات." 
            />
          )}

          {productsData?.next || productsData?.previous ? (
            <div className="flex justify-center gap-4 mt-8">
              <Button asChild variant="secondary" disabled={!productsData.previous}>
                <Link href={`/search?q=${encodeURIComponent(query)}&page=${page - 1}`} className={!productsData.previous ? 'pointer-events-none opacity-50' : ''}>
                  السابق
                </Link>
              </Button>
              <div className="flex items-center text-sm font-semibold">{page}</div>
              <Button asChild variant="secondary" disabled={!productsData.next}>
                <Link href={`/search?q=${encodeURIComponent(query)}&page=${page + 1}`} className={!productsData.next ? 'pointer-events-none opacity-50' : ''}>
                  التالي
                </Link>
              </Button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}