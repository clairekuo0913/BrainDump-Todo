"use client";

import { ClassifiedItem } from "@/types/chat";

const gtdLabels: Record<string, { label: string; color: string }> = {
  project: { label: "Project", color: "bg-purple-100 text-purple-800" },
  next_action: { label: "Next Action", color: "bg-blue-100 text-blue-800" },
  waiting_for: { label: "Waiting For", color: "bg-yellow-100 text-yellow-800" },
  someday_maybe: { label: "Someday/Maybe", color: "bg-gray-100 text-gray-700" },
  reference: { label: "Reference", color: "bg-green-100 text-green-800" },
  calendar: { label: "Calendar", color: "bg-red-100 text-red-800" },
};

interface ClassifiedCardProps {
  item: ClassifiedItem;
  onConfirm?: (id: number) => void;
  onEdit?: (id: number) => void;
}

export function ClassifiedCard({ item, onConfirm, onEdit }: ClassifiedCardProps) {
  const gtd = gtdLabels[item.gtdType] || { label: item.gtdType, color: "bg-gray-100 text-gray-700" };

  return (
    <div className="flex justify-start mb-3">
      <div className="max-w-[85%] bg-white border border-gray-200 rounded-2xl rounded-bl-md px-4 py-3 shadow-sm">
        <div className="flex items-center gap-2 mb-2">
          <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${gtd.color}`}>
            {gtd.label}
          </span>
          {item.dueDate && (
            <span className="text-xs text-gray-500">{item.dueDate}</span>
          )}
        </div>
        <p className="text-sm font-medium text-gray-900">{item.title}</p>
        {item.project && (
          <p className="text-xs text-gray-500 mt-1">Project: {item.project}</p>
        )}
        {item.context && (
          <p className="text-xs text-gray-500">{item.context}</p>
        )}
        {item.notes && (
          <p className="text-xs text-gray-400 mt-1">{item.notes}</p>
        )}
        <div className="flex gap-2 mt-3">
          <button
            onClick={() => onConfirm?.(item.id)}
            className="text-xs px-3 py-1 bg-blue-600 text-white rounded-full hover:bg-blue-700 transition"
          >
            Confirm &amp; Sync
          </button>
          <button
            onClick={() => onEdit?.(item.id)}
            className="text-xs px-3 py-1 bg-gray-100 text-gray-700 rounded-full hover:bg-gray-200 transition"
          >
            Edit
          </button>
        </div>
      </div>
    </div>
  );
}
