import { catalogApi } from "@/lib/api";
import { notFound } from "next/navigation";
import ImageGallery from "@/components/product/ImageGallery";
import PricingBox from "@/components/product/PricingBox";
import TrustSignals from "@/components/product/TrustSignals";
import ProductTabs from "@/components/product/ProductTabs";
import ProductCarousel from "@/components/product/ProductCarousel";
import { Badge } from "@/components/ui/Badge";
import { getDiscountLabel } from "@/lib/utils";
import { Metadata } from "next";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const resolvedParams = await params;
  const product = await catalogApi.getProduct(resolvedParams.id).catch(() => null);

  if (!product) {
    return { title: 'منتج غير موجود | دليل' };
  }

  return {
    title: `${product.title_ar} | دليل`,
    description: `اشترِ ${product.title_ar} بأفضل سعر ${product.price_current} رس فقط. ${product.description_ar?.slice(0, 100)}...`,
    openGraph: {
      title: product.title_ar,
      description: `اكتشف أفضل عروض ${product.category.name_ar} على دليل.`,
      images: product.image_url ? [product.image_url] : [],
    },
  };
}

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = await params;
  const product = await catalogApi.getProduct(resolvedParams.id).catch(() => null);

  if (!product) {
    notFound();
  }

  // Fetch related products based on same category
  const relatedResponse = await catalogApi.listProducts({
    category__slug: product.category.slug,
    page_size: 6,
  }).catch(() => null);
  
  const relatedProducts = relatedResponse?.results?.filter(p => p.id !== product.id) || [];

  const discountLabel = getDiscountLabel(product.price_original, product.price_current, product.discount_percentage);

  return (
    <div className="shell py-8 space-y-14">
      
      {/* Top Section */}
      <section className="grid grid-cols-1 lg:grid-cols-[1.2fr_0.8fr] gap-8 lg:gap-14">
        
        {/* Left: Image Gallery */}
        <div className="min-w-0">
          <ImageGallery 
            images={product.images || []}
            mainImageUrl={product.image_url}
            mainImageAlt={product.image_alt_text || product.title_ar}
            discountBadge={
              discountLabel ? (
                <Badge variant="deal" className="shadow-md">
                  خصم {discountLabel}
                </Badge>
              ) : null
            }
          />
        </div>

        {/* Right: Product Summary & Buying Actions */}
        <div className="flex flex-col gap-6">
          <div className="space-y-4 border-b border-slate-100 pb-6">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-primary/80">
              {product.brand || product.category.name_ar}
            </p>
            <h1 className="text-2xl md:text-3xl font-bold text-slate-800 leading-[1.4]">
              {product.title_ar}
            </h1>
            {product.title_en && (
              <p className="text-sm font-medium text-slate-500 font-sans" dir="ltr">
                {product.title_en}
              </p>
            )}
            
            <div className="flex items-center gap-3">
              <Badge variant={product.deal_status === "active_deal" ? "status" : "neutral"}>
                {product.deal_status === "active_deal" ? "عرض نشط الآن" : "متاح بالمتجر"}
              </Badge>
              <span className="text-xs font-semibold text-slate-400">
                رقم الصنف: {product.id}
              </span>
            </div>
          </div>

          <PricingBox 
            productId={product.id}
            productName={product.title_ar}
            currentPrice={product.price_current}
            originalPrice={product.price_original}
            discountPercentage={product.discount_percentage}
          />

          <TrustSignals />
        </div>
      </section>

      {/* Product Tabs Details */}
      <section>
        <ProductTabs product={product} />
      </section>

      {/* Related Products Carousel */}
      {relatedProducts.length > 0 && (
        <section className="pt-8 border-t border-slate-200">
          <div className="mb-6">
            <h2 className="section-title">عروض مشابهة قد تعجبك</h2>
            <p className="section-copy mt-2">منتجات مخفضة أخرى من نفس القسم.</p>
          </div>
          <ProductCarousel products={relatedProducts} />
        </section>
      )}

    </div>
  );
}