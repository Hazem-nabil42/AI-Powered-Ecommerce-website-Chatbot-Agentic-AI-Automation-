import { ShieldCheck, Truck, RotateCcw, Lock } from "lucide-react";

const trustFeatures = [
  { icon: Truck, label: "شحن مجاني على الطلبات للسلع المختارة" },
  { icon: RotateCcw, label: "إرجاع سهل خلال ١٥ يوماً من الاستلام" },
  { icon: ShieldCheck, label: "منتجات أصلية ومضمونة من البائع" },
  { icon: Lock, label: "تسوق آمن ومدفوعات محمية بالكامل" },
];

export default function TrustSignals() {
  return (
    <div className="bg-slate-50 rounded-2xl p-6 border border-slate-100">
      <h3 className="font-bold text-slate-800 mb-5">لماذا تتسوق عبر دليلنا؟</h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {trustFeatures.map((feature, idx) => {
          const Icon = feature.icon;
          return (
            <div key={idx} className="flex items-start gap-3">
              <div className="bg-white rounded-full p-2 shadow-sm shrink-0 border border-slate-100 text-primary">
                <Icon className="w-5 h-5" />
              </div>
              <p className="text-sm text-slate-600 font-medium leading-relaxed">
                {feature.label}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
