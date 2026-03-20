"use client";

import { useTasks } from "@/hooks/useTasks";
import { useCalendar } from "@/hooks/useCalendar";
import { TaskItem } from "./TaskItem";
import { CalendarEvent } from "./CalendarEvent";
import { NotionTask } from "@/types/task";
import { useSession } from "next-auth/react";
import { apiFetch } from "@/lib/api";

export function TodayView() {
  const { tasks, isLoading, mutate } = useTasks();
  const { events, isLoading: calLoading } = useCalendar("today");
  const { data: session } = useSession();

  // Filter for tasks due today or calendar items
  const today = new Date().toISOString().split("T")[0];
  const todayTasks = tasks.filter(
    (t) => t.dueDate === today || t.gtdType === "calendar"
  );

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

  return (
    <div>
      <div className="px-4 py-3">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
          Today — {new Date().toLocaleDateString()}
        </h3>
      </div>

      {/* Calendar Events */}
      {calLoading ? (
        <div className="px-4 py-2">
          <div className="h-8 bg-blue-50 rounded animate-pulse" />
        </div>
      ) : events.length > 0 ? (
        <div className="mb-4">
          <div className="px-4 py-2">
            <h4 className="text-xs font-semibold text-blue-600 uppercase tracking-wide">
              Calendar
            </h4>
          </div>
          <div className="space-y-1">
            {events.map((event) => (
              <CalendarEvent key={event.id} event={event} />
            ))}
          </div>
        </div>
      ) : null}

      {/* Tasks */}
      {todayTasks.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-gray-400">
          <p className="text-sm">Nothing scheduled for today</p>
        </div>
      ) : (
        <div className="divide-y divide-gray-100">
          {todayTasks.map((task) => (
            <TaskItem key={task.id} task={task} onToggleStatus={toggleStatus} />
          ))}
        </div>
      )}
    </div>
  );
}
