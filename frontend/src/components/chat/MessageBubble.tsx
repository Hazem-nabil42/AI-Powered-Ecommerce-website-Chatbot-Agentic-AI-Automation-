"use client";

import { Bot, User } from "lucide-react";
import { AssistantMessage } from "@/types/api";
import TypingIndicator from "./TypingIndicator";
import ChatProductCard from "./ChatProductCard";

interface MessageBubbleProps {
  message: AssistantMessage;
  products?: Array<{ id: number; title: string; price: number; imageUrl?: string | null }>;
}

export default function MessageBubble({ message, products }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const isProcessing = message.status === "processing";

  return (
    <div className={`flex gap-3 max-w-[85%] ${isUser ? "mr-auto flex-row-reverse" : "ml-auto"}`}>
      <div
        className={`shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
          isUser ? "bg-slate-100 text-slate-600" : "bg-primary text-white"
        }`}
      >
        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
      </div>
      <div
        className={`rounded-2xl text-sm ${
          isUser
            ? "bg-slate-100 text-slate-800 rounded-tr-sm p-3"
            : "bg-primary text-white rounded-tl-sm p-3"
        }`}
      >
        {isProcessing ? (
          <TypingIndicator />
        ) : (
          <>
            <p className="leading-relaxed whitespace-pre-wrap">{message.content}</p>
            {products && products.length > 0 && (
              <div className="mt-2 space-y-2">
                {products.map((p) => (
                  <ChatProductCard key={p.id} {...p} />
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
