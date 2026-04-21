import { catalogApi } from "@/lib/api";
import ProductCard from "@/components/product/ProductCard";
import Sidebar from "@/components/category/Sidebar";
import { EmptyState } from "@/components/ui/EmptyState";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import SortSelect from "@/components/filters/SortSelect";
import { Metadata } from "next";
import { Suspense } from "react";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const resolvedParams = await params;
  const category = await catalogApi.getCategory(resolvedParams.slug).catch(() => null);

  return {
    title: category ? `عروض ${category.name_ar} | دليل` : 'عروض الفئات | دليل',
    description: category ? `اكتشف أقوى الخصومات والعروض على ${category.name_ar} في دليل. تسوق الآن بأفضل الأسعار المحدثة يومياً.` : 'تصفح أقوى العروض في كافة الفئات',
  };
}

export default async function CategoryPage({
  params,
  searchParams,
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const resolvedParams = await params;
  const resolvedSearchParams = await searchParams;
  const slug = resolvedParams.slug;

  const page = Number(resolvedSearchParams.page) || 1;
  const sort = (resolvedSearchParams.sort as string) || "-discount_percentage";

  const minPrice = resolvedSearchParams.min_price ? Number(resolvedSearchParams.min_price) : undefined;
  const maxPrice = resolvedSearchParams.max_price ? Number(resolvedSearchParams.max_price) : undefined;
  const dealStatus = resolvedSearchParams.deal_status as string | undefined;

  const [category, productsData, categories] = await Promise.all([
    catalogApi.getCategory(slug).catch(() => null),
    catalogApi.listProducts({
      category__slug: slug === "all" ? undefined : slug,
      page,
      ordering: sort,
      price_current__gte: minPrice,
      price_current__lte: maxPrice,
      deal_status: dealStatus,
    }).catch(() => null),
    catalogApi.listCategories().catch(() => []),
  ]);

  return (
    <div className="shell py-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-slate-800 tracking-tight">
          {slug === "all" ? "جميع المنتجات" : category ? `عروض ${category.name_ar}` : `القسم: ${slug}`}
        </h1>
        <p className="text-sm text-slate-500 mt-2">{productsData?.count ?? 0} منتجاً متاحاً</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-8">
        <div className="hidden lg:block">
          <Suspense fallback={null}>
            <Sidebar categories={categories} basePath={`/category/${slug}`} />
          </Suspense>
        </div>

        <div className="flex flex-col gap-6">
          {/* Mobile Sidebar Toggle would go here */}
          
          <div className="flex justify-end mb-2">
            <Suspense fallback={null}>
              <SortSelect current={sort} basePath={`/category/${slug}`} />
            </Suspense>
          </div>

          {productsData?.results?.length ? (
            <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {productsData.results.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          ) : (
            <EmptyState title="لا توجد منتجات" description="حاول تعديل خيارات التصفية أو التبديل إلى قسم آخر." />
          )}

          {/* Simple Pagination */}
          {productsData?.next || productsData?.previous ? (
            <div className="flex justify-center gap-4 mt-8">
              <Button asChild variant="secondary" disabled={!productsData.previous}>
                <Link href={`/category/${slug}?page=${page - 1}`} className={!productsData.previous ? 'pointer-events-none opacity-50' : ''}>
                  السابق
                </Link>
              </Button>
              <div className="flex items-center text-sm font-semibold">{page}</div>
              <Button asChild variant="secondary" disabled={!productsData.next}>
                <Link href={`/category/${slug}?page=${page + 1}`} className={!productsData.next ? 'pointer-events-none opacity-50' : ''}>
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