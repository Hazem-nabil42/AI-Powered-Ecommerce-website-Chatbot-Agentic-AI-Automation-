"use client";

import { useState } from "react";
import { MailCheck } from "lucide-react";
import { Button } from "@/components/ui/Button";

export default function NewsletterSection() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const onSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!email.trim()) {
      return;
    }

    setSubmitted(true);
    setEmail("");
  };

  return (
    <section className="shell mt-10 md:mt-14">
      <div className="panel overflow-hidden bg-[linear-gradient(135deg,#fff7eb_0%,#ffffff_55%,#eff6ff_100%)] p-6 md:p-8">
        <div className="grid gap-6 md:grid-cols-[0.9fr_1.1fr] md:items-center">
          <div className="space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <MailCheck className="h-5 w-5" />
            </div>
            <h2 className="section-title">اشترك لتصلك أقوى العروض قبل الجميع</h2>
            <p className="section-copy">نرسل لك أبرز التخفيضات اليومية، الفئات المتوهجة، والمنتجات التي تستحق المتابعة بدون رسائل مزعجة.</p>
          </div>

          <form onSubmit={onSubmit} className="flex flex-col gap-3 md:flex-row">
            <input
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              type="email"
              placeholder="البريد الإلكتروني"
              className="focus-ring h-12 flex-1 rounded-[16px] border border-line bg-white px-4 text-sm"
              aria-label="البريد الإلكتروني"
            />
            <Button type="submit" variant="cta" className="justify-center md:min-w-[180px]">
              {submitted ? "تم الاشتراك" : "اشترك الآن"}
            </Button>
          </form>
        </div>
      </div>
    </section>
  );
}
