"use client";

interface ClarifyCardProps {
  itemId: number;
  text: string;
  isClear: boolean;
}

export function ClarifyCard({ itemId, text, isClear }: ClarifyCardProps) {
  return (
    <div className="flex justify-start mb-3">
      <div className="max-w-[85%] bg-amber-50 border border-amber-200 rounded-2xl rounded-bl-md px-4 py-3">
        {isClear ? (
          <div className="flex items-center gap-2 text-sm text-green-700">
            <span>&#10003;</span>
            <span>{text.replace("[CLEAR]", "").trim()}</span>
          </div>
        ) : (
          <div className="text-sm text-gray-800 whitespace-pre-wrap">{text}</div>
        )}
      </div>
    </div>
  );
}
