"use client";

import Link from "next/link";
import { Button } from "@/components/ui/Button";

export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] p-8 text-center space-y-6">
      <h1 className="text-8xl font-black text-slate-200">404</h1>
      <h2 className="text-2xl font-bold text-slate-800">الصفحة غير موجودة</h2>
      <p className="text-slate-600 max-w-md">
        عذراً، لم نتمكن من العثور على الصفحة التي تبحث عنها. ربما تم حذفها أو تم تغيير رابطها.
      </p>
      <Button asChild className="mt-4">
        <Link href="/">العودة للصفحة الرئيسية</Link>
      </Button>
    </div>
  );
}