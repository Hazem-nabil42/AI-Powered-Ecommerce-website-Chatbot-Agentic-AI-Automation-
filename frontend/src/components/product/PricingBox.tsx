"use client";

import { useState } from "react";
import { Bell, ExternalLink, Tag } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { formatPrice } from "@/lib/utils";
import { useAuth } from "@/hooks/useAuth";
import AlertModal from "./AlertModal";

interface PricingBoxProps {
  productId: number;
  productName: string;
  currentPrice: number;
  originalPrice: number | null;
  discountPercentage: number;
}

export default function PricingBox({ productId, productName, currentPrice, originalPrice, discountPercentage }: PricingBoxProps) {
  const { isAuthenticated } = useAuth();
  const [alertOpen, setAlertOpen] = useState(false);
  const savings = originalPrice ? originalPrice - currentPrice : 0;

  const handleAlertClick = () => {
    if (!isAuthenticated) {
      window.location.href = `/login?next=/product/${productId}`;
      return;
    }
    setAlertOpen(true);
  };

  return (
    <div className="rounded-2xl bg-gradient-to-br from-emerald-50 to-teal-50 border border-emerald-100 p-6 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-semibold text-emerald-700/80 mb-1 flex items-center gap-1.5">
            <Tag className="w-4 h-4" /> أفضل سعر مسجل
          </p>
          <div className="flex items-end gap-3 flex-wrap">
            <h2 className="text-4xl font-black text-emerald-800">{formatPrice(currentPrice)}</h2>
            {originalPrice && (
              <p className="text-lg text-slate-400 line-through mb-1">{formatPrice(originalPrice)}</p>
            )}
          </div>
        </div>
        
        {discountPercentage > 0 && (
          <div className="bg-emerald-600 text-white font-bold text-lg px-3 py-1.5 rounded-lg shadow-sm">
            وفر {discountPercentage}%
          </div>
        )}
      </div>

      {savings > 0 && (
        <div className="bg-white/60 rounded-lg p-3 text-sm text-emerald-800 font-medium">
          أنت توفر <span className="font-bold">{formatPrice(savings)}</span> عند شرائك الآن
        </div>
      )}

      <Button asChild variant="cta" className="w-full text-lg h-14 justify-center shadow-md">
        <a href={`/go/${productId}`} target="_blank" rel="noopener noreferrer">
          <span className="flex items-center gap-2">
            تسوق الآن من المتجر <ExternalLink className="w-5 h-5" />
          </span>
        </a>
      </Button>

      <button
        type="button"
        onClick={handleAlertClick}
        className="w-full flex items-center justify-center gap-2 rounded-xl border border-emerald-200 bg-white/50 py-3 text-sm font-semibold text-emerald-700 transition hover:bg-white"
      >
        <Bell className="w-4 h-4" />
        تنبيهني عند انخفاض السعر
      </button>

      <p className="text-xs text-center text-slate-500 leading-relaxed">
        قد يتغير السعر في المتجر النهائي بنائاً على وقت التحديث وتوافر العرض. 
        نحن نحصل على عمولة عند الشراء من خلال هذا الرابط.
      </p>

      <AlertModal
        productId={productId}
        productName={productName}
        currentPrice={currentPrice}
        isOpen={alertOpen}
        onClose={() => setAlertOpen(false)}
      />
    </div>
  );
}
