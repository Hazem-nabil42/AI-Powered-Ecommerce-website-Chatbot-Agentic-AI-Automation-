"use client";

import { useEffect, useRef, useState } from "react";
import { Send, Bot } from "lucide-react";
import { AssistantMessage, ChatProduct } from "@/types/api";
import { assistantApi } from "@/lib/api";
import { analytics } from "@/lib/analytics";
import TypingIndicator from "./TypingIndicator";
import MessageBubble from "./MessageBubble";

// Internal type that pairs a message with its product suggestions
interface ChatEntry {
  message: AssistantMessage;
  products?: ChatProduct[];
}

const WELCOME: AssistantMessage = {
  id: 0,
  content: "أهلاً بك في دليل! كيف يمكنني مساعدتك في العثور على أفضل العروض اليوم؟",
  role: "assistant",
  created_at: "",
  status: "completed",
  product_ids_context: null,
  tokens_in: 0,
  tokens_out: 0,
  latency_ms: 0,
};

export default function ChatPanel({ onClose }: { onClose: () => void }) {
  const [entries, setEntries] = useState<ChatEntry[]>([{ message: WELCOME }]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom whenever entries change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [entries, isLoading]);

  const addEntry = (entry: ChatEntry) => setEntries((prev) => [...prev, entry]);

  const updateLastAssistantEntry = (updater: (e: ChatEntry) => ChatEntry) =>
    setEntries((prev) => {
      const next = [...prev];
      for (let i = next.length - 1; i >= 0; i--) {
        if (next[i].message.role === "assistant") {
          next[i] = updater(next[i]);
          break;
        }
      }
      return next;
    });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userText = input.trim();
    setInput("");
    setIsLoading(true);
    analytics.chatMessage();

    // Optimistically add user message
    addEntry({
      message: {
        id: Date.now(),
        content: userText,
        role: "user",
        created_at: new Date().toISOString(),
        status: "completed",
        product_ids_context: null,
        tokens_in: null,
        tokens_out: null,
        latency_ms: null,
      },
    });

    // Add a temporary "processing" assistant placeholder
    const placeholderId = Date.now() + 1;
    addEntry({
      message: {
        id: placeholderId,
        content: "",
        role: "assistant",
        created_at: new Date().toISOString(),
        status: "processing",
        product_ids_context: null,
        tokens_in: null,
        tokens_out: null,
        latency_ms: null,
      },
    });

    try {
      // Ensure we have a conversation
      let activeConvId = conversationId;
      if (!activeConvId) {
        const newConv = await assistantApi.createConversation();
        activeConvId = newConv.id;
        setConversationId(activeConvId);
      }

      // ── THE FIX ────────────────────────────────────────────────────────────
      // Backend returns { user_message, assistant_message, products, rate_limit }
      // NOT a bare AssistantMessage.
      const resp = await assistantApi.sendMessage(activeConvId, userText);
      const { assistant_message, products } = resp;
      // ───────────────────────────────────────────────────────────────────────

      if (assistant_message.status === "completed" || assistant_message.status === "failed") {
        // We already have the final answer — replace the placeholder
        updateLastAssistantEntry(() => ({
          message: assistant_message,
          products: products ?? [],
        }));
      } else {
        // Still processing → poll until done (max 30s)
        updateLastAssistantEntry(() => ({
          message: assistant_message,
          products: products ?? [],
        }));

        let attempts = 0;
        while (attempts < 15) {
          await new Promise((r) => setTimeout(r, 2000));
          const statusResp = await assistantApi.getMessageStatus(activeConvId, assistant_message.id);
          updateLastAssistantEntry(() => ({
            message: statusResp.assistant_message,
            products: statusResp.products ?? [],
          }));
          if (
            statusResp.assistant_message.status === "completed" ||
            statusResp.assistant_message.status === "failed"
          ) {
            break;
          }
          attempts++;
        }
      }
    } catch (error) {
      console.error("Chat error:", error);
      // Replace the placeholder with an error message
      updateLastAssistantEntry(() => ({
        message: {
          id: placeholderId,
          content: "عذراً، حدث خطأ أثناء معالجة طلبك. حاول مرة أخرى.",
          role: "assistant",
          created_at: new Date().toISOString(),
          status: "failed",
          product_ids_context: null,
          tokens_in: null,
          tokens_out: null,
          latency_ms: null,
        },
      }));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-slate-100 bg-slate-50/80">
        <div className="flex items-center gap-2">
          <div className="bg-primary/10 text-primary p-2 rounded-full">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-slate-800 text-sm">المساعد الذكي</h3>
            <span className="text-xs text-emerald-500 font-medium flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" />
              متصل
            </span>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
        {entries.map((entry, idx) => (
          <MessageBubble
            key={`${entry.message.id}-${idx}`}
            message={entry.message}
            products={entry.products?.map((p) => ({
              id: p.id,
              title: p.title_ar,
              price: p.price_current,
              imageUrl: p.image_url,
            }))}
          />
        ))}

        {/* Extra typing indicator while waiting for the first response chunk */}
        {isLoading && entries[entries.length - 1]?.message.role === "user" && (
          <div className="flex gap-3 max-w-[85%] ml-auto">
            <div className="shrink-0 w-8 h-8 rounded-full flex items-center justify-center bg-primary text-white">
              <Bot className="w-4 h-4" />
            </div>
            <div className="p-3 rounded-2xl text-sm bg-primary text-white rounded-tl-sm">
              <TypingIndicator />
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="p-4 border-t border-slate-100 bg-white">
        <div className="relative flex items-center">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
            placeholder="اسأل عن أي منتج أو عرض..."
            className="w-full pr-4 pl-12 py-3 bg-slate-50 border border-slate-200 rounded-full text-sm focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary transition-all disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="absolute left-1 p-2 bg-primary text-white rounded-full hover:bg-primary-hover active:scale-95 disabled:opacity-50 transition-all"
          >
            <Send className="w-4 h-4" />
            <span className="sr-only">إرسال</span>
          </button>
        </div>
      </form>
    </div>
  );
}
