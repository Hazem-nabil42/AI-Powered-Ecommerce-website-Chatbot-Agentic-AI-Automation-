"use client";

import { MessageSquare, X } from "lucide-react";
import { useState } from "react";
import ChatPanel from "./ChatPanel";
import { analytics } from "@/lib/analytics";

export default function ChatFAB() {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <button
        onClick={() => { if (!isOpen) analytics.chatOpen(); setIsOpen(!isOpen); }}
        className="fixed bottom-6 left-6 z-50 bg-primary text-white p-4 rounded-full shadow-xl hover:scale-105 active:scale-95 transition-transform animate-pulse hover:animate-none"
        aria-label="مساعد التسوق الذكي"
      >
        {isOpen ? <X className="w-6 h-6" /> : <MessageSquare className="w-6 h-6" />}
      </button>

      {isOpen && (
        <div className="fixed bottom-24 left-6 z-50 w-80 sm:w-96 h-[32rem] max-h-[calc(100vh-120px)] bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden flex flex-col animate-in slide-in-from-bottom-5 fade-in duration-300">
          <ChatPanel onClose={() => setIsOpen(false)} />
        </div>
      )}
    </>
  );
}