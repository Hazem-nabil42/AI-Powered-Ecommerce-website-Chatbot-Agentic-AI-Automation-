"use client";

import { useEffect } from "react";
import { Button } from "@/components/ui/Button";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log the error to an error reporting service
    console.error("Application error:", error);
  }, [error]);

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] p-8 text-center space-y-6">
      <h2 className="text-3xl font-bold text-slate-800">حدث خطأ</h2>
      <p className="text-slate-600 max-w-md">
        نأسف، لقد واجهنا مشكلة أثناء معالجة طلبك. يرجى المحاولة مرة أخرى أو العودة لاحقاً.
      </p>
      <div className="flex gap-4 mt-6">
        <Button onClick={() => reset()} variant="primary">
          إعادة المحاولة
        </Button>
      </div>
    </div>
  );
}
