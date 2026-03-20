"use client";

import { CalendarEvent as CalendarEventType } from "@/types/task";

interface CalendarEventProps {
  event: CalendarEventType;
}

export function CalendarEvent({ event }: CalendarEventProps) {
  const formatTime = (iso: string) => {
    if (!iso.includes("T")) return "All day";
    return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  return (
    <div className="flex items-center gap-3 px-4 py-2.5 border-l-3 border-blue-400 bg-blue-50/50">
      <div className="text-xs text-blue-600 font-medium min-w-[60px]">
        {event.allDay ? "All day" : formatTime(event.start)}
      </div>
      <div className="text-sm text-gray-800">{event.title}</div>
      {!event.allDay && (
        <div className="text-xs text-gray-400 ml-auto">
          {formatTime(event.start)} — {formatTime(event.end)}
        </div>
      )}
    </div>
  );
}
