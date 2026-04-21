import os
import json

base_dir = './src'

files = {
    'types/api.ts': '''
export interface Category { id: number; slug: string; name_ar: string; }
export interface ProductSummary { id: string; title_ar: string; price_current: number; price_original: number; image_url: string; }
export interface ProductList extends ProductSummary { category: Category; platform: string; discount_percentage: number; deal_status: string; image_alt_text: string; currency: string; updated_at: string; }
export interface PriceHistory { price_current: number; price_original: number; discount_percentage: number; deal_status: string; captured_at: string; }
export interface ProductImage { url: string; alt: string; }
export interface ProductDetail extends ProductList { title_en: string; description_ar: string; brand: string; deal_expires_at: string; rating_value: number; rating_count: number; price_history: PriceHistory[]; images: ProductImage[]; }
export interface Favorite { id: number; product: ProductSummary; created_at: string; }
export interface Alert { id: number; product: ProductSummary; target_price: number; is_active: boolean; created_at: string; }
export interface Message { id: number; role: string; content: string; product_ids_context: string[]; tokens_in: number; tokens_out: number; latency_ms: number; status: string; created_at: string; }
export interface Conversation { id: number; title: string; context: string; model_used: string; total_tokens: number; is_closed: boolean; messages: Message[]; }
export interface AuthTokens { access: string; refresh: string; }
''',
    'lib/api.ts': '''
import { AuthTokens } from "../types/api";
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const api = {
    get: async (path: string, auth = false) => {
        let headers: Record<string, string> = { "Content-Type": "application/json" };
        if (auth && typeof window !== "undefined") {
            const token = localStorage.getItem("access");
            if (token) headers["Authorization"] = Bearer ;
        }
        const res = await fetch(${API_URL}, { headers });
        if (!res.ok) throw new Error("API Route Failed: " + path);
        return res.json();
    }
};
''',
    'lib/utils.ts': '''
export const formatPrice = (halalas: number) => {
    return new Intl.NumberFormat('ar-SA', { style: 'currency', currency: 'SAR' }).format(halalas / 100);
}
export const calculateDiscount = (original: number, current: number) => {
    if (original === 0) return 0;
    return Math.round(((original - current) / original) * 100);
};
''',
    'app/layout.tsx': '''
import '../styles/globals.css';
import { ReactNode } from "react";
import Navbar from "../components/layout/Navbar";
import Footer from "../components/layout/Footer";

export default function RootLayout({ children }: { children: ReactNode }) {
    return (
        <html lang="ar" dir="rtl">
            <head>
                <link rel="preconnect" href="https://fonts.googleapis.com" />
                <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
                <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@200..1000&display=swap" rel="stylesheet" />
            </head>
            <body className="font-cairo">
                <Navbar />
                <main className="min-h-screen">{children}</main>
                <Footer />
            </body>
        </html>
    );
}
''',
    'components/layout/Navbar.tsx': '''
import Link from 'next/link';
export default function Navbar() {
    return <nav className="p-4 bg-white shadow flex justify-between">
        <Link href="/">Logo</Link>
        <div>Search</div>
        <div>Login</div>
    </nav>;
}
''',
    'components/layout/Footer.tsx': '''
export default function Footer() { return <footer className="p-4 text-center">Footer</footer>; }
''',
    'app/page.tsx': '''
export default function Home() { return <div className="p-8">Homepage Deals</div>; }
''',
    'app/category/[slug]/page.tsx': '''
export default function CategoryPage({ params }: any) { return <div className="p-8">Category: {params.slug}</div>; }
''',
    'app/product/[id]/page.tsx': '''
export default function ProductPage({ params }: any) { return <div className="p-8">Product: {params.id}</div>; }
''',
    'app/login/page.tsx': '''
export default function LoginPage() { return <div className="p-8">Login</div>; }
''',
    'app/register/page.tsx': '''
export default function RegisterPage() { return <div className="p-8">Register</div>; }
''',
    'app/search/page.tsx': '''
export default function SearchPage() { return <div className="p-8">Search Results</div>; }
''',
    'app/dashboard/page.tsx': '''
export default function DashboardPage() { return <div className="p-8">User Dashboard</div>; }
''',
    'components/chat/ChatFAB.tsx': '''
export default function ChatFAB() { return <div className="fixed bottom-4 right-4 bg-primary text-white p-4 rounded-full">Chat</div>; }
''',
    'app/sitemap.ts': '''
import { MetadataRoute } from 'next';
export default function sitemap(): MetadataRoute.Sitemap {
    return [ { url: 'http://localhost:3000', lastModified: new Date() } ];
}
''',
    'app/not-found.tsx': '''
export default function NotFound() { return <div className="p-8 text-center text-red-500">404 - Not Found</div>; }
'''
}

for filepath, content in files.items():
    full_path = os.path.join(base_dir, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content.strip())
print("Scaffold complete!")
