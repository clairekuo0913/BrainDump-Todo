"use client";

import { NotionTask } from "@/types/task";

interface TaskItemProps {
  task: NotionTask;
  onToggleStatus?: (task: NotionTask) => void;
}

const statusColors: Record<string, string> = {
  not_started: "border-gray-300",
  in_progress: "border-blue-500 bg-blue-50",
  done: "border-green-500 bg-green-50",
  waiting: "border-yellow-500 bg-yellow-50",
};

export function TaskItem({ task, onToggleStatus }: TaskItemProps) {
  const isDone = task.status === "done";

  return (
    <div className="flex items-start gap-3 px-4 py-3 hover:bg-gray-50 transition group">
      <button
        onClick={() => onToggleStatus?.(task)}
        className={`mt-0.5 w-5 h-5 rounded-full border-2 flex-shrink-0 flex items-center justify-center transition ${statusColors[task.status] || "border-gray-300"}`}
      >
        {isDone && (
          <svg className="w-3 h-3 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        )}
      </button>
      <div className="flex-1 min-w-0">
        <p className={`text-sm ${isDone ? "line-through text-gray-400" : "text-gray-900"}`}>
          {task.title}
        </p>
        <div className="flex items-center gap-2 mt-1">
          {task.project && (
            <span className="text-xs text-gray-500">{task.project}</span>
          )}
          {task.dueDate && (
            <span className="text-xs text-gray-400">{task.dueDate}</span>
          )}
          {task.context && (
            <span className="text-xs text-blue-500">{task.context}</span>
          )}
        </div>
      </div>
    </div>
  );
}
