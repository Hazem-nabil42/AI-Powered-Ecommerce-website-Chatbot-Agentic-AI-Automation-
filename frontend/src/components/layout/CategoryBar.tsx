import Link from "next/link";
import { Smartphone, Laptop, Headphones, Gamepad2, Watch, Tv2, Home, Car, BookOpen, Shirt, Sparkles, Package } from "lucide-react";
import { catalogApi } from "@/lib/api";
import { cn } from "@/lib/utils";

const categoryIcons = [Smartphone, Laptop, Headphones, Gamepad2, Watch, Tv2, Home, Car, BookOpen, Shirt, Sparkles, Package];

export default async function CategoryBar() {
  const categories = await catalogApi.listCategories();

  return (
    <section className="shell mt-6 md:mt-8">
      <div className="panel overflow-hidden p-4 md:p-5">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.3em] text-primary/70">الفئات</p>
            <h2 className="mt-2 text-xl font-bold text-ink">تصفّح المتاجر حسب القسم</h2>
          </div>
          <Link href="/category/all" className="text-sm font-semibold text-primary transition hover:text-[#005fbb]">
            عرض الكل
          </Link>
        </div>
        <div className="flex gap-3 overflow-x-auto pb-2">
          {categories.map((category, index) => {
            const Icon = categoryIcons[index % categoryIcons.length];
            return (
              <Link
                key={category.id}
                href={`/category/${category.slug}`}
                className={cn(
                  "focus-ring flex min-w-[148px] shrink-0 items-center gap-3 rounded-card border border-line/70 bg-slate-50 px-4 py-3 transition hover:-translate-y-0.5 hover:border-primary/30 hover:bg-white",
                )}
              >
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                  <Icon className="h-5 w-5" />
                </span>
                <span className="text-sm font-bold text-ink">{category.name_ar}</span>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}
