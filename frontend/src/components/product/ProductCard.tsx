// "use client";

// import Image from "next/image";
// import Link from "next/link";
// import { Heart, Store, ArrowLeft } from "lucide-react";
// import { Badge } from "@/components/ui/Badge";
// import { Button } from "@/components/ui/Button";
// import { ProductList } from "@/types/api";
// import { cn, formatPrice, getDiscountLabel, getProductImage } from "@/lib/utils";
// import { useFavorites } from "@/contexts/FavoritesContext";

// interface ProductCardProps {
//   product: ProductList;
// }

// export default function ProductCard({ product }: ProductCardProps) {
//   const { isFavorited, toggleFavorite } = useFavorites();
//   const isFav = isFavorited(product.id);

//   const discountLabel = getDiscountLabel(product.price_original, product.price_current, product.discount_percentage);
//   const hasDiscount = product.price_original && product.price_original > product.price_current;

//   return (
//     <article className="group relative flex h-full flex-col overflow-hidden rounded-xl bg-white border border-slate-300/60 shadow-md transition-all duration-300 hover:shadow-xl hover:border-primary/20 hover:border-2">
//       {/* Image Section with gradient overlay effect */}
//       <div className="relative aspect-[4/3] overflow-hidden bg-gradient-to-br from-slate-50 to-slate-100">
//         <div className="absolute inset-0 bg-gradient-to-t from-black/8 to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100 z-10" />
//         <Image
//           src={getProductImage(product.image_url)}
//           alt={product.image_alt_text || product.title_ar}
//           fill
//           sizes="(max-width: 768px) 100vw, 40vw"
//           className="object-cover transition-opacity duration-300 group-hover:opacity-95"
//         />

//         {/* Discount Badge with enhanced styling */}
//         {discountLabel && (
//           <Badge variant="deal" className="absolute right-3 top-3 z-20 shadow-lg bg-gradient-to-r from-red-500 to-pink-500 hover:from-red-600 hover:to-pink-600 text-white border-0">
//             <span className="font-bold text-sm">خصم {discountLabel}</span>
//           </Badge>
//         )}

//         {/* Favorite Button with enhanced styling */}
//         <button
//           type="button"
//           onClick={(e) => {
//             e.preventDefault();
//             toggleFavorite(product.id);
//           }}
//           className={cn(
//             "focus-ring absolute left-3 top-3 z-20 flex h-10 w-10 items-center justify-center rounded-full backdrop-blur-md transition-all duration-300",
//             isFav
//               ? "bg-gradient-to-r from-rose-500 to-red-500 text-white shadow-lg scale-105"
//               : "bg-white/95 text-slate-400 shadow-md hover:bg-rose-100 hover:text-rose-500 hover:scale-105"
//           )}
//           aria-label="إضافة إلى المفضلة"
//         >
//           <Heart className={cn("h-4 w-4 transition-all", isFav && "fill-current")} />
//         </button>

//         {/* Category pill at bottom of image */}
//         <div className="absolute bottom-3 left-3 z-20">
//           <span className="inline-flex items-center rounded-full bg-white/98 backdrop-blur-md px-3 py-1 text-xs font-bold text-primary shadow-lg border border-primary/20">
//             {product.category.name_ar}
//           </span>
//         </div>
//       </div>

//       {/* Content Section */}
//       <div className="flex flex-1 flex-col gap-3 p-4 md:p-5">
//         {/* Title */}
//         <Link href={`/product/${product.id}`} className="group/title">
//           <h3 className="line-clamp-2 text-base font-bold leading-7 text-slate-800 transition-colors duration-300 group-hover:text-primary">
//             {product.title_ar}
//           </h3>
//         </Link>

//         {/* Price Section with enhanced card */}
//         <div className="rounded-lg bg-gradient-to-br from-emerald-50 to-teal-50 p-3.5 border border-emerald-200/50 shadow-sm">
//           {hasDiscount && (
//             <p className="text-xs text-slate-500 line-through decoration-slate-300">
//               {formatPrice(product.price_original)}
//             </p>
//           )}
//           <div className="flex items-center justify-between gap-2 mt-1">
//             <p className="text-lg font-black bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent">{formatPrice(product.price_current)}</p>
//             {product.deal_status === "active_deal" ? (
//               <Badge variant="status" className="shadow-sm bg-gradient-to-r from-emerald-500 to-teal-500 text-white border-0">
//                 <span className="flex items-center gap-1">
//                   <span className="h-1.5 w-1.5 rounded-full bg-white animate-pulse" />
//                   عرض نشط
//                 </span>
//               </Badge>
//             ) : (
//               <Badge className="shadow-sm bg-slate-200 text-slate-700 border-0">محدّث</Badge>
//             )}
//           </div>
//         </div>

//         {/* CTA Button with enhanced styling */}
//         <Button asChild variant="cta" className="mt-auto w-full justify-center shadow-md hover:shadow-lg transition-shadow duration-300">
//           <a href={`/go/${product.id}`} target="_blank" rel="noopener noreferrer">
//             <span className="inline-flex items-center gap-2">
//               <Store className="h-4 w-4" />
//               اشتري الآن
//               <ArrowLeft className="h-3 w-3 mr-1" />
//             </span>
//           </a>
//         </Button>
//       </div>

//       {/* Decorative bottom gradient line */}
//       <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-emerald-500 via-teal-500 to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
//     </article>
//   );
// }
"use client";

import Image from "next/image";
import Link from "next/link";
import { Heart, Info, ShoppingCart } from "lucide-react";
import { ProductList } from "@/types/api";
import { cn, formatPrice, getProductImage } from "@/lib/utils";
import { useFavorites } from "@/contexts/FavoritesContext";

interface ProductCardProps {
  product: ProductList;
}

export default function ProductCard({ product }: ProductCardProps) {
  const { isFavorited, toggleFavorite } = useFavorites();
  const isFav = isFavorited(product.id);

  const hasDiscount =
    product.price_original && product.price_original > product.price_current;

  return (
    <article className="group relative flex h-full flex-col overflow-hidden rounded-2xl bg-white border border-slate-100 shadow-sm transition-all duration-300 hover:shadow-xl hover:-translate-y-1 hover:scale-[1.02]">
      
      {/* Image Container */}
      <div className="relative w-full bg-slate-50 overflow-hidden" style={{ aspectRatio: "1 / 1" }}>
        
        {/* Platform Badge - Top Right */}
        <div className="absolute top-2.5 right-2.5 z-30 bg-white/95 backdrop-blur-sm rounded-md px-2 py-0.5 text-[11px] font-bold text-slate-600 shadow-sm border border-slate-100">
          {product.platform === "amazon" ? "amazon" : product.platform}
        </div>

        {/* Discount Badge - Top Left */}
        {hasDiscount && product.discount_percentage > 0 && (
          <div className="absolute top-2.5 left-2.5 z-30 bg-green-500 rounded-lg px-2 py-1 shadow-md flex flex-col items-center leading-none">
            <span className="text-white text-xs font-extrabold">{product.discount_percentage}%</span>
          </div>
        )}

        {/* Product Image — object-contain to avoid cropping */}
        <Image
          src={getProductImage(product.image_url)}
          alt={product.image_alt_text || product.title_ar}
          fill
          sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
          className="object-contain p-3 transition-transform duration-500 group-hover:scale-105"
        />

        {/* Favorite Button */}
        <button
          type="button"
          onClick={(e) => {
            e.preventDefault();
            toggleFavorite(product.id);
          }}
          className={cn(
            "absolute bottom-2.5 left-2.5 z-30 flex h-8 w-8 items-center justify-center rounded-full shadow-md transition-all duration-300",
            isFav
              ? "bg-rose-500 text-white scale-110"
              : "bg-white/90 text-slate-400 hover:bg-white hover:text-rose-500 hover:scale-110"
          )}
          aria-label="إضافة إلى المفضلة"
        >
          <Heart className={cn("h-3.5 w-3.5 transition-all", isFav && "fill-current")} />
        </button>
      </div>

      {/* Content Section */}
      <div className="flex flex-1 flex-col gap-2 p-3.5" dir="rtl">
        
        {/* Category */}
        <span className="text-[11px] font-semibold text-blue-500 tracking-wide">
          {product.category.name_ar}
        </span>

        {/* Title */}
        <Link href={`/product/${product.id}`}>
          <h3 className="line-clamp-2 text-sm font-bold leading-5 text-slate-800 transition-colors duration-200 hover:text-blue-600 min-h-[40px]">
            {product.title_ar}
          </h3>
        </Link>

        {/* Price Section */}
        <div className="flex flex-col gap-0.5 bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl p-2.5 border border-green-100 mt-auto">
          {hasDiscount && (
            <p className="text-[11px] text-slate-400 line-through text-right">
              {formatPrice(product.price_original)}
            </p>
          )}
          {!hasDiscount && (
            <p className="text-[11px] text-slate-400 text-right">السعر</p>
          )}
          <p className="text-base font-extrabold text-emerald-600 text-right leading-none">
            {formatPrice(product.price_current)}
          </p>
        </div>

        {/* Buttons */}
        <div className="flex gap-2 mt-1">
          {/* Details Button */}
          <Link
            href={`/product/${product.id}`}
            className="flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl bg-slate-50 text-slate-600 text-xs font-semibold border border-slate-200 hover:bg-slate-100 transition-colors duration-200"
          >
            <Info className="h-3.5 w-3.5 shrink-0" />
            <span>التفاصيل</span>
          </Link>

          {/* Buy Now Button */}
          <a
            href={`/go/${product.id}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl bg-orange-500 text-white text-xs font-bold hover:bg-orange-600 active:scale-95 transition-all duration-200 shadow-sm hover:shadow-orange-200 hover:shadow-md"
          >
            <ShoppingCart className="h-3.5 w-3.5 shrink-0" />
            <span>اشتري الآن</span>
          </a>
        </div>
      </div>
    </article>
  );
}