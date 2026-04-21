"use client";

export default function TypingIndicator() {
  return (
    <div className="flex space-x-1.5 space-x-reverse items-center justify-center p-1">
      <div className="w-1.5 h-1.5 bg-white/60 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
      <div className="w-1.5 h-1.5 bg-white/60 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
      <div className="w-1.5 h-1.5 bg-white/60 rounded-full animate-bounce"></div>
    </div>
  );
}
