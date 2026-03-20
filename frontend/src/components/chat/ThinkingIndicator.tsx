"use client";

export function ThinkingIndicator({ stage }: { stage?: string }) {
  return (
    <div className="flex justify-start mb-3">
      <div className="bg-gray-100 rounded-2xl rounded-bl-md px-4 py-3 flex items-center gap-2">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.3s]" />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.15s]" />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
        </div>
        <span className="text-xs text-gray-500 ml-1">
          {stage === "parse" && "Parsing your brain dump..."}
          {stage === "clarify" && "Thinking about clarifying questions..."}
          {stage === "organize" && "Organizing into GTD buckets..."}
          {!stage && "Thinking..."}
        </span>
      </div>
    </div>
  );
}
