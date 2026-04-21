"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";

interface AuthGuardProps {
  children: React.ReactNode;
  mode?: "page" | "action";
  fallback?: React.ReactNode;
  message?: string;
}

export function AuthGuard({
  children,
  mode = "page",
  fallback,
  message = "يجب تسجيل الدخول أولاً للوصول إلى هذه الميزة.",
}: AuthGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { isAuthenticated, isLoading } = useAuth();
  const [showPrompt, setShowPrompt] = useState(false);

  useEffect(() => {
    if (!isLoading && !isAuthenticated && mode === "page") {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [isAuthenticated, isLoading, mode, pathname, router]);

  if (isLoading) {
    return fallback ?? null;
  }

  if (isAuthenticated) {
    return <>{children}</>;
  }

  if (mode === "page") {
    return fallback ?? null;
  }

  const loginHref = `/login?next=${encodeURIComponent(pathname)}`;
  const registerHref = `/register?next=${encodeURIComponent(pathname)}`;

  return (
    <>
      <button type="button" onClick={() => setShowPrompt(true)}>
        {children}
      </button>
      <Modal isOpen={showPrompt} onClose={() => setShowPrompt(false)} title="سجّل دخولك أولاً">
        <div className="space-y-4 text-right">
          <p className="text-sm leading-7 text-slate-600">{message}</p>
          <div className="flex gap-3">
            <Button asChild href={loginHref}>تسجيل الدخول</Button>
            <Button asChild href={registerHref} variant="secondary">إنشاء حساب</Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
