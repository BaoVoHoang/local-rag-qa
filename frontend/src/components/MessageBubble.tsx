import { ChatMessage } from "../types";
import Citations from "./Citations";

export default function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";

  const bubble = isUser
    ? "bg-indigo-600 text-white"
    : message.error
      ? "border border-rose-200 bg-rose-50 text-rose-700"
      : "border border-slate-200 bg-white text-slate-800";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 ${bubble}`}>
        <p className="whitespace-pre-wrap break-words text-sm">
          {message.content}
          {message.streaming && <span className="ml-0.5 animate-pulse">▋</span>}
        </p>
        {!isUser && message.citations && (
          <Citations citations={message.citations} />
        )}
      </div>
    </div>
  );
}
