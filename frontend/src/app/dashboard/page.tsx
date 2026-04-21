"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { AuthGuard } from "@/components/auth/AuthGuard";
import { meApi } from "@/lib/api";
import { Favorite, Alert } from "@/types/api";
import ProductCard from "@/components/product/ProductCard";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Trash2 } from "lucide-react";
import Link from "next/link";
import { formatPrice } from "@/lib/utils";

export default function DashboardPage() {
  const [favorites, setFavorites] = useState<Favorite[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [activeTab, setActiveTab] = useState<"favorites" | "alerts">("favorites");
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [favsRes, alertsRes] = await Promise.all([
          meApi.listFavorites(),
          meApi.listAlerts(),
        ]);
        setFavorites(Array.isArray(favsRes) ? favsRes : (favsRes as any).results || []);
        setAlerts(Array.isArray(alertsRes) ? alertsRes : (alertsRes as any).results || []);
      } catch (error) {
        console.error("Failed to load dashboard data", error);
      } finally {
        setIsLoading(false);
      }
    }
    loadData();
  }, []);

  const removeFavorite = async (id: number) => {
    await meApi.deleteFavorite(id);
    setFavorites((prev) => prev.filter((f) => f.id !== id));
  };

  const removeAlert = async (id: number) => {
    await meApi.deleteAlert(id);
    setAlerts((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <AuthGuard message="يجب تسجيل الدخول لعرض قائمة الأمنيات والتنبيهات">
      <div className="shell py-10 space-y-8">
        <div>
          <h1 className="text-3xl font-bold text-slate-800 tracking-tight">لوحة التحكم</h1>
          <p className="text-slate-500 mt-2">قم بإدارة أمنياتك وتنبيهات الأسعار الخاصة بك.</p>
        </div>

        <div className="flex gap-4 border-b border-slate-200">
          <button
            onClick={() => setActiveTab("favorites")}
            className={`pb-3 font-semibold text-sm transition transition-colors ${
              activeTab === "favorites" ? "border-b-2 border-primary text-primary" : "text-slate-500"
            }`}
          >
            المنتجات المفضلة ({favorites.length})
          </button>
          <button
            onClick={() => setActiveTab("alerts")}
            className={`pb-3 font-semibold text-sm transition transition-colors ${
              activeTab === "alerts" ? "border-b-2 border-primary text-primary" : "text-slate-500"
            }`}
          >
            تنبيهات انخفاض السعر ({alerts.length})
          </button>
        </div>

        {isLoading ? (
          <div className="flex justify-center p-12">
            <span className="w-8 h-8 rounded-full border-4 border-primary border-t-transparent animate-spin inline-block"></span>
          </div>
        ) : activeTab === "favorites" ? (
          favorites.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {favorites.map((fav) => (
                <div key={fav.id} className="relative group">
                  <ProductCard product={fav.product as any} />
                  <button 
                    onClick={() => removeFavorite(fav.id)}
                    className="absolute top-3 left-[3.25rem] bg-white rounded-full p-2 shadow-sm text-slate-400 hover:text-rose-500 hover:bg-rose-50 z-10 opacity-0 group-hover:opacity-100 transition"
                    title="إزالة من المفضلة"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="لا توجد منتجات مفضلة" description="تصفح العروض وأضف ما يعجبك للمفضلة لشرائه لاحقاً." />
          )
        ) : (
          alerts.length > 0 ? (
            <div className="space-y-4">
              {alerts.map((alert) => (
                <div key={alert.id} className="bg-white rounded-2xl border border-slate-100 p-5 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-6">
                  <div className="flex items-center gap-4 flex-1">
                    <Image src={alert.product.image_url || "/images/placeholder.svg"} width={64} height={64} className="rounded-md object-cover" alt="" />
                    <div>
                      <Link href={`/product/${alert.product.id}`} className="font-bold text-slate-800 hover:text-primary line-clamp-1">
                        {alert.product.title_ar}
                      </Link>
                      <div className="flex items-center gap-4 mt-2 text-sm text-slate-500">
                        <span>السعر الحالي: {formatPrice(alert.product.price_current)}</span>
                        <span>السعر المستهدف: <strong className="text-emerald-600">{formatPrice(alert.target_price)}</strong></span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className={`text-xs px-3 py-1 rounded-full font-medium ${alert.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
                      {alert.is_active ? "نشط" : "غير نشط"}
                    </span>
                    <Button variant="secondary" onClick={() => removeAlert(alert.id)} className="text-rose-600 border-none bg-rose-50 px-3">
                      <Trash2 className="w-4 h-4 mr-0" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="لا توجد تنبيهات نشطة" description="يمكنك إنشاء تنبيه من صفحة تفاصيل أي منتج لمراقبة أسعاره." />
          )
        )}
      </div>
    </AuthGuard>
  );
}