"use client";

import { useState } from "react";
import Image from "next/image";
import { ProductImage } from "@/types/api";
import { getProductImage, cn } from "@/lib/utils";

interface ImageGalleryProps {
  images: ProductImage[];
  mainImageUrl: string | null;
  mainImageAlt: string | null;
  discountBadge?: React.ReactNode;
}

export default function ImageGallery({ images, mainImageUrl, mainImageAlt, discountBadge }: ImageGalleryProps) {
  const allImages = images.length > 0
    ? images
    : [{ image_url: mainImageUrl || "", alt_text: mainImageAlt || "Product image", sort_order: 0 }];

  const [activeIndex, setActiveIndex] = useState(0);
  const activeImage = allImages[activeIndex];

  return (
    <div className="flex flex-col-reverse md:flex-row gap-4">
      {/* Thumbnails */}
      {allImages.length > 1 && (
        <div className="flex md:flex-col gap-3 overflow-x-auto md:overflow-y-auto md:max-h-[500px] scrollbar-hide py-1">
          {allImages.map((img, idx) => (
            <button
              key={idx}
              onClick={() => setActiveIndex(idx)}
              className={cn(
                "relative flex-shrink-0 w-20 h-20 md:w-24 md:h-24 rounded-lg overflow-hidden border-2 transition-all",
                activeIndex === idx ? "border-primary shadow-md" : "border-slate-200 opacity-70 hover:opacity-100"
              )}
            >
              <Image
                src={getProductImage(img.image_url)}
                alt={img.alt_text || `Thumbnail ${idx + 1}`}
                fill
                className="object-cover"
              />
            </button>
          ))}
        </div>
      )}

      {/* Main Image - No zoom */}
      <div className="relative flex-1 rounded-2xl overflow-hidden bg-gradient-to-br from-slate-50 to-slate-100 border border-slate-200 shadow-soft">
        {discountBadge && (
          <div className="absolute right-4 top-4 z-10 pointer-events-none">{discountBadge}</div>
        )}
        <div className="relative w-full" style={{ paddingBottom: "75%" /* 4:3 aspect ratio */ }}>
          <Image
            src={getProductImage(activeImage.image_url)}
            alt={activeImage.alt_text || mainImageAlt || "Product image"}
            fill
            priority
            sizes="(max-width: 768px) 100vw, 50vw"
            className="object-contain rounded-2xl"
          />
        </div>
      </div>
    </div>
  );
}
