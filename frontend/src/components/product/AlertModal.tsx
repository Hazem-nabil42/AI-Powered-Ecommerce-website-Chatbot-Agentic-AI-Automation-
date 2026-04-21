"use client";

import { useState } from "react";
import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { meApi } from "@/lib/api";
import { formatPrice } from "@/lib/utils";

interface AlertModalProps {
  productId: number;
  productName: string;
  currentPrice: number; // halalas
  isOpen: boolean;
  onClose: () => void;
}

export default function AlertModal({ productId, productName, currentPrice, isOpen, onClose }: AlertModalProps) {
  // Target price is entered in SAR (whole units) by the user, then stored as halalas
  const defaultTargetSar = Math.floor((currentPrice * 0.9) / 100);
  const [targetSar, setTargetSar] = useState<number>(defaultTargetSar);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      await meApi.createAlert(productId, targetSar * 100);
      setSuccess(true);
      setTimeout(() => {
        onClose();
        setSuccess(false);
      }, 2000);
    } catch (err: unknown) {
      const apiErr = err as { message?: string };
      setError(apiErr.message || "فشل في إنشاء التنبيه");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="إنشاء تنبيه بانخفاض السعر">
      <div className="space-y-4">
        {success ? (
          <div className="bg-emerald-50 text-emerald-800 p-4 rounded-lg text-sm font-medium text-center">
            تم تفعيل التنبيه بنجاح! سنرسل لك إشعاراً عند وصول السعر إلى هدفك.
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <p className="text-sm font-bold text-slate-800 mb-1">{productName}</p>
              <p className="text-xs text-slate-500 mb-4">السعر الحالي: {formatPrice(currentPrice)}</p>
            </div>
            
            <div className="space-y-2">
              <label htmlFor="targetPrice" className="text-sm font-semibold text-slate-700 block">
                السعر المستهدف (ر.س)
              </label>
              <input
                id="targetPrice"
                type="number"
                step="1"
                min="1"
                max={Math.floor(currentPrice / 100) - 1}
                value={targetSar}
                onChange={(e) => setTargetSar(Number(e.target.value))}
                className="w-full border border-slate-200 rounded-md p-3 focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none"
                required
              />
              <p className="text-xs text-slate-500">سيتم إخطارك إذا انخفض السعر إلى أو دون هذا المبلغ.</p>
            </div>

            {error && <p className="text-sm text-rose-500">{error}</p>}

            <div className="flex gap-3 pt-2">
              <Button type="submit" className="flex-1 justify-center" disabled={isLoading}>
                {isLoading ? "جاري الحفظ..." : "تأكيد التنبيه"}
              </Button>
              <Button type="button" variant="secondary" onClick={onClose} disabled={isLoading}>
                إلغاء
              </Button>
            </div>
          </form>
        )}
      </div>
    </Modal>
  );
}
