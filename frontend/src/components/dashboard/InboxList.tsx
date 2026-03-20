"use client";

import { useTasks } from "@/hooks/useTasks";
import { TaskItem } from "./TaskItem";
import { NotionTask } from "@/types/task";
import { useSession } from "next-auth/react";
import { apiFetch } from "@/lib/api";

export function InboxList() {
  const { tasks, isLoading, mutate } = useTasks("next_action");
  const { data: session } = useSession();

  const toggleStatus = async (task: NotionTask) => {
    if (!session?.backendToken) return;
    const newStatus = task.status === "done" ? "not_started" : "done";
    try {
      await apiFetch(`/api/tasks/${task.notionPageId}`, {
        method: "PATCH",
        token: session.backendToken,
        body: JSON.stringify({ status: newStatus }),
      });
      mutate();
    } catch (err) {
      console.error("Failed to update:", err);
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-3 p-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-12 bg-gray-100 rounded-lg animate-pulse" />
        ))}
      </div>
    );
  }

  if (tasks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-gray-400">
        <p className="text-sm">No inbox items</p>
        <p className="text-xs mt-1">Brain dump some tasks in the chat</p>
      </div>
    );
  }

  return (
    <div className="divide-y divide-gray-100">
      {tasks.map((task) => (
        <TaskItem key={task.id} task={task} onToggleStatus={toggleStatus} />
      ))}
    </div>
  );
}
