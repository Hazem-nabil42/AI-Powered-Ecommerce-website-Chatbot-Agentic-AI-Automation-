"use client";

import { useRef } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import ProductCard from "@/components/product/ProductCard";
import { Button } from "@/components/ui/Button";
import { ProductList } from "@/types/api";

interface ProductCarouselProps {
  products: ProductList[];
}

export default function ProductCarousel({ products }: ProductCarouselProps) {
  const trackRef = useRef<HTMLDivElement>(null);

  const scrollByAmount = (direction: number) => {
    const track = trackRef.current;
    if (!track) {
      return;
    }

    track.scrollBy({ left: direction * 360, behavior: "smooth" });
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <div className="flex gap-2">
          <Button type="button" variant="secondary" size="sm" onClick={() => scrollByAmount(-1)} aria-label="السابق">
            <ChevronRight className="h-4 w-4" />
          </Button>
          <Button type="button" variant="secondary" size="sm" onClick={() => scrollByAmount(1)} aria-label="التالي">
            <ChevronLeft className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div ref={trackRef} className="flex gap-5 overflow-x-auto pb-2 animate-carousel-in">
        {products.map((product) => (
          <div key={product.id} className="w-[290px] shrink-0 md:w-[340px]">
            <ProductCard product={product} />
          </div>
        ))}
      </div>
    </div>
  );
}
