import type { Metadata } from "next";
import { Cairo } from "next/font/google";
import "../styles/globals.css";
import { ReactNode } from "react";
import Footer from "@/components/layout/Footer";
import { AuthProvider } from "@/components/auth/AuthProvider";
import { FavoritesProvider } from "@/contexts/FavoritesContext";
import ChatFAB from "@/components/chat/ChatFAB";
import Navbar from "@/components/layout/Navbar";
import Script from "next/script";

const cairo = Cairo({
  subsets: ["arabic", "latin"],
  weight: ["400", "600", "700", "800", "900"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "دليل - اكتشف أفضل عروض التسوق",
  description: "منصة عربية لمقارنة الأسعار ومتابعة العروض اليومية والمنتجات الأكثر قيمة.",
};

const GA_ID = process.env.NEXT_PUBLIC_GA_ID;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ar" dir="rtl" suppressHydrationWarning>
      <body className={`${cairo.className} font-cairo text-text antialiased`} suppressHydrationWarning>
        {GA_ID && (
          <>
            <Script
              src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`}
              strategy="afterInteractive"
            />
            <Script id="google-analytics" strategy="afterInteractive">
              {`
                window.dataLayer = window.dataLayer || [];
                function gtag(){window.dataLayer.push(arguments);}
                gtag('js', new Date());
                gtag('config', '${GA_ID}');
              `}
            </Script>
          </>
        )}
        <AuthProvider>
          <FavoritesProvider>
            <div className="relative min-h-screen overflow-x-clip">
              <Navbar />
              <main className="min-h-screen pb-16 pt-6 md:pt-8">{children}</main>
              <Footer />
              <ChatFAB />
            </div>
          </FavoritesProvider>
        </AuthProvider>
      </body>
    </html>
  );
}

