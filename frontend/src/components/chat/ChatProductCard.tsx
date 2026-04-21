"use client";

import Image from "next/image";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { formatPrice, getProductImage } from "@/lib/utils";

interface ChatProductCardProps {
  id: number;
  title: string;
  price: number;
  imageUrl?: string | null;
}

export default function ChatProductCard({ id, title, price, imageUrl }: ChatProductCardProps) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-white/20 bg-white/10 p-2 backdrop-blur-sm">
      <Image
        src={getProductImage(imageUrl ?? null)}
        alt={title}
        width={48}
        height={48}
        className="h-12 w-12 shrink-0 rounded-lg object-cover"
      />
      <div className="min-w-0 flex-1">
        <Link
          href={`/product/${id}`}
          className="line-clamp-1 text-xs font-bold text-white hover:underline"
        >
          {title}
        </Link>
        <p className="text-xs font-semibold text-emerald-200">{formatPrice(price)}</p>
      </div>
      <a
        href={`/go/${id}`}
        target="_blank"
        rel="noopener noreferrer"
        className="shrink-0 rounded-lg bg-white/20 p-1.5 text-white transition hover:bg-white/30"
        title="اذهب للمتجر"
      >
        <ExternalLink className="h-3.5 w-3.5" />
      </a>
    </div>
  );
}
